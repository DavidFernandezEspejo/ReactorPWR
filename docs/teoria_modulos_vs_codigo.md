# Temario `mod_*` ↔ código ReactorPWR

Cada bloque de los PDF de teoría (UJA, Diseño de modelos de simulación) se enlaza con lo que hace la aplicación y con el fragmento de código que lo implementa. La especificación del modelo es [`especificacion_actualizada.md`](especificacion_actualizada.md).

Fuentes:
- [`mod_1_dms_1.pdf`](mod_1_dms_1.pdf) — Módulo 1, Tema 1  
- [`mod_1_dms_2.pdf`](mod_1_dms_2.pdf) — Módulo 1, Tema 2  
- [`mod_2_dms_3.pdf`](mod_2_dms_3.pdf) — Módulo 2, Tema 3 (distribuciones de entrada)  
- [`mod_2_dms_4.pdf`](mod_2_dms_4.pdf) — Módulo 2, Tema 4 (generación/verificación de series U(0,1))

---

## Cómo leer este documento

1. Localizar el concepto del temario.
2. Leer la fila de la aplicación.
3. Abrir el archivo y la función citados.

---

# Módulo 1 — Tema 1 (`mod_1_dms_1`)  
## Simulación: definiciones y aplicaciones

### 1.1 Simulación como imitación de un sistema real

| | |
|---|---|
| **Teoría** | La simulación usa el ordenador para imitar el comportamiento de un sistema a partir de supuestos matemáticos/lógicos cuando no conviene (o no se puede) experimentar en el sistema real. |
| **En la app** | No operamos un reactor nuclear real: construimos un **modelo matemático-estocástico** del núcleo PWR y experimentamos con él (LIVE + EXP1–4). |
| **Código** | Entrada GUI: [`src/scripts/run_gui.py`](../src/scripts/run_gui.py). Estado del modelo: [`src/models/entities.py`](../src/models/entities.py) (`CoreState`). |

### 1.2 Sistema, modelo y variables de estado

| | |
|---|---|
| **Teoría** | El **estado** se describe con un conjunto de variables en un instante. Sistemas **discretos**: el estado salta en instantes separados. |
| **En la app** | El estado es `CoreState`: tiempo, neutrones, barras, flujo, T, keff, potencia, SCRAM. El reloj avanza a saltos cuando se procesa un suceso (DES), no de forma continua diferencial. |
| **Código** | ```7:14:src/models/entities.py``` campos de estado; ```42:56:src/core/event_engine.py``` avance de `reloj_global_t` al ejecutar un evento. |

### 1.3 Discreto vs continuo (y híbridos en la práctica)

| | |
|---|---|
| **Teoría** | Clasificación no siempre estricta; muchos modelos mezclan ideas. |
| **En la app** | **Discreto en el tiempo de control** (eventos / ticks). La termodinámica dentro del tick es una actualización algebraica simplificada (no ODE continua). Las partículas en pantalla son visualización continua aparente, pero cosméticas. |
| **Código** | Eventos: [`event_engine.py`](../src/core/event_engine.py). Termodinámica: `calculate_thermodynamics` en [`physics.py`](../src/core/physics.py). Partículas: [`particles.py`](../src/visualization/particles.py). |

### 1.4 Por qué simular (ventajas frente a analítico / sistema real)

| | |
|---|---|
| **Teoría** | Sistemas probabilísticos complejos; riesgo/coste del real; analítico imposible o demasiado simplificado. |
| **En la app** | Un PWR real es inaccesible y peligroso; un modelo analítico cerrado de toda la planta no es el objetivo académico. Monte Carlo de interacciones + control + SCRAM permite **experimentar escenarios** (moderación, fallo de barras, flujo). |
| **Código** | Estocástica: `simulate_neutron_batch` en [`physics.py`](../src/core/physics.py). Escenarios: [`live_experiments.py`](../src/visualization/live_experiments.py). |

### 1.5 Pasos de un estudio de simulación

La teoría lista: formulación → datos → modelo → V&V → experimentación → implantación.

| Paso teórico | Cómo lo cubre ReactorPWR | Código / artefacto |
|---|---|---|
| 1. Formulación del problema | Spec PWR + cuestiones (equilibrio, moderación, SCRAM, rendimiento) | [`docs/spec_summary.md`](spec_summary.md), PDF de especificación |
| 2. Recolección/análisis de datos | Hipótesis de entrada (probs base, medias de vuelo) — modelo académico sin planta real | Constantes en [`physics.py`](../src/core/physics.py) (`P_FISION_BASE`, etc.) |
| 3. Desarrollo del modelo | Estado + eventos + física + GUI | `entities`, `events`, `physics`, `control_loop`, `run_gui` |
| 4. Verificación y validación | Tests unit/integration/validation + CI | [`tests/`](../tests/), [`.github/workflows/ci-physics.yml`](../.github/workflows/ci-physics.yml) |
| 5. Experimentación y análisis | EXP1–4 + informes JSON/logs | `live_experiments`, `run_experiments`, `validate_experiments_report`, `logs/` |
| 6. Implantación / aceptación | Ejecutable + bat + README para demo al usuario/profesor | `run_reactor.py`, `ReactorPWR.bat`, `README.md` |

**Formulación:** la verificación pregunta si el modelo está bien construido (pruebas e integración continua). La validación pregunta si se comporta como el sistema conceptual de la especificación (SCRAM, `keff` frente a barras).

---

# Módulo 1 — Tema 2 (`mod_1_dms_2`)  
## Construcción de modelos de simulación

### 2.1 Estructura lógica y sucesos

| | |
|---|---|
| **Teoría** | El modelo se especifica por lógica de sucesos (p. ej. llegada / fin de servicio en una cola). Cada tipo de evento desencadena acciones y puede programar el siguiente. |
| **En la app** | El suceso planificado es el ciclo térmico-neutrónico, el paso manual o el tick de experimento. Al terminar, se cita a sí mismo con la media de vuelo del lote. El SCRAM se evalúa al final del ciclo, sin hora propia. |
| **Código** | Definición del suceso: [`base_event.py`](../src/events/base_event.py). Cola + reloj: [`event_engine.py`](../src/core/event_engine.py). Programación desde GUI: `engine.schedule_event(... CicloTermicoNeutronico ...)` en [`run_gui.py`](../src/scripts/run_gui.py). |

### 2.2 Elementos del modelo: entidades, atributos, recursos

| Concepto temario | Analogía en ReactorPWR | Código |
|---|---|---|
| Entidades | Neutrones (población agregada; en GUI también partículas visuales) | `active_neutrons` en `CoreState`; `NeutronField` en `particles.py` |
| Atributos / estado | Barras %, T, keff, SCRAM, flujo | `CoreState` |
| Recursos / mecanismos | Barras de control, circuito de refrigeración (flujo) | `control_rods_pct`, `coolant_flow` |
| Contadores / acumuladores | Telemetría histórica, traces de experimentos | `SimulationLogger`, traces en `validate_experiments_report` |

### 2.3 Lista de eventos y reloj de simulación

| | |
|---|---|
| **Teoría** | Hay una **lista de sucesos futuros**; el reloj salta al tiempo del próximo evento; se ejecuta; se actualiza estado y lista. |
| **En la app** | Exactamente: `event_queue` es un heap `(tiempo, contador, Evento)`. `step()` hace pop del mínimo, pone `reloj_global_t`, ejecuta callback, loguea estado. |
| **Código** | ```21:56:src/core/event_engine.py``` |

### 2.4 Orientación a eventos

| | |
|---|---|
| **Teoría** | “La simulación siempre está orientada a los eventos” (apuntes): el progreso lo marcan los sucesos, no un bucle continuo físico real. |
| **En la app** | LIVE automático, paso manual y experimentos de la ventana avanzan por `EventEngine`. El runner de consola `run_experiments.py` es un segundo recorrido, sin cola. |
| **Código** | LIVE: `run_gui.py` + `EventEngine`. Física compartida: `apply_thermal_neutron_step` en [`control_loop.py`](../src/core/control_loop.py). |

### 2.5 Ejemplo clásico cola 1 servidor ↔ nuestro “ciclo”

En clase: llegada / salida actualizan cola y agenda.  
En ReactorPWR: el “servidor” conceptual es el **núcleo**; el “trabajo” es el **lote de neutrones** del ciclo; el resultado actualiza población, keff, T, y puede disparar SCRAM (otro suceso lógico de emergencia).

```40:79:src/core/control_loop.py
# tick: Monte Carlo → keff → población → T/MWe → SCRAM o control de barras
```

### 2.6 Condiciones iniciales y de parada

| | |
|---|---|
| **Teoría** | Hay que fijar estado inicial y criterio de fin. |
| **En la app** | LIVE arranca ~24 neutrones, barras 45 %, T≈290 °C. Experimentos terminan cuando la sesión marca `status="done"` tras N fases/pasos. |
| **Código** | `_reset_live` en `run_gui.py`; fin de fases en `live_experiments.py`. |

---

# Módulo 2 — Tema 3 (`mod_2_dms_3`)  
## Modelado de distribuciones de probabilidad de entrada

### 3.1 Importancia de las entradas aleatorias

| | |
|---|---|
| **Teoría** | Las VA de entrada (tiempos, fallos, tipos…) son hipótesis de modelado; si fallan, las salidas engañan. |
| **En la app** | Entradas aleatorias principales: (1) tipo de interacción por neutrón; (2) tiempos de vuelo para vida media (EXP2). Hipótesis explícitas y documentadas (modelo académico, no ajuste a planta real). |
| **Código** | [`physics.py`](../src/core/physics.py). |

### 3.2 Tres técnicas cuando hay datos (y la nuestra)

| Técnica del temario | ¿La usamos? | Comentario |
|---|---|---|
| Usar datos empíricos crudos | No | No hay telemetría de planta real. |
| Distribución empírica | No | Idem. |
| Ajustar familia teórica | **Parcial / por hipótesis** | Elegimos familias teóricas *a priori* (uniforme→categórica; exponencial para vuelo), coherente con “ausencia de datos” + conocimiento del dominio. |

### 3.3 Distribución uniforme U(0,1) → observación categórica

| | |
|---|---|
| **Teoría** | Casi todas las VA se generan transformando números U(0,1). Una VA discreta con probs \(p_i\) se obtiene particionando [0,1]. |
| **En la app** | Cada neutrón del lote tira `dado = np.random.random()` ∈ U(0,1). Si `dado < p_fision` → fisión; si `< p_fision+p_captura` → captura; si no → fuga. |
| **Código** | ```58:68:src/core/physics.py``` y probs en `interaction_probabilities` (```31:48:src/core/physics.py```). |

**Formulación:** no es una uniforme usada como tiempo de servicio. Es el generador U(0,1) del temario aplicado a una variable categórica de tres salidas.

### 3.4 Distribución exponencial

| | |
|---|---|
| **Teoría** | Típica de tiempos entre eventos independientes; propiedad de falta de memoria. |
| **En la app** | Cada neutrón del lote sortea un vuelo `Exp(τ)`. La vida media de la fase y el salto de reloj son la media de esos vuelos. |
| **Código** | ```109:116:src/core/physics.py``` `np.random.exponential(...)`. |

### 3.5 Otras familias del tema (Normal, Poisson, Weibull, triangular, beta…)

| | |
|---|---|
| **Teoría** | Catálogo amplio de continuas/discretas y bondad de ajuste. |
| **En la app** | **No** están todas implementadas como entradas del núcleo. Multiplicidad de fisión es constante académica (`NEUTRONS_PER_FISSION = 3`), no Poisson. |
| **Alcance** | El modelo usa U(0,1) categórica y la exponencial de vuelo. Ampliar el catálogo de familias queda fuera del modelo actual. |

### 3.6 Selección sin datos (temario)

| | |
|---|---|
| **Teoría** | Sin datos: uniforme/triangular/beta según conocimiento min/max/modo. |
| **En la app** | Probabilidades base calibradas didácticamente; media de vuelo elegida como parámetro de escenario (pobre/media/rica moderación vía `mean_flight` + bias en EXP2). |

---

# Módulo 2 — Tema 4 (`mod_2_dms_4`)  
## Generación y verificación de series aleatorias

### 4.1 Papel de U(0,1)

| | |
|---|---|
| **Teoría** | Corazón de la simulación estocástica: series i.i.d. Uniforme(0,1) + transformación. |
| **En la app** | Usamos el generador de NumPy (`np.random`), no un LCG propio. Eso es estándar en proyectos software; el concepto pedagógico (todo sale de U(0,1)) se cumple. |
| **Código** | `np.random.random()` / `np.random.exponential` / `np.random.seed` en física y experimentos. |

### 4.2 Generadores congruenciales / verificación (χ², rachas, huecos…)

| | |
|---|---|
| **Teoría** | LCG, tests de aleatoriedad e independencia. |
| **En la app** | **No** reimplementamos LCG ni batería de tests estadísticos del generador. Delegamos en NumPy (generador moderno). |
| **Qué sí verificamos** | Comportamiento del **modelo**: probs normalizadas, keff subcrítico en SCRAM, monotonia keff vs barras, trip SCRAM, etc. (`tests/validation/`). |

**Formulación:** la verificación cubre el modelo y sus salidas. El generador es el de NumPy. Un congruencial propio quedaría como anexo.

### 4.3 Reproducibilidad (semillas)

| | |
|---|---|
| **Teoría** | Series deterministas con semilla permiten repetir experimentos. |
| **En la app** | `np.random.seed(seed)` en runners y validación (p. ej. EXP1 seed=11, EXP2 seed=3…). |
| **Código** | [`validate_experiments_report.py`](../src/scripts/validate_experiments_report.py), [`run_experiments.py`](../src/scripts/run_experiments.py). |

---

# Puente: especificación PWR ↔ experimentos ↔ teoría

| Experimento app | Pregunta física | Ideas del temario que demuestra |
|---|---|---|
| **EXP1** barras 0/25/50/75/100 % | ¿Dónde keff≈1? | Experimentación sistemática; análisis de salidas (keff vs factor de control) |
| **EXP2** moderación | Vida media de los vuelos del tramo, y desvío de `keff`, temperatura y potencia con barras reales al 45 % | Exponencial; el régimen añade sesgo de inserción y escala de calor, porque `τ` no entra en la probabilidad de fisión |
| **EXP3** fallo → SCRAM | Transitorio de seguridad | Parada por temperatura; las barras quedan al 0 % hasta el disparo |
| **EXP4** caudal | Temperatura del primario al cambiar el flujo, con barras quietas | Entrada determinista (caudal) y salida térmica; la potencia de ventana sigue a los neutrones producidos |

Código EXP live: [`live_experiments.py`](../src/visualization/live_experiments.py).  
Informe medido: [`validate_experiments_report.py`](../src/scripts/validate_experiments_report.py).

---

# Verificación y validación (cierre transversal)

| Concepto | En ReactorPWR |
|---|---|
| **Verificación** (“¿bien construido?”) | Tipado Pydantic, Ruff/Mypy, tests unitarios del motor de eventos y física |
| **Validación** (“¿fiel al sistema conceptual?”) | Tests SCRAM/Monte Carlo/spec; informe EXP1–4 con asserts pedagógicos; CI job de validación grande |
| **Análisis de salidas** | `logs/simulaciones/<sesión>/`, `logs/experimentos/<sesión>/expN.json`, `logs/validacion/<sesión>/graficas_validacion.html` |

---

# Chuleta rápida pregunta → respuesta

| Pregunta | Respuesta | Dónde |
|---|---|---|
| ¿Es DES? | Sí: cola de eventos + reloj que salta | `Evento`, `EventEngine` |
| ¿Variables de estado? | Las de `CoreState` | `entities.py` |
| ¿De dónde sale el azar? | U(0,1) categórica + Exp de vuelos | `physics.py` |
| ¿SCRAM? | Si T>350 → barras 100 % y bloqueo de fisiones | `entities` + `control_loop` + probs con `scram_active` |
| ¿Validación? | tests/validation + CI + informe EXP | `tests/validation`, workflow |
| ¿Por qué EXP3 saca barras? | Escenario de **fallo forzado**, no contradice el 45 % estable de EXP2/4 | `live_experiments` fase 2 |
| ¿LCG propio? | No; NumPy. Concepto U(0,1) sí | honestidad académica |

---

*Mapa del temario sobre el código. Complementa [`guia_archivos.md`](guia_archivos.md).*
