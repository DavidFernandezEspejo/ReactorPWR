# Plan de empaquetado, CI y documentación

Hecho en la pasada de diciembre. El recordatorio queda como lista cerrada.

Punto de partida: commit `a861ae0` en `develop2`. La rama `release/develop2` y la etiqueta `checkpoint/develop2` apuntan a ese mismo commit. El CI de ese push falló en la fase 3 (run `46892826847`). Las fases 1 y 2 pasaron.

## 1. Arreglar el CI al empaquetar

La fase 3 (`integration-and-validation` en `.github/workflows/ci-physics.yml`) falla en el paso **Validación live EXP1-4**. Pytest de esa fase ya ha pasado.

El script guarda el informe aquí:

```text
logs/validacion/<sesión>/report_experimentos.json
```

El ejemplo del fallo fue `logs/validacion/validation_report_20261202_133535/report_experimentos.json`.

El workflow sigue buscando el fichero suelto:

- línea 128: `test -f logs/validacion/report_experimentos.json`
- líneas 130-137: el Python que lee esa misma ruta

Hay que apuntar esas dos comprobaciones a la carpeta de la sesión. El HTML de esa misma carpeta es `graficas_validacion.html`. Cada sesión conserva la suya. La ventana escribe en `logs/validacion/<sesión de la interfaz>/`.

## 2. Revisar los documentos

Pasar uno a uno los de `docs/` y el `README.md`. Cada uno tiene que describir el código que está en el repositorio, en el tono impersonal del README, y servirle a quien corrige sin haber visto las sesiones de trabajo.

- [x] `docs/especificacion_actualizada.md`: que cada diferencia citada siga coincidiendo con el PDF inicial y con la ventana.
- [x] `docs/spec_summary.md`, `docs/traceability.md`, `docs/tres_modos.md`, `docs/como_corre_la_aplicacion.md`, `docs/arquitectura_orientada_a_eventos.md`, `docs/teoria_modulos_vs_codigo.md`: una lectura seguida, tachando lo que hable de un `dt` fijo, de sucesos que la ventana ya no tiene o de un plan de trabajo ya cerrado.
- [x] `docs/guia_archivos.md`: es la guía larga. Comprobar que el bucle de `run_gui.py`, EXP1 y las rutas de logs coinciden con el código. Quitar restos de la versión anterior si aún describen un `dt` fijo o una muestra paralela de `keff`.
- [x] `docs/arreglo_reloj_exp1_exp2.md`: se queda como historial del cambio. La especificación vigente no lo sustituye.
- [x] `docs/classes_reference.md` y los diagramas de `docs/diagrams/`: comprobar que no describen un motor distinto del que ejecuta la ventana.
- [x] `README.md`: que el apartado de registros y el de documentación sigan coincidiendo con las carpetas reales tras el arreglo del CI.
- [x] No recuperar `docs/plan_manana_develop2.md` ni `docs/guia_migracion_cursor.md`.

## 3. Documentar lo que el paquete aún tiene en dos sitios

La especificación vigente es `docs/especificacion_actualizada.md`. Describe la ventana. El PDF de `docs/` es el documento de partida.

Dejar escrito, en el sitio que se entregue al profesor:

- [x] `src/scripts/run_experiments.py` no es el modelo de la ventana. EXP2 mide 800 vuelos aparte, EXP3 inyecta 25000 neutrones y EXP4 usa los caudales 10000, 14000, 18000 y 22000, con eficiencia fija 0,33. La ventana usa 9000, 14000, 18000 y 24000, y la vida media del lote simulado.
- [x] Qué comprueban los tests y qué no. El Monte Carlo del núcleo sí. EXP1 de la ventana comprueba la bajada de `keff` con las barras. EXP2 comprueba el régimen (sesgo y escalas), no que el tiempo de vuelo cambie la fisión. EXP4 de la ventana exige cuatro caudales y potencia positiva; no exige que la temperatura baje con el caudal. El test de consola de EXP4 exige eficiencia 0,33.
- [x] Límites ya escritos en la especificación y que conviene no perder en el resumen oral: población con suelo, techo 40 y paso ±2; calor de ventana 780 y potencia `producidos × 1,6`.

## 4. Documentar el código

El corrector abre `src/`. Cada módulo que entra en la entrega lleva, en el propio fichero, qué hace y qué no hace. Sin diario de cambios y sin segunda persona.

- [x] `src/core/physics.py`: el lote, los dos sorteos, los 3 neutrones por fisión y que el vuelo no entra en `p_fisión`.
- [x] `src/core/control_loop.py`: suelo, techo 40, paso ±2, SCRAM a 350 °C y liberación a 318 °C, y que el caudal no lo mueve este lazo.
- [x] `src/core/event_engine.py` y `src/scripts/run_gui.py`: el suceso cita el siguiente con la media de vuelo; `FRAME_GATE_S` es el ritmo de dibujo.
- [x] `src/visualization/live_experiments.py`: qué fija cada fase de EXP1–EXP4, incluido el sesgo y las escalas del experimento 2.
- [x] `src/scripts/run_experiments.py`: dejar claro en el módulo que es el runner de consola y que sus muestras y caudales no son los de la ventana.
- [x] `src/utils/logger.py` y `src/scripts/validate_experiments_report.py`: la carpeta `logs/validacion/<sesión>/` para el JSON y el HTML.
- [x] Repasar docstrings vacíos o que aún describan el reloj de 0,2 s, `KEFF_SAMPLE` o un suceso de nacimiento por neutrón.

## 5. Empaquetado

- [x] `ReactorPWR.sh` tiene sintaxis válida y el intérprete del repo importa el simulador. El binario de Windows no se ha generado en esta pasada.
- [x] `logs/simulaciones/`, `logs/experimentos/` y `logs/validacion/` siguen en `.gitignore`. Una sesión que coincide en el mismo segundo recibe sufijo.
- [x] El workflow de la fase 3 busca `logs/validacion/<sesión>/report_experimentos.json` y el HTML de esa carpeta.
