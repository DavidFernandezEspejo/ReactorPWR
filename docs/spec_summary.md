# Resumen de la especificación (ReactorPWR)

Fuente vigente: [`especificacion_actualizada.md`](especificacion_actualizada.md).

El PDF [`Especificación Diseño de Modelos de Simulación.pdf`](Especificación%20Diseño%20de%20Modelos%20de%20Simulación.pdf) es el documento de partida. Donde el modelo se aparta de ese PDF, la especificación vigente cita el párrafo anterior y el motivo.

## Objetivo

Modelo académico del núcleo PWR y del circuito primario: neutrones estocásticos, barras de control, `keff` y balance térmico y eléctrico. Las escalas están elegidas para que el fenómeno se vea en la ventana.

## Cuestiones

1. Inserción, entre 0 %, 25 %, 50 %, 75 % y 100 %, cuyo `keff` queda más cerca de 1.
2. Vida media de los neutrones simulados en cada régimen de moderación.
3. Recorrido de `keff`, temperatura y potencia con las barras fijas, en tres regímenes de moderación.
4. Extracción de barras, inyección de neutrones, SCRAM por temperatura y retorno a la inserción nominal.
5. Temperatura del primario y potencia eléctrica al cambiar el caudal, con las barras quietas.

## Ciclo

Un ciclo sortea, para cada neutrón del lote, un tiempo de vuelo exponencial y una interacción (fisión, captura o fuga). La fisión cuenta tres neutrones nuevos. La media de los vuelos es el salto de reloj hasta el ciclo siguiente. Después se actualizan población, temperatura y potencia. En modo automático el ciclo termina con el ajuste de barras o con el SCRAM.

La población visible tiene suelo (12 en operación, 4 con SCRAM), techo (40) y un cambio máximo de 2 neutrones por ciclo. El `keff` no sufre ese recorte.

## Variables

Tiempo de simulación, neutrones activos, barras, probabilidades de interacción, temperatura del primario, caudal, `keff`, vida media, potencia eléctrica, tiempo de vuelo y SCRAM. El caudal es entrada del escenario. El lazo de barras no lo modifica.

## Experimentos de la ventana

1. Barras fijas en cinco niveles. El `keff` de la fase es el cociente acumulado de ese lote.
2. Barras al 45 %. Tres regímenes de media de vuelo, sesgo de inserción y escala de calor y de potencia. La vida media es la de los vuelos del tramo.
3. Nominal, fallo con barras al 0 % e inyección, SCRAM por encima de 350 °C, retorno hacia el 45 %.
4. Caudales 9000, 14000, 18000 y 24000, barras al 45 %. La temperatura de equilibrio depende del caudal.

## Correspondencia con el código

| Especificación | Código |
|---|---|
| Estado | `src/models/entities.py` (`CoreState`) |
| Sorteo, vuelos, `keff`, calor | `src/core/physics.py` |
| Barras y SCRAM del ciclo automático | `src/core/control_loop.py` |
| Cola y reloj | `src/core/event_engine.py`, `src/events/base_event.py` |
| Ventana y cita del siguiente ciclo | `src/scripts/run_gui.py`, `src/visualization/` |
| Experimentos de la ventana | `src/visualization/live_experiments.py` |
| Runner de consola, sin cola de eventos | `src/scripts/run_experiments.py` |
