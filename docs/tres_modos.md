# Los dos modos de la ventana, y qué hace de esto una simulación

La aplicación que se abre con `ReactorPWR.sh` o `ReactorPWR.bat` tiene dos modos. Los dos pasan por la misma cola de sucesos, el mismo estado y la misma física. Lo que cambia es quién escribe las barras y el caudal antes del sorteo.

La especificación de ese modelo es `docs/especificacion_actualizada.md`. El PDF de `docs/` es el documento de partida. Donde el texto cambió, la especificación cita el párrafo anterior y el motivo.

Hay un tercer programa, `src/scripts/run_experiments.py`, que no es un modo de la ventana. Recorre los cuatro experimentos en bucles, sin cola y sin reloj, y la integración continua lo lanza aparte. Sus números no son los de la ventana. La diferencia está tabulada al final.

## Qué comparten los dos modos

El núcleo de un instante es `CoreState`: tiempo de simulación, neutrones activos, inserción de barras, caudal, temperatura del primario, `keff`, potencia eléctrica y SCRAM.

En cada ciclo, cada neutrón del lote hace dos sorteos. Un exponencial da su tiempo de vuelo. Un uniforme en (0, 1) lo clasifica en fisión, captura o fuga. La fisión cuenta tres neutrones nuevos y destruye el incidente. El `keff` es producidos partido por destruidos. Las barras bajan la probabilidad de fisión y suben la de captura. El tiempo de vuelo no entra en esas probabilidades.

La población que se dibuja no sigue ese cociente sin límite. Tiene suelo (12 en operación, 4 con SCRAM), techo de 40 y un cambio máximo de 2 neutrones por ciclo. El `keff` no sufre ese recorte.

La media de los vuelos del lote es el salto hasta el ciclo siguiente. La ventana pide como mucho un suceso por frame. Esos 0,2 s son el ritmo de dibujo. El reloj de simulación es la suma de las medias de vuelo.

Los puntos de la vasija son dibujo. Su posición no entra en el `keff`.

## Modo LIVE

Es lo que aparece al abrir la ventana.

Al abrir, el ciclo térmico-neutrónico queda citado a un vuelo nominal de 1e-4 s. Cuando se ejecuta, lee el estado del ciclo anterior, sortea el lote, actualiza temperatura y potencia, y cita el siguiente ciclo a la media de vuelos de ese lote. Al final aplica una sola decisión:

- si la temperatura pasa de 350 °C, entra el SCRAM y las barras van al 100 %;
- si el SCRAM ya estaba y la temperatura baja de 318 °C, se libera y las barras vuelven al 55 %;
- si no hay SCRAM y el `keff` pasa de 1,03, las barras se insertan 0,6 puntos; si baja de 0,97, se retiran 0,6 puntos.

El caudal no lo toca este lazo. Vale 18000 salvo que el escenario lo cambie.

Con `+` o `−` el automático se apaga. El suceso pasa a ser un paso manual: la misma física y el mismo SCRAM, y las barras solo cambian por el operador. `A` devuelve el ciclo automático. `R` reinicia. Espacio pausa. El slider cambia cada cuánto se pide el suceso ya citado. No cambia el salto del reloj.

Al cambiar de modo se vacía la cola y el modo nuevo cita su primer suceso.

## Modo experimentos

Se entra con `E`, con los botones o teclas EXP1–4, y con `N` se pasa al siguiente cuando el actual ha terminado. `L` vuelve a LIVE.

La cola deja el ciclo automático y cita un tick de experimento. El reloj es el mismo: el tick siguiente queda a la media de vuelo de ese paso. Antes del sorteo el guion escribe las condiciones de la fase. El lazo automático de LIVE no corre durante el experimento.

- EXP1. Barras fijas en 0 %, 25 %, 50 %, 75 % y 100 %. El SCRAM no puede dispararse. El `keff` de la fase es producidos/destruidos de los neutrones que atravesaron ese núcleo. Se elige la inserción más cercana a 1.
- EXP2. Barras reales al 45 %. Tres regímenes: media de vuelo 2e-4, 1e-4 y 5e-5 s; sesgo de inserción efectiva −22, 0 y +22 puntos; escalas de calor y de potencia 0,75, 1,00 y 1,40. La vida media es la de los vuelos de ese tramo. El desvío de `keff`, temperatura y potencia, con las barras reales quietas, sale del régimen completo. El tiempo de vuelo por sí solo no cambia la probabilidad de fisión. Por eso en LIVE el lazo sí mueve las barras.
- EXP3. Empieza al 45 %. Luego las barras quedan al 0 % y se añade una inyección. Por encima de 350 °C entra el SCRAM, hasta bajar de 318 °C, y se vuelve hacia el 45 %. Es el único experimento de la ventana que usa el SCRAM. El lazo libre de LIVE no es el que responde durante el fallo: las barras se mantienen al 0 % hasta la parada, para separar el fallo de la recuperación.
- EXP4. Barras al 45 %. Caudales 9000, 14000, 18000 y 24000. La temperatura de equilibrio es `290 + calor / (caudal × 0,01)`, así que a más caudal el primario se acerca a 290 °C. La potencia de la ventana sigue a los neutrones producidos. El factor 0,33 del balance de referencia no cambia con el caudal.

Cuando un experimento termina, la sesión guarda `logs/experimentos/<sesión>/expN.json` y escribe `logs/validacion/<sesión>/graficas_validacion.html`. Cada sesión tiene su carpeta.

## En qué se cumple lo que la asignatura llama simulación

Un estudio de simulación, en el temario, parte de un sistema al que no se puede experimentar encima, construye un modelo con variables de estado, lo hace avanzar en el tiempo y observa las salidas. ReactorPWR hace eso con un núcleo académico.

| Pieza de una simulación | Dónde está |
|---|---|
| Sistema y objetivo | Núcleo PWR y circuito primario, con las cinco cuestiones de la especificación vigente |
| Variables de estado | `CoreState`: tiempo, neutrones, barras, caudal, temperatura, `keff`, potencia, SCRAM |
| Reloj | `EventEngine.reloj_global_t`. Salta a la hora del suceso, que es la media de vuelo del lote |
| Lista de sucesos | Cola por tiempo. En cada momento hay un suceso: ciclo automático, paso manual o tick de experimento |
| Suceso que programa el siguiente | Al terminar, el mismo suceso se cita a `reloj + media de vuelo` |
| Entradas aleatorias | Uniforme para la interacción y exponencial para el vuelo. No hay serie de una central: las familias se eligen por el fenómeno |
| Condición inicial y de parada | LIVE arranca en 24 neutrones, 45 % y 290 °C. Un experimento termina cuando sus fases marcan `done` |
| Experimentación | Los cuatro guiones de arriba, sobre el mismo ciclo |
| Verificación | Pruebas de que el programa hace lo que dice: probabilidades que suman 1, orden de la cola, umbral de 350 °C |
| Validación frente al modelo conceptual | El Monte Carlo grande recupera `keff ≈ 3 × p_fisión`. El informe de la ventana exige la bajada de `keff` con las barras, el régimen de EXP2, el SCRAM de EXP3 y los cuatro caudales de EXP4 |
| Análisis de salidas | Traza, informe, telemetría y gráficas, una carpeta por sesión |

El SCRAM y el retoque de barras no tienen hora propia. Se evalúan al final del ciclo, que es el método de dos fases del tema 2: un suceso planificado y, dentro, las condiciones. El tema enseña también el de tres fases. Este modelo usa el de dos.

Lo que el modelo no hace, y la especificación vigente deja escrito: la población no crece ni se apaga libremente con el `keff`; el vuelo no cambia la probabilidad de fisión; el caudal no lo regula el lazo de barras; la potencia de la ventana es proporcional a los neutrones producidos, con escala 1,6 (y calor 780) para que el termómetro se mueva con unas decenas de neutrones.

## El runner de consola no es el segundo modo

`src/scripts/run_experiments.py` repite las cuatro preguntas sin `EventEngine`.

| | Ventana | Consola |
|---|---|---|
| Reloj | Media de vuelo del lote | Sin cola |
| EXP1 | Cociente acumulado del lote visible | 20 lotes de 5000 neutrones por inserción |
| EXP2 | Vuelos de ese lote, con sesgo y escalas | 800 exponenciales aparte. La potencia no depende de esa media |
| EXP3 | Inyección sobre la población visible, barras al 0 % hasta el SCRAM | Inyección de 25000 neutrones |
| EXP4 | Caudales 9000, 14000, 18000, 24000 | Caudales 10000, 14000, 18000, 22000. Eficiencia fija 0,33 |

La comprobación automática exige, en la ventana, que el `keff` baje al insertar barras, que el régimen rico de EXP2 quede por encima del pobre y que EXP3 dispare el SCRAM. En EXP4 exige los cuatro caudales y potencia positiva. No exige que la temperatura baje al subir el caudal, aunque la fórmula de equilibrio sí lo hace. En la consola, la prueba de EXP4 exige que la eficiencia sea exactamente 0,33: confirma que ese factor no cambia con la bomba.

El dibujo, el icono y los PDF del temario no deciden el siguiente suceso. El script que imprime la primera página del enunciado solo comprueba que el PDF se puede leer.
