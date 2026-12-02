# Por qué ReactorPWR está orientado a eventos (DES)

Documento de defensa oral: **arquitectura**, relación con el temario UJA y enlace con el **plan de la iteración 2** (`develop2`).

Complementa:
- [`guia_archivos.md`](guia_archivos.md) — qué hace cada fichero  
- [`teoria_modulos_vs_codigo.md`](teoria_modulos_vs_codigo.md) — temario `mod_*` ↔ código  

---

## 1. Respuesta corta (para abrir la defensa)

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

### Flujo LIVE (el que más limpio demuestra DES)

1. El bucle de interfaz acumula tiempo de simulación (`physics_dt`).  
2. Se llama `engine.schedule_event(dt=physics_dt, nombre="CicloTermicoNeutronico", callback=…)`.  
3. `engine.step()`:  
   - saca el evento más temprano de la cola,  
   - pone `reloj_global_t` / `state.sim_time`,  
   - ejecuta el callback (física + control),  
   - registra estado.  

Eso es **lista de eventos + reloj que salta + actualización de estado**.

---

## 4. Por qué esta arquitectura (y no otra)

| Alternativa | Por qué no es la elegida aquí |
|---|---|
| Solo ecuaciones continuas (ODE) | El temario y la spec empujan a **sucesos** (ciclo, SCRAM, fases de experimento). |
| Bucle fijo sin cola | Pierdes el concepto de **agenda** y de prioridad temporal; cuesta extender nuevos tipos de suceso (fallo, mantenimiento…). |
| Todo en la GUI | Mezclaría presentación con modelo; la asignatura separa modelo, motor y experimentación. |

**Ventaja académica:** puedes explicar SCRAM, ciclo neutrónico o (mañana) ticks de experimento como **tipos de evento** enchufables al mismo motor, sin reescribir la ventana pygame.

---

## 5. Separación de capas (frase para el profesor)

1. **Modelo de estado** — qué es cierto en un instante (`CoreState`).  
2. **Motor DES** — cuándo y en qué orden ocurren los cambios (`EventEngine` / `Evento`).  
3. **Dinámica** — qué leyes aplican al dispararse un suceso (`physics` + `control_loop`).  
4. **Experimentación** — escenarios y métricas (EXP1–4).  
5. **Presentación** — dibujo y controles (dashboard / core_views / particles).  

La GUI puede ir a 60 FPS; el **modelo** avanza por sucesos. Eso es coherente con “simulación orientada a eventos” aunque la pantalla se redibuje continuamente.

---

## 6. Honestidad técnica (importante en oral)

Hoy el DES está **completo y limpio en modo LIVE automático**.

| Camino | ¿Pasa por `EventEngine`? | Comentario |
|---|---|---|
| LIVE + control automático | **Sí** | `schedule_event` + `step` |
| LIVE manual (+/− barras) | Parcial | Física directa + avance de reloj a mano |
| Experimentos live (EXP1–4) | Parcial | `tour.tick(state)` usa la misma física, pero el tick no se encola aún como `Evento` |

**Cómo defenderlo sin pillarte:**  
> “La arquitectura del motor es DES; el contrato de estado y la dinámica son únicos. LIVE demuestra la cola de eventos. Los experimentos live reutilizan la dinámica del dominio; la unificación total de EXP/manual en la cola es el siguiente refinamiento arquitectónico (iteración 2), sin cambiar la física numérica.”

No digas que “todo el programa es un único heap de eventos al 100 %” — di la verdad: **motor DES + caminos de experimento que aún no están encolados**.

---

## 7. Relación con el plan de mañana (`develop2`)

Plan vigente (iteración 2): logs/gráficas → icono → **DES unificado + VA explícitas**.

| Bloque del plan | Qué aporta a la arquitectura orientada a eventos |
|---|---|
| **A. Suite logs + gráficas** | Mejora **análisis de salidas** (Paso 5 del Tema 1): cada sesión/EXP deja evidencia reproducible. No cambia el DES, lo hace defendible. |
| **B. Icono exe** | Empaquetado / demo (implantación). Cosmético. |
| **C. Adaptación DES + VA** | Cierra el hueco de la §6: EXP y manual también `schedule_event` + `step`. Helpers U(0,1)/categórica/exponencial hacen explícito el Tema 3–4 en código. **Misma física; mejor relato arquitectónico.** |
| **D. Suelo SCRAM (opcional)** | Clarifica un apaño didáctico del estado, no del motor de eventos. |

**Orden sensato mañana:** primero que la demo deje logs/gráficas (para enseñar salidas); después el pase DES que el profesor asociará directamente a “lista de sucesos”.

**EXP3 visual:** no se toca el aspecto; solo, si se unifica DES, el *cómo* se programa el tick bajo el capó.

---

## 8. Diagrama mental “pregunta del profesor → respuesta”

| Pregunta | Respuesta en una frase | Señalas |
|---|---|---|
| ¿Dónde está el reloj? | `EventEngine.reloj_global_t` | `event_engine.py` |
| ¿Dónde está la lista de sucesos? | `event_queue` (heap) | `event_engine.py` |
| ¿Qué es un suceso? | `Evento(tiempo, nombre, callback)` | `base_event.py` |
| ¿Quién cambia el estado? | El callback del evento (p. ej. ciclo térmico) | `control_loop.py` |
| ¿La GUI es el simulador? | No; es la vista. El simulador es estado + motor + física | `run_gui.py` orquesta |
| ¿Está 100 % DES hoy? | LIVE sí; EXP/manual se unifican en el plan de iteración 2 | esta doc §6–7 |

---

## 9. Cierre para el tribunal

ReactorPWR no es “un juego de barras con números”. Es un **modelo de simulación** con:

- variables de estado validadas,  
- **motor de eventos discretos**,  
- dinámica estocástica,  
- experimentación y validación.

La orientación a eventos es la columna vertebral del LIVE y el marco al que se están alineando el resto de caminos de avance — explícitamente recogido en el plan de trabajo de `develop2`.

---

*Documento de arquitectura para defensa — Diseño de modelos de simulación (UJA).*
