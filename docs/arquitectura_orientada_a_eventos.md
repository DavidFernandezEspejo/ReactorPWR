# Por qué ReactorPWR está orientado a eventos (DES)

Arquitectura del simulador, relación con el temario y estado del motor de eventos en la ventana. La especificación del ciclo es [`especificacion_actualizada.md`](especificacion_actualizada.md). El detalle del reloj está en [`arreglo_reloj_exp1_exp2.md`](arreglo_reloj_exp1_exp2.md).

Complementa:
- [`guia_archivos.md`](guia_archivos.md) — qué hace cada fichero  
- [`teoria_modulos_vs_codigo.md`](teoria_modulos_vs_codigo.md) — temario `mod_*` ↔ código  

---

## 1. Respuesta corta

> El simulador está **orientado a eventos discretos (DES)**: el tiempo no “fluye” de forma continua en el motor; **salta** al instante del próximo suceso programado. Cada suceso (`Evento`) ejecuta una acción (callback), actualiza el estado (`CoreState`) y puede dejar traza en el logger. Eso es la arquitectura que pide la asignatura al hablar de lista de sucesos, reloj de simulación y orientación a eventos.

---

## 2. Qué significa “orientado a eventos” en la asignatura

En el Tema 2 (`mod_1_dms_2`) la construcción del modelo se basa en:

1. **Tipos de sucesos** que cambian el estado (llegada, fin de servicio, etc.).  
2. Una **lista / cola de sucesos futuros** ordenada por tiempo.  
3. Un **reloj** que avanza al tiempo del suceso más próximo.  
4. Al ejecutarlo: se actualiza el estado y, si hace falta, se **programan** nuevos sucesos.

Eso contrasta con un bucle “a paso fijo de reloj de pared” sin agenda: en DES, **manda la agenda de eventos**, no el tick de la pantalla.

---

## 3. Piezas de la arquitectura en código

```mermaid
flowchart TB
  subgraph gui [Capa presentacion]
    Dash[ReactorDashboard / CoreView]
  end
  subgraph orch [Orquestacion DES]
    EE[EventEngine]
    Ev[Evento]
    Q[Cola heap por tiempo]
  end
  subgraph dom [Dominio]
    CS[CoreState]
    CL[control_loop / physics]
  end
  subgraph out [Salidas]
    Log[SimulationLogger]
  end
  Dash -->|lee estado| CS
  EE -->|schedule_event / step| Q
  Q --> Ev
  Ev -->|callback| CL
  CL -->|muta| CS
  EE -->|reloj + log| Log
  EE --> CS
```

| Pieza | Rol arquitectónico | Archivo |
|---|---|---|
| `Evento` | Suceso discreto: tiempo, nombre, callback | [`src/events/base_event.py`](../src/events/base_event.py) |
| `EventEngine` | Reloj global + cola de prioridad + `step()` | [`src/core/event_engine.py`](../src/core/event_engine.py) |
| `CoreState` | Variables de estado del sistema | [`src/models/entities.py`](../src/models/entities.py) |
| `apply_thermal_neutron_step` | Acción típica del suceso “ciclo” | [`src/core/control_loop.py`](../src/core/control_loop.py) |
| `SimulationLogger` | Observabilidad / análisis de salidas | [`src/utils/logger.py`](../src/utils/logger.py) |
| GUI | Solo presenta y dispara controles; **no es el motor** | [`dashboard.py`](../src/visualization/dashboard.py), [`run_gui.py`](../src/scripts/run_gui.py) |

### Flujo de un ciclo

1. El suceso anterior, al terminar, citó el siguiente a `reloj + media de vuelo`. El primero usa `NOMINAL_MEAN_FLIGHT_S` (`1e-4` s).
2. La ventana pide como mucho un `engine.step()` por frame. `FRAME_GATE_S = 0,2` es el ritmo de dibujo.
3. `engine.step()`:
   - saca el suceso más temprano de la cola,
   - pone `reloj_global_t` y `state.sim_time` en esa hora,
   - ejecuta el callback (física y, en automático, control),
   - el callback vuelve a citar el suceso siguiente.

Eso es lista de sucesos, reloj que salta y actualización de estado. El nombre del suceso es `CicloTermicoNeutronico`, `PasoManual` o `TickExperimento`.

---

## 4. Por qué esta arquitectura (y no otra)

| Alternativa | Por qué no es la elegida aquí |
|---|---|
| Solo ecuaciones continuas (ODE) | El temario y la especificación organizan el modelo en sucesos (ciclo, SCRAM, fases de experimento). |
| Bucle fijo sin cola | El modelo perdería la agenda y la prioridad temporal. |
| Todo en la GUI | Mezclaría presentación y modelo. |

El ciclo automático, el paso manual y el tick de experimento son tres nombres de suceso sobre el mismo motor. El SCRAM no tiene hora propia: se evalúa al final del ciclo.

---

## 5. Separación de capas

1. **Modelo de estado** — qué es cierto en un instante (`CoreState`).  
2. **Motor DES** — cuándo y en qué orden ocurren los cambios (`EventEngine` / `Evento`).  
3. **Dinámica** — qué leyes aplican al dispararse un suceso (`physics` + `control_loop`).  
4. **Experimentación** — escenarios y métricas (EXP1–4).  
5. **Presentación** — dibujo y controles (dashboard / core_views / particles).  

La GUI puede ir a 60 FPS; el **modelo** avanza por sucesos. Eso es coherente con “simulación orientada a eventos” aunque la pantalla se redibuje continuamente.

---

## 6. Qué pasa por el motor

| Camino de la ventana | ¿Pasa por `EventEngine`? | Suceso |
|---|---|---|
| LIVE automático | Sí | `CicloTermicoNeutronico` |
| LIVE manual (`+` / `−`) | Sí | `PasoManual` |
| Experimentos 1 a 4 | Sí | `TickExperimento` |
| `src/scripts/run_experiments.py` | No | Bucle numérico de consola, usado por la integración continua |

Al cambiar de modo, `EventEngine.clear` vacía la cola y el modo nuevo cita su primer suceso. El runner de consola queda fuera de esa cola a propósito: es un segundo recorrido de los experimentos, documentado en [`como_corre_la_aplicacion.md`](como_corre_la_aplicacion.md).

---

## 7. Registros

Cada sesión de la ventana deja tres carpetas con el mismo nombre:

- `logs/simulaciones/<sesión>/`
- `logs/experimentos/<sesión>/expN.json`
- `logs/validacion/<sesión>/graficas_validacion.html`

El aspecto del experimento 3 se mantiene: 45 % estable, barras al 0 % con inyección, SCRAM y recuperación. El tick de ese experimento es un suceso de la misma cola.

---

## 8. Pregunta y respuesta

| Pregunta | Respuesta | Dónde |
|---|---|---|
| ¿Dónde está el reloj? | `EventEngine.reloj_global_t` | `event_engine.py` |
| ¿Dónde está la lista de sucesos? | `event_queue` (heap) | `event_engine.py` |
| ¿Qué es un suceso? | `Evento(tiempo, nombre, callback)` | `base_event.py` |
| ¿Quién cambia el estado? | El callback del suceso | `control_loop.py`, `live_experiments.py` |
| ¿La interfaz es el simulador? | La interfaz es la vista. El simulador es estado, motor y física | `run_gui.py` orquesta |
| ¿Los tres modos de la ventana usan la cola? | Sí. El runner de consola no | esta sección 6 |

---

## 9. Cierre

ReactorPWR es un modelo de simulación con variables de estado validadas, motor de eventos discretos, dinámica estocástica y experimentación. En la ventana, el ciclo automático, el paso manual y los cuatro experimentos avanzan por la misma cola. El salto de reloj es la media de vuelo del lote que acaba de ejecutarse.

---

*Arquitectura del simulador. Diseño de modelos de simulación (UJA).*
