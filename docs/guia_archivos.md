# Guía exhaustiva de archivos — ReactorPWR

Recorrido de los ficheros del repositorio: qué hace cada uno y qué bloque de código lo implementa.

La especificación del modelo es [`especificacion_actualizada.md`](especificacion_actualizada.md). El mapa corto de ejecución es [`como_corre_la_aplicacion.md`](como_corre_la_aplicacion.md).

---

## 0. Cómo está montado el programa (visión global)

Cuando alguien lanza la app:

1. `run_reactor.py` llama a `main()` de `run_gui.py`.
2. `main()` crea:
   - un **logger** (carpeta de logs),
   - un **estado** (`CoreState`),
   - un **motor de eventos** (`EventEngine`),
   - una **ventana** (`ReactorDashboard`).
3. Entra en un `while running:`:
   - dibuja (`dashboard.render`),
   - lee teclas/botones,
   - si no está en pausa, `EventEngine.step` ejecuta el suceso ya citado (ciclo automático, paso manual o tick de experimento). El suceso, al terminar, cita el siguiente con la media de vuelo.
4. Al salir, exporta telemetría y cierra pygame.

La interfaz pinta y recoge la entrada. El modelo vive en `CoreState`, la física y la cola de eventos. Los tres modos de avance de la ventana pasan por esa cola.

---

# 1. Punto de entrada

## `run_reactor.py`

```python
from src.scripts.run_gui import main
if __name__ == "__main__":
    main()
```

- **Función:** lanzador mínimo para que PyInstaller y el `.bat` tengan un solo fichero de entrada.
- **Por qué no pone lógica aquí:** para no mezclar empaquetado con el simulador.

## `ReactorPWR.bat`

1. `cd` a la carpeta del repo (importante: CWD = raíz → `logs/` correcto).
2. Si existe `dist\ReactorPWR.exe`, lo lanza con `/D` en la raíz.
3. Si no, activa/usa `.venv` y ejecuta `run_reactor.py` con `PYTHONPATH` = repo.

---

# 2. Estado del sistema — `src/models/entities.py`

## Clase `CoreState` (Pydantic `BaseModel`)

**Idea:** “en este instante, ¿cómo está el reactor?”

Campos:

| Campo | Significado |
|---|---|
| `sim_time` | Tiempo simulado (s), ≥ 0 |
| `active_neutrons` | Población de neutrones (entero ≥ 0) |
| `control_rods_pct` | Inserción de barras 0–100 % |
| `coolant_flow` | Caudal másico del primario (> 0) |
| `coolant_temp_celsius` | Temperatura del refrigerante |
| `keff` | Factor de multiplicación efectivo |
| `electric_power_mwe` | Potencia eléctrica simplificada |
| `scram_active` | ¿Parada de emergencia activa? |

`model_config = ConfigDict(validate_assignment=True)`  
→ cada vez que haces `state.coolant_temp_celsius = …`, Pydantic **revalida**.

### Validador `check_scram_condition`

Lógica que escribes:

```text
SI temperatura > 350 °C:
    barras = 100 %
    scram_active = True
SI NO, y barras < 100 %:
    scram_active = False   # permite liberar si ya no está a tope
```

Usa `object.__setattr__` porque estás dentro del validador y no quieres bucles raros de asignación.

**Formulación:** el SCRAM por temperatura está acoplado al propio estado. No depende de que la interfaz lo recuerde.

---

# 3. Eventos discretos

## `src/events/base_event.py` — clase `Evento`

`@dataclass(order=True)` → se puede ordenar por el primer campo comparable.

Campos:

- `tiempo_ejecucion: float` — **prioridad** (menor = antes). Es el único que entra en la comparación.
- `nombre: str` — etiqueta (`compare=False`).
- `callback: Callable` — función a ejecutar (`compare=False`).
- `kwargs: dict` — argumentos del callback.

Método `ejecutar()`:

```python
return self.callback(**self.kwargs)
```

Es el sobre de un suceso: *cuándo*, *cómo se llama*, *qué función*, *con qué args*.

---

## `src/core/event_engine.py` — clase `EventEngine`

### `__init__`

Guardas:

- `state` — el `CoreState` compartido,
- `reloj_global_t = 0.0` — reloj DES,
- `event_queue = []` — heap de `(tiempo, contador, Evento)`,
- `logger` — para trazar,
- `_event_counter` — desempate si dos eventos tienen el mismo tiempo.

### `schedule_event(dt, nombre, callback, **kwargs)`

1. `t_futuro = reloj_actual + dt`
2. Construyes un `Evento(...)`
3. `heapq.heappush(event_queue, (t_futuro, contador, evento))`

**Formulación:** el suceso queda citado en la lista de eventos, a la hora que calcula el ciclo.

### `step() -> bool`

1. Si la cola está vacía → `False` (no hay nada que simular).
2. `heappop` del más temprano.
3. `reloj_global_t = tiempo del evento` y `state.sim_time = ese tiempo`  
   → **el reloj salta**, no avanza continuo.
4. `evento.ejecutar()` — corre la física/control.
5. Si el nombre **no** es el ciclo rutinario, logueas `EVENTO | ...`
6. Siempre `log_state(state.model_dump())`.
7. `True`.

**Formulación:** un paso del motor saca el suceso más próximo, salta el reloj, ejecuta y registra.

---

# 4. Física — `src/core/physics.py`

Aquí está el **azar** y el **balance térmico**.

## Constantes

- `NEUTRONS_PER_FISSION = 3` — si hay fisión, salen 3 (modelo académico fijo).
- `P_FISION_BASE`, `P_CAPTURA_BASE`, `P_FUGA_BASE` — probs base.
- `ROD_FISSION_SUPPRESSION = 0.90` — las barras quitan hasta el 90 % de la fisión base y la pasan a captura.

## `interaction_probabilities(control_rods_pct, scram_active)`

1. `rod_fraction = barras/100` (clamp 0–1).
2. Si SCRAM → `rod_fraction = 1` (como barras al 100 %).
3. Recalculas:
   - `p_fision` baja con las barras,
   - `p_captura` sube (absorción),
   - `p_fuga` fija base.
4. Normalizas para que sumen 1.

**Formulación:** las barras no retiran neutrones de la población a mano. Cambian las probabilidades de interacción.

## `_simulate_neutron_batch_kernel(N, p_fision, p_fision_captura)`

Bucle `for` sobre cada neutrón del lote:

```text
dado = U(0,1)
si dado < p_fision:        producidos += 3; destruidos += 1   # fisión
si no, dado < p_f+p_c:     destruidos += 1                   # captura
si no:                     destruidos += 1                   # fuga
```

(Puede ir con `numba.njit` si está instalado; si no, el decorador no hace nada.)

## `simulate_neutron_batch(...)`

1. Si N≤0 → (0,0).
2. Calcula probs.
3. Si N es enorme, muestrea como máximo `max_sample` y **escala** el resultado (para no matar la GUI).
4. Devuelve `(producidos, destruidos)`.

## `calculate_keff(producidos, destruidos)`

```text
si destruidos <= 0: 0
si no: producidos / destruidos
```

Interpretación: >1 crece, ≈1 crítico, <1 decrece.

## `estimate_mean_neutron_lifetime(sample_size, mean_flight_s)`

```python
flights = np.random.exponential(mean_flight_s, size=sample_size)
return mean(flights)
```

**Distribución exponencial** del temario (EXP2).

## `calculate_thermodynamics(producidos, flujo, temp_actual, ...)`

1. `calor = producidos * heat_per_fission`
2. `temp_equilibrio = 290 + calor / (flujo * 0.01)` — más flujo → equilibra más bajo.
3. Relaja la T actual hacia ese equilibrio (`alpha` mayor en SCRAM → enfría más rápido en el modelo).
4. Clamp T entre 20 y 600 °C.
5. `MWe` = calor×0.33 **o** `producidos * power_per_fission` (modo académico GUI).

---

# 5. Bucle de control — `src/core/control_loop.py`

Este archivo es el **“qué pasa en un tick de LIVE”**.

## Constantes académicas

- Suelo de neutrones LIVE = 12, SCRAM = 4 (para no apagar del todo la demo).
- `MAX_POPULATION = 40`.
- Escalado térmico grande (`ACADEMIC_HEAT_PER_FISSION`) porque hay pocos neutrones visibles.
- `SCRAM_TRIP_C = 350`, `SCRAM_RESET_C = 318` (histéresis).
- `MAX_NEUTRON_DELTA_PER_STEP = 2` — la población no salta 1000 de golpe.
- `ROD_STEP_PCT = 0.6` — el control automático mueve barras despacio.

## `apply_population_delta(state, producidos, destruidos)`

```text
delta = clamp(producidos - destruidos, -2, +2)
N = clamp(N + delta, suelo, MAX_POPULATION)
```

## `apply_thermal_neutron_step(state)` — el callback del evento LIVE

Orden que escribes:

1. Asegura suelo/techo de N.
2. `simulate_neutron_batch` con barras y SCRAM actuales.
3. `keff = calculate_keff(...)`.
4. Aplica delta de población.
5. Termodinámica (calor residual ×0.12 si SCRAM).
6. **Lógica de protección / control:**
   - si T > 350 → SCRAM ON, barras 100 %;
   - si SCRAM y T < 318 → SCRAM OFF, barras 55 %;
   - si no SCRAM: si keff>1.03 inserta un poco; si keff<0.97 extrae un poco.

**Formulación:** un suceso de ciclo hace el sorteo, el calor y la decisión de barras o SCRAM.

---

# 6. Logger — `src/utils/logger.py`

## `resolve_logs_root()`

Prioridad:

1. Env `REACTORPWR_LOGS_ROOT` si existe.
2. Si es `.exe` en `dist/` y hay `src/` al lado del padre → `<repo>/logs`.
3. Si no → `logs/` relativo al CWD.

## `SimulationLogger.__init__`

1. Crea carpeta `logs/simulaciones/<run>_<timestamp>/`.
2. Asegura también `experimentos/` y `validacion/`.
3. Abre `execution.log` con formato hora + mensaje.
4. Escribe `INICIO` y un `informe_academico.txt` vacío de muestras.

## Métodos que usas en la GUI

| Método | Qué escribe |
|---|---|
| `log_event` | `EVENTO \| nombre \| detalle` |
| `log_phase` | `FASE \| ...` (inicio/fin EXP, fases) |
| `log_decision` | `DECISION \| SCRAM activo/liberado \| por qué` |
| `log_state` | Siempre mete dict en telemetría; cada N pasos línea `ITERACION \| ...` |
| `export_telemetry` | `telemetry.json`, `telemetry.csv`, informe final |

---

# 7. Aplicación principal — `src/scripts/run_gui.py`

## Helpers

### `_reset_live(logger)`

Crea estado nominal (N≈24, barras 45 %, T=290, sin SCRAM) + `EventEngine` enlazado al logger.

### `_clear_view(dashboard)`

Limpia partículas y banners al reiniciar / cambiar modo.

### `_sync_view_from_tour(...)`

Copia al `CoreView` el banner, color, velocidad de flujo y etiqueta de moderación de la sesión EXP activa (o la deja limpia en LIVE).

## `main()` — bucle de la ventana

### Arranque

```text
logger = SimulationLogger("gui_session", text_every=5, ...)
state, engine = _reset_live(logger)
dashboard = ReactorDashboard()
mode="live"; paused=False; auto_control=True
```

El primer ciclo automático queda citado a `NOMINAL_MEAN_FLIGHT_S` (1e-4 s). `FRAME_GATE_S = 0.2` solo limita a un suceso por frame.

### Cada frame del `while running`

**A) Interfaz**

- Se construye un diccionario `ui` (modo, pausa, mensaje, líneas del panel, experimento activo).
- `_sync_view_from_tour`.
- `running = dashboard.render(state, ui)`. Si se cierra la ventana, el valor es `False`.

**B) Entrada**

- Reiniciar (botón o `R`): vuelve a LIVE, nuevo estado y motor, limpia la vista y registra `REINICIO`.
- Botón EXP1–4: modo experimentos, estado nuevo, `tour.jump_to(i)`, registro `FASE`.
- Espacio: pausa.
- `+` / `−`: modo manual, barras ±5 puntos, `auto_control=False`. El suceso pasa a ser `PasoManual`.
- `E`: empieza EXP1; `N`: siguiente; `L`: LIVE; `A`: control automático.

Al cambiar de modo, `EventEngine.clear` vacía la cola y el modo nuevo cita su primer suceso.

**C) Si `paused`: `continue`**

No se ejecuta física. Con `dt=0` en el dibujo, las partículas tampoco se mueven.

**D) Avance del modelo**

Como mucho un `engine.step()` por frame, cuando ha pasado `FRAME_GATE_S` de tiempo de pared. El reloj de simulación salta a la hora que el suceso tenía citada. Al terminar, el propio suceso cita el siguiente con la media de vuelo del lote.

| Modo | Suceso |
|---|---|
| Experimentos | `TickExperimento` ejecuta `tour.tick`. Al cerrar un EXP se exporta `expN.json` y el HTML de esa sesión |
| LIVE manual | `PasoManual` llama a `_manual_physics_step` |
| LIVE automático | `CicloTermicoNeutronico` llama a `apply_thermal_neutron_step` |

Si cambia el SCRAM, se registra la decisión.

**E) Al salir del bucle**

`logger.export_telemetry()`, publicación de gráficas de la sesión y `dashboard.close()`.

## `_manual_physics_step`

Misma física que el ciclo automático y el mismo SCRAM por temperatura, sin el retoque de barras por `keff`. Las barras solo cambian por la entrada del operador. El salto de reloj lo cita `arm_manual_cycle`.

---

# 8. Visualización

## `src/visualization/dashboard.py` — `ReactorDashboard`

### Qué construyes en `__init__`

- Tamaño ventana, `sim_speed` por defecto 0.35 (lento didáctico).
- Rectángulos: botón reiniciar, track del slider, 4 botones EXP.
- Si no `headless`: `pygame.init`, fuentes, `CoreView`, reloj FPS.

### `render(state, ui) -> bool`

1. Lee `ui` (modo, pausa, mensaje…).
2. Procesa eventos pygame:
   - QUIT → `False`
   - resize → relayout
   - teclas → guarda `_last_key` (F11 fullscreen, etc.)
   - click reinicio / EXP / drag slider de velocidad
3. Calcula `dt` (0 si pausa).
4. Dibuja fondo, panel izquierdo (números del estado + líneas EXP), `core_view.draw`, barra de controles.
5. `pygame.display.flip`, `clock.tick(60)`.
6. `True` si sigue abierta.

### Consumidores que usa `run_gui`

- `consume_key()` — una tecla y la borra.
- `consume_restart_click()` / `consume_experiment_click()`.

**Formulación:** el panel no calcula el `keff`. Muestra el estado y recoge la entrada.

---

## `src/visualization/core_views.py` — `CoreView`

`draw(surface, state, dt)`:

1. Título “PLANTA PWR”.
2. Vasija + agua (color según N).
3. Bloque combustible.
4. **2 barras** cuya altura sigue `control_rods_pct` (suavizado si `dt>0`); rojas si SCRAM.
5. Sincroniza `NeutronField` a `min(30, active_neutrons)` — **1 partícula ≈ 1 neutrón de estado**.
6. Actualiza partículas si no hay pausa.
7. Dibuja tuberías / “RED” con animación según `flow_speed` (EXP4).
8. Banner de fase y etiqueta de moderación (EXP2).

---

## `src/visualization/particles.py`

### `NeutronParticle`

Posición, velocidad, vida, tipo visual.

### `NeutronField`

- `sync_population(target, bounds)`: crea/elimina partículas hasta igualar el contador del estado (posiciones uniformes aleatorias).
- `update(...)`: mueve, rebota en paredes, si toca barra se “absorbe” (desaparece), si pasa cerca del combustible puede flash de fisión visual y, si keff>1, spawnear otra partícula.

**Importante en oral:** “Esto es **cosmético**. La física seria está en `physics.py`. Si las absorciones visuales bajan el dibujo, `CoreView` vuelve a sincronizar al N real.”

---

## `src/visualization/experiment_panel.py`

- Textos / líneas del panel.
- Clase `ExperimentTour`: lista de 4 pasos, `jump_to`, `start_current`, `advance_and_start`, `tick` delegando en `LiveExperimentSession`, `panel_lines()` para el texto lateral.

---

## `src/visualization/live_experiments.py` — corazón de EXP1–4 en GUI

### `_physics_step(...)`

Como el control loop, pero con extras didácticos:

- `rod_bias`: la física usa `barras_efectivas = barras - bias` **sin cambiar** las barras del estado → en EXP2 “parece 45 %” pero la reactividad se desvía (moderación).
- `allow_scram=False` + `clamp_temp`: en EXP2 puedes ver el desvío térmico sin disparar SCRAM.
- `heat_scale` / `power_scale`: ganan o pierden calor según fase de moderación.

### `LiveExperimentSession`

Campos: índice, título, goal, method, fase, pasos, muestras keff/MWe, result, banner, etc.

#### `create(index)`

Rellena metadatos EXP1–4 y `steps_per_phase` (55, o 35 en EXP3).

#### `start` / `_setup_phase`

Reinicia contadores y **configura el estado** según experimento/fase:

| EXP | Qué fuerzas en cada fase |
|---|---|
| 1 | Barras fijas 0→25→50→75→100; midiendo keff MC |
| 2 | Barras fijas 45 %; cambia flight/bias/heat |
| 3 | Fase0: 45 % OK → Fase1: barras **0 %** → Fase2: SCRAM 100 % → Fase3: recuperación ~45 % |
| 4 | Barras 45 %; flujo 9k→14k→18k→24k |

#### `tick(state) -> bool`

Cada llamada:

1. Suma un paso.
2. Según `index`, hace física + acumula muestras.
3. Si acaba la fase, guarda resultado parcial y pasa a la siguiente o marca `status="done"` y rellena `result`.
4. Devuelve `False` cuando el experimento terminó.

**EXP1 detalle:** el `keff` de la fase es el cociente acumulado de producidos y destruidos del lote del núcleo (`_phase_prod` / `_phase_dest`). No hay una muestra paralela de 2000 neutrones.

**EXP3 detalle:** el salto de criticidad no aparece porque el 45 % falle por sí solo. En la fase de fallo las barras quedan al 0 % y se añade una inyección. El SCRAM se dispara por temperatura.

---

# 9. Scripts offline / validación

## `src/scripts/run_experiments.py`

Cuatro funciones independientes (PDF runner, sin pygame):

1. **Exp1:** para cada % de barras, 20 lotes MC de 5000 neutrones → keff medio → elige el más cerca de 1.
2. **Exp2:** tres medias de vuelo. La vida media sale de 800 exponenciales aparte del lote. La potencia de cada tramo no depende de esa media.
3. **Exp3:** barras al 0 %, inyección de 25000 neutrones en el paso 8, barras bloqueadas hasta el SCRAM.
4. **Exp4:** caudales 10000, 14000, 18000 y 22000. La eficiencia queda en 0,33.

No es el recorrido de la ventana. La ventana usa la vida media del lote, una inyección sobre la población visible y los caudales 9000, 14000, 18000 y 24000.

`main()` escribe `logs/experimentos/pdf_runner_<fecha>/resultados_experimentos.json` y copia el mismo JSON en `logs/experimentos/resultados_experimentos.json`.

## `src/scripts/validate_experiments_report.py`

1. `run_experiment(index, seed, logger?)` — crea sesión live, hace hasta 5000 `tick`, guarda trace.
2. `build_report` — EXP1–4 con semillas fijas.
3. `build_charts` — compacta series para gráficas.
4. `write_report` escribe `logs/validacion/<sesión>/report_experimentos.json` y `graficas_validacion.html` en esa misma carpeta. La ventana guarda el HTML en `logs/validacion/<sesión de la interfaz>/`.
5. `main()` además deja logs académicos de la corrida.

**Formulación:** es el mismo guion de los experimentos de la ventana, sin interfaz y medible en la integración continua.

## `src/scripts/read_pdf_spec.py`

Smoke del PDF de especificación (CI).

---

# 10. Tests (qué demuestran, no solo “hay tests”)

| Zona | Idea |
|---|---|
| `tests/unit/test_physics.py` | probs suman 1, keff, suelo de N, SCRAM no runaway |
| `tests/unit/test_event_engine.py` | cola vacía, orden temporal, mismo timestamp preserva orden |
| `tests/unit/test_entities.py` | validación Pydantic / SCRAM por T |
| `tests/unit/test_logger*.py` | crea carpeta, líneas académicas, rutas |
| `tests/unit/test_run_gui_helpers.py` | EXP1 barre barras; EXP2 fijas; EXP3 trip; SCRAM recupera |
| `tests/integration/*` | runner PDF + bucle simulación integrado |
| `tests/validation/*` | invariantes seguridad, Monte Carlo, informe live EXP, spec |

---

# 11. CI — `.github/workflows/ci-physics.yml`

Tres jobs en cadena conceptual:

1. **Lint/tipos** — Ruff + Mypy.  
2. **Unitarios** 3.12 y 3.13.  
3. **Integración + validación** — `pytest tests/`, `run_experiments.py`, `validate_experiments_report`, sube artefactos.

Si falla lint, no llega a la validación grande.

---

# 12. Docs / assets / logs (rápido)

| Ruta | Rol |
|---|---|
| `docs/mod_*.pdf` | Apuntes asignatura |
| `docs/teoria_modulos_vs_codigo.md` | Temario ↔ código |
| `docs/arquitectura_orientada_a_eventos.md` | Por qué es DES |
| `docs/especificacion_actualizada.md` | Especificación vigente |
| `docs/traceability.md` | Requisito, código y qué comprueba cada prueba |
| `assets/reactorpwr.ico` | Icono exe |
| `logs/simulaciones/...` | Suite por sesión |
| `logs/experimentos/...` | Runner PDF |
| `logs/validacion/<sesión>/` | Informe JSON y `graficas_validacion.html` de esa sesión |

---

# 13. Recorrido corto del código

1. **Estado** → `entities.py`  
2. **Evento / cola / reloj** → `base_event.py` + `event_engine.py`  
3. **Azar y calor** → `physics.py`  
4. **Un tick LIVE** → `control_loop.apply_thermal_neutron_step`  
5. **Quién llama al tick** → `run_gui.main` (schedule+step)  
6. **Quién pinta** → `dashboard` + `core_views` + `particles`  
7. **EXP** → `live_experiments.tick`  
8. **Pruebas** → `tests/` + Actions  

---

*Guía de ficheros del repositorio. Complementa el código y [`especificacion_actualizada.md`](especificacion_actualizada.md).*
