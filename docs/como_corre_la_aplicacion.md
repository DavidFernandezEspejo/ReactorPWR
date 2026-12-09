# Cómo corre cada lógica

Mapa de ficheros: qué es la aplicación de ventana (LIVE y experimentos), qué solo sirve para tests o validación, y qué no entra en ninguna de las dos.

La aplicación que se abre en pantalla es una sola. El arranque es `ReactorPWR.sh` (Fedora) o `ReactorPWR.bat` (Windows). Los dos llaman a `run_reactor.py`, y ese llama a `src/scripts/run_gui.py`. Ahí el bucle elige el modo (LIVE o un experimento) y `EventEngine.step` ejecuta el suceso que ya estaba citado. El propio suceso, al terminar, agenda el siguiente con el vuelo medio de sus neutrones. El 0,2 s de la ventana solo marca cada cuánto pide el siguiente suceso, para que el dibujo no se dispare.

## 1. La aplicación de ventana

### Arranque

| Archivo | Función |
|---|---|
| `ReactorPWR.sh` | Lanzador en Fedora. Usa `.venv/bin/python` y `run_reactor.py`. |
| `ReactorPWR.bat` | Lanzador en Windows. Usa `.venv\Scripts\python.exe` o el `.exe` si existe. |
| `run_reactor.py` | Punto de entrada. Solo llama a `run_gui.main`. |
| `src/scripts/run_gui.py` | Bucle de la ventana. Decide qué suceso encolar. |

### Motor (LIVE y experimentos de la ventana)

| Archivo | Función |
|---|---|
| `src/core/event_engine.py` | Lista de sucesos (heap) y reloj. `schedule_event` apunta un suceso a `t + dt`. `step` salta el reloj y ejecuta la función. |
| `src/events/base_event.py` | El suceso: hora, nombre y función a ejecutar. |
| `src/models/entities.py` | Estado del núcleo (`CoreState`): neutrones, barras, temperatura, `keff`, potencia, SCRAM, flujo, tiempo. |
| `src/core/physics.py` | Lote de neutrones (fisión / captura / fuga), `keff`, temperatura y potencia. `simulate_neutron_generation` añade un tiempo de vuelo por neutrón de ese lote. |
| `src/core/control_loop.py` | El paso de LIVE automático: neutrones, calor y la rama SCRAM o barras. Constantes de SCRAM y el suelo didáctico de neutrones. |
| `src/utils/logger.py` | `logs/simulaciones/<sesión>/` siempre (traza, informe, telemetría). Al cerrar un EXP, `logs/experimentos/<la misma sesión>/expN.json`. |

### LIVE

Lo elige `run_gui.py` cuando el modo es `live`.

| Suceso | Cuándo | Función | Dónde está |
|---|---|---|---|
| `CicloTermicoNeutronico` | LIVE al abrir, y tras la tecla `A` | `apply_thermal_neutron_step` | `src/core/control_loop.py` |
| `PasoManual` | Solo con `+` o `−` (el automático se apaga) | `_manual_physics_step` | `src/scripts/run_gui.py` |

Dentro de `CicloTermicoNeutronico`, en este orden: lote de neutrones, `keff`, población, temperatura y potencia. Después una sola rama: SCRAM si la temperatura pasa de 350 °C, liberación si baja de 318 °C, o un retoque de barras si `keff` se sale de 0,97–1,03.

`PasoManual` hace la misma física y el mismo SCRAM. Las barras no se mueven solas.

### Experimentos de la ventana (EXP1–4)

No reutilizan `CicloTermicoNeutronico`. Usan el mismo motor y el mismo reloj, con otro suceso.

| Suceso | Función | Dónde está |
|---|---|---|
| `TickExperimento` | `tour.tick` → `session.tick` | `src/visualization/experiment_panel.py` y `src/visualization/live_experiments.py` |

| Archivo | Función |
|---|---|
| `src/visualization/experiment_panel.py` | El tour: qué experimento está activo, saltar con EXP1–4, pasar al siguiente. |
| `src/visualization/live_experiments.py` | El guion de cada experimento. Barras fijas y fases. EXP1, EXP2 y EXP4 no disparan SCRAM. EXP3 sí: 45 % estable, barras a 0 % hasta el disparo, SCRAM, vuelta a 45 %. |

La física del núcleo es la de `physics.py` / `control_loop.py`. El control automático de LIVE no corre durante el experimento.

### Lo que se ve

| Archivo | Función |
|---|---|
| `src/visualization/dashboard.py` | Ventana pygame: panel, botones, slider, teclas. No calcula la física. |
| `src/visualization/core_views.py` | Dibujo de la vasija, barras, tuberías y turbina. |
| `src/visualization/particles.py` | Puntos de neutrones en pantalla. Son dibujo, no el lote de `physics.py`. |

Al terminar un EXP, la ventana llama a dos funciones de `src/scripts/validate_experiments_report.py` solo para escribir el HTML de gráficas (`charts_from_live_results`, `write_charts_html`). El fichero queda en `logs/validacion/<sesión>/graficas_validacion.html`, con el mismo nombre de sesión que `logs/simulaciones/` y `logs/experimentos/`. El resto de ese archivo no forma parte del bucle de la ventana.

## 2. Solo tests y validación

No abren la ventana y no pasan por `EventEngine`, salvo el test que construye un motor a mano.

| Archivo | Función |
|---|---|
| `src/scripts/run_experiments.py` | Los 4 experimentos como bucles de números, sin cola y sin reloj. EXP2 mide 800 vuelos aparte, EXP3 inyecta 25000 neutrones y EXP4 usa los caudales 10000, 14000, 18000 y 22000. Escribe `logs/experimentos/pdf_runner_<fecha>/resultados_experimentos.json` y una copia en `logs/experimentos/resultados_experimentos.json`. Lo usa el CI y se puede lanzar a mano. No es el modelo de la ventana. |
| `src/scripts/validate_experiments_report.py` | `run_experiment` / `main` repiten el tour de `live_experiments.py` con un `for` y `session.tick`, sin encolar. `main` escribe `logs/validacion/<sesión>/report_experimentos.json` y el HTML de esa misma carpeta. La ventana solo reutiliza las funciones de gráficas y las guarda en la sesión de la interfaz. |
| `src/scripts/read_pdf_spec.py` | Lee el PDF de la especificación y saca texto. Comprobación del CI, no del simulador. |
| `tests/unit/` | Pruebas de una pieza: física, motor, logger, panel, dibujo. |
| `tests/integration/` | El runner de consola y un bucle de simulación sin jugar la ventana entera. |
| `tests/validation/` | SCRAM, Monte Carlo, informe live y alineación con la spec. |
| `tests/conftest.py` y `tests/*/conftest.py` | Utilidades de pytest. |
| `pytest.ini` | Cómo se lanzan los tests. |
| `.github/workflows/ci-physics.yml` | En GitHub: estilo, tests y los dos scripts de arriba. |

## 3. Ni la ventana ni los tests

Documentación, empaquetado y marcas de paquete. No deciden ningún suceso.

| Archivo | Función |
|---|---|
| `docs/mod_1_dms_1.pdf`, `mod_1_dms_2.pdf`, `mod_2_dms_3.pdf`, `mod_2_dms_4.pdf` | Temario de la asignatura. |
| `docs/Especificación Diseño de Modelos de Simulación.pdf` | Especificación inicial. El texto vigente, con las diferencias citadas, está en `docs/especificacion_actualizada.md`. |
| `docs/_mod_extract/*.txt` | Texto extraído de los PDF del temario, para buscar. |
| `docs/especificacion_actualizada.md` | Especificación del modelo que ejecuta la ventana. |
| `docs/spec_summary.md` | Resumen de esa especificación. |
| `docs/traceability.md` | Requisito → código → test. |
| `docs/teoria_modulos_vs_codigo.md` | Temario frente al código. |
| `docs/arquitectura_orientada_a_eventos.md` | Arquitectura de eventos. |
| `docs/guia_archivos.md` | Recorrido de ficheros y funciones. |
| `docs/classes_reference.md` | Referencia de clases. |
| `docs/como_corre_la_aplicacion.md` | Este mapa: ventana, tests y lo demás. |
| `docs/tres_modos.md` | Los dos modos de la ventana y en qué se cumple una simulación. |
| `docs/arreglo_reloj_exp1_exp2.md` | Nota del cambio de reloj y de las mediciones de EXP1 y EXP2. |
| `docs/diagrams/` | Diagramas de clases, secuencia y flujos. |
| `README.md` | Cómo instalar y lanzar. |
| `requirements.txt` | Dependencias (pygame, numpy, numba, pydantic, pytest). |
| `assets/reactorpwr.ico` | Icono del `.exe` de Windows. |
| `src/__init__.py` | Marca el paquete `src`. Vacío de lógica. |
| `src/core/__init__.py` | Reexporta tres funciones de física. La ventana no entra por aquí; importa `physics.py` directo. |
| `.vscode/settings.json` | Intérprete de Python y visor PDF del editor. |
| `.github/pull_request_template.md` | Plantilla de pull request. |

## Cómo se encadenan LIVE y EXP en la ventana

```text
ReactorPWR.sh / .bat
        │
        ▼
run_reactor.py
        │
        ▼
run_gui.py  (pide el siguiente suceso; el dt lo citó el suceso anterior)
        │
        ├── LIVE automático ── CicloTermicoNeutronico ── control_loop.py
        ├── LIVE manual ────── PasoManual ────────────── run_gui.py
        └── EXP1–4 ─────────── TickExperimento ───────── experiment_panel.py
                                                          live_experiments.py
        │
        ▼
event_engine.py  (reloj + lista)  →  physics.py + CoreState
        │
        ▼
dashboard.py + core_views.py + particles.py   (solo dibujan)
```

El script de consola no está en esa cadena:

```text
python src/scripts/run_experiments.py
        │
        ▼
bucles en run_experiments.py  →  physics.py  →  JSON
(sin EventEngine, sin ventana)
```
