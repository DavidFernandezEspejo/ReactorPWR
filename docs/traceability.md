# Trazabilidad de la especificación

La correspondencia siguiente usa [`especificacion_actualizada.md`](especificacion_actualizada.md) como texto del modelo. El PDF inicial sigue en `docs/` y las diferencias quedan citadas en esa especificación, apartado por apartado.

## Cobertura

| Bloque | Implementación | Estado |
|---|---|---|
| Análisis del núcleo y del circuito primario | `src/models/entities.py`, `src/core/physics.py` | Modelo académico, con las escalas de la especificación vigente |
| Ciclo neutrónico (vuelo e interacción en el mismo lote) | `simulate_neutron_generation` en `src/core/physics.py` | Cubierto. El PDF inicial separaba nacimiento, espera e interacción |
| Reloj = suma de medias de vuelo | `arm_thermal_cycle`, `arm_manual_cycle`, `arm_experiment_cycle` en `src/scripts/run_gui.py` | Cubierto |
| Cola de sucesos | `src/events/base_event.py`, `src/core/event_engine.py` | Cubierto. El suceso planificado es el ciclo, el paso manual o el tick de experimento |
| Variables de estado | `CoreState` | Cubierto, con suelo, techo y paso máximo de población |
| Ajuste de barras | `apply_thermal_neutron_step` en `src/core/control_loop.py` | Cubierto. El caudal no es salida de este ajuste |
| SCRAM a 350 °C y liberación a 318 °C | `control_loop.py` y el validador de `CoreState` | Cubierto. Se evalúa al final del ciclo |
| SCRAM fuerza inserción 1 en el sorteo | `interaction_probabilities(..., scram_active=True)` | Cubierto |
| Temperatura dependiente del caudal y potencia de ventana | `calculate_thermodynamics` y la escala de `control_loop.py` | Cubierto. El factor 0,33 permanece en el balance de referencia |
| Experimentos 1 a 4 de la ventana | `src/visualization/live_experiments.py` | Cubierto |
| Informe numérico de consola | `src/scripts/run_experiments.py` | Segundo recorrido, sin `EventEngine` |
| Registros por sesión | `src/utils/logger.py` | `logs/simulaciones/<sesión>/`, `logs/experimentos/<sesión>/expN.json`, `logs/validacion/<sesión>/graficas_validacion.html` |
| Resumen y mapa | `docs/spec_summary.md`, `docs/como_corre_la_aplicacion.md` | Cubierto |

## Pruebas

| Módulo | Pruebas |
|---|---|
| `CoreState` | `tests/unit/test_entities.py` |
| `Evento` | `tests/unit/test_events.py` |
| `EventEngine` | `tests/unit/test_event_engine.py` |
| `SimulationLogger` | `tests/unit/test_logger.py` |
| `ReactorDashboard` | `tests/unit/test_dashboard.py` |
| `CoreView` | `tests/unit/test_core_view.py` |
| Física, vuelos y SCRAM | `tests/unit/test_physics.py` |
| Reloj y mediciones de EXP1 y EXP2 | `tests/unit/test_run_gui_helpers.py` |
| Gráficas | `tests/unit/test_charts_html.py` |
| Informe pedagógico de la ventana | `tests/validation/` |

## Diagramas

- Secuencia general: `docs/diagrams/diagramasecuencia.puml`
- Bucle de control: `docs/diagrams/behavioral/puml/control_loop.puml`
- Máquina de estados del SCRAM: `docs/diagrams/behavioral/puml/scram_state_machine.puml`
- Registro y telemetría: `docs/diagrams/behavioral/puml/logging_flow.puml`
- Validación en integración continua: `docs/diagrams/behavioral/puml/ci_validation_flow.puml`
- Clases: `docs/diagrams/structural/puml/diagramaclases.puml`
- Componentes de ejecución: `docs/diagrams/structural/puml/runtime_components.puml`
- Dependencias: `docs/diagrams/structural/puml/module_dependencies.puml`

## Límites del modelo

1. El modelo es académico. No reproduce una central.
2. El neutrón no es una entidad con su propio suceso de colisión. El vuelo de cada neutrón del lote se sortea en el ciclo, y la media cita el ciclo siguiente.
3. `src/scripts/run_experiments.py` recorre los cuatro experimentos con otro bucle y otras muestras. La ventana y el informe live usan el lote del núcleo.
4. Los ejecutables de `dist/` son artefactos locales de empaquetado y no se versionan.
