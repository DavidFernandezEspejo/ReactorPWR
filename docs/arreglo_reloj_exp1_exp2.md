# Reloj del suceso y mediciones de EXP1 y EXP2

Nota del fallo que tenía la ventana y del comportamiento que queda después. La especificación vigente, con el texto anterior citado, es [`especificacion_actualizada.md`](especificacion_actualizada.md).

El motor ya tenía cola y reloj (`EventEngine.step` salta al instante del suceso). El fallo era quién decidía ese instante, y de qué neutrones salían el `keff` del experimento 1 y la vida media del experimento 2.

---

## 1. El reloj lo movía la ventana

En simulación orientada a eventos el suceso, al ejecutarse, actualiza el estado y deja citado el siguiente. La rutina de tiempo solo toma el suceso más próximo y pone el reloj en su hora.

En la ventana ocurría lo contrario:

- LIVE encolaba `CicloTermicoNeutronico` con un `dt` fijo de 0,2 s y lo ejecutaba en el mismo frame.
- El modo manual sumaba esos 0,2 s al reloj a mano, fuera de la cola.
- Los experimentos escribían `sim_time = pasos × 0,15` al final del tick, también fuera del motor.

El 0,2 s era el ritmo de la pantalla. El suceso no calculaba cuándo volvía a ocurrir.

### Cómo queda

Cada ciclo se cita a sí mismo. Al terminar, mide el vuelo medio de los neutrones que acaba de simular y agenda el siguiente suceso a `reloj + ese vuelo`.

| Modo | Suceso | Quién lo vuelve a citar |
| --- | --- | --- |
| LIVE automático | `CicloTermicoNeutronico` | `arm_thermal_cycle` |
| Barras a mano | `PasoManual` | `arm_manual_cycle` |
| Experimentos | `TickExperimento` | `arm_experiment_cycle` |

El primer cita usa el vuelo esperado del escenario (`NOMINAL_MEAN_FLIGHT_S = 1e-4` s, y en EXP2 el de la fase: 2e-4, 1e-4 o 5e-5 s). A partir de ahí el salto es la media de los vuelos de ese lote.

La ventana sigue pintando como mucho un suceso por frame. `FRAME_GATE_S = 0,2` en `run_gui.py` es solo ese ritmo de dibujo, para que el slider no dispare la física. El número que sale en el panel (`t = … s`, seis decimales) es el reloj del motor.

Al cambiar de modo se vacía la cola (`EventEngine.clear`) y el modo nuevo cita su primer suceso. Si el experimento termina, el tick no deja otro suceso en la agenda y el reloj se queda quieto.

Código: `src/scripts/run_gui.py` (`arm_thermal_cycle`, `arm_manual_cycle`, `arm_experiment_cycle`) y `src/core/event_engine.py`.

---

## 2. EXP1 medía el keff de otros neutrones

El experimento 1 deja las barras fijas (0, 25, 50, 75 y 100 %) y pregunta qué inserción deja el núcleo cerca de crítico.

El tick sí lanzaba el lote pequeño del núcleo (como mucho 40 neutrones) y con eso movía población y temperatura. Después tiraba otro Monte Carlo de 2000 neutrones (`KEFF_SAMPLE`) y **escribía ese `keff` encima del estado**. El número del panel y el de la conclusión no eran el de la población que se estaba simulando.

### Cómo queda

Un solo lote hace las dos cosas. `simulate_neutron_generation` devuelve producidos, destruidos y la suma de vuelos de esos neutrones. El `keff` del paso es `producidos / destruidos` de ese lote.

Como 24–40 neutrones dan un `keff` ruidoso, la fase acumula las cuentas de todos sus pasos y el resultado (`keff_medio`) es el cociente de ese total. Sigue siendo la misma población: la que actualizó el núcleo durante la fase, no una muestra paralela.

En el panel se ven los dos: `keff del nucleo` (el paso) y `fase` (el acumulado). La conclusión usa el acumulado.

Código: `src/core/physics.py` (`simulate_neutron_generation`) y `src/visualization/live_experiments.py` (EXP1, contadores `_phase_prod` / `_phase_dest`).

---

## 3. EXP2 medía la vida media aparte

La pregunta del experimento 2 es el tiempo medio de vuelo de los neutrones, con las barras fijas al 45 % y tres moderaciones (vuelo alto, medio y bajo).

El tick simulaba el núcleo con un `mean_flight` de fase, y al cerrar la fase llamaba a `estimate_mean_neutron_lifetime(200, mean_flight)`. Esos 200 exponenciales no eran los neutrones del núcleo. La vida media que se guardaba en `vida_media_s` no salía de la simulación que se veía.

### Cómo queda

Cada neutrón del lote lleva un tiempo de vuelo exponencial con la media de la fase. La vida de la fase es la media de esos vuelos (`suma / n`), el mismo dato que usa el suceso para citar el siguiente instante. Por eso en EXP2 el reloj salta distinto en cada fase: el vuelo alto alarga el paso, el bajo lo acorta.

La lección visible no cambia: barras fijas al 45 %, la moderación desvía `keff` y temperatura, y en LIVE el lazo sí mueve las barras. El cartel del experimento 3, el SCRAM (disparo a 350 °C, rearme a 318 °C) y `NEUTRONS_PER_FISSION = 3` se dejan como estaban.

Los vuelos se sortean con el generador de NumPy, uno por neutrón del lote. La interacción (fisión, captura, fuga) sigue en el núcleo Numba, con su propio generador, para que la trayectoria del experimento 3 no se mueva al añadir los tiempos de vuelo.

Código: `simulate_neutron_generation` y, en EXP2, `_flight_sum` / `_flight_n` → `vida_media_s`.

---

## 4. Qué se puede comprobar

- Un paso de LIVE deja el reloj en el instante que el suceso había citado, en torno a 1e-4 s, y la cola contiene el siguiente ciclo.
- EXP1 recorre las cinco inserciones y su `keff_medio` es el cociente acumulado del lote del núcleo.
- EXP2 guarda tres vidas medias, una por fase, iguales a la media de los vuelos de sus neutrones.
- La validación pedagógica de EXP1–EXP4 sigue en verde: más barras, menos `keff`; con barras fijas, la moderación rica sube `keff` y potencia; el SCRAM del experimento 3 ocurre y luego hay decaimiento.

`estimate_mean_neutron_lifetime` sigue en `physics.py` porque el runner de consola `src/scripts/run_experiments.py` todavía mide EXP1 y EXP2 por su cuenta, con muestras grandes y sin `EventEngine`. La ventana y el informe live (`validate_experiments_report.py`) ya usan el lote del núcleo.
