# Especificación del modelo de simulación de un reactor PWR

Grado en Ingeniería Informática. Diseño de Modelos de Simulación, 2026-27.

Raúl López Martínez · David Fernández Espejo

Este texto describe el simulador que se ejecuta. Donde el contenido se aparta del PDF inicial (`docs/Especificación Diseño de Modelos de Simulación.pdf`), el apartado cita la redacción anterior y explica el cambio. El PDF inicial se conserva como documento de partida.

---

## 1. Análisis del sistema y del modelo

El modelo estudia el núcleo de un reactor de agua a presión y su acoplamiento con el circuito primario y la generación eléctrica. Las probabilidades, el tamaño de la población y las escalas de calor están elegidos para que el fenómeno se vea en una ventana. No reproduce una central.

En cada ciclo, los neutrones presentes sortean su destino: fisión, captura o fuga. La fisión cede calor al agua y cuenta tres neutrones nuevos. Las barras de control mueven probabilidad desde la fisión hacia la captura. El agua actúa como moderador —el tiempo de trayecto se sortea con una exponencial— y como refrigerante impulsado por las bombas. La turbina entrega la potencia eléctrica.

El estado de un instante comprende el tiempo de simulación, los neutrones activos, la inserción de barras, el caudal, la temperatura del primario, el `keff`, la potencia eléctrica y el indicador de SCRAM.

Las cinco cuestiones del apartado 2 se resuelven con un único ciclo. Dentro de ese ciclo están el sorteo, el vuelo, el `keff`, el calor, el movimiento de barras y, si la temperatura sale del margen, la parada de emergencia.

### Diferencia respecto al documento anterior

El apartado 1 del PDF inicial describe el mismo sistema físico: fisión, moderación, barras, caudal, generador de vapor y los cinco problemas de operación. Esa descripción se mantiene.

Lo que cambia es la frase final de aquel apartado, que exigía integrar «el seguimiento Monte Carlo de los neutrones, la dinámica del bucle de barras, el `keff` y el balance termodinámico» como procesos acoplados en paralelo. En el simulador ese acoplamiento ocurre dentro de un solo ciclo, en el orden del apartado 3. No hay un proceso de barras corriendo a la vez que otro proceso de neutrones con su propio reloj.

## 2. Cuestiones que el modelo resuelve

1. **Posición de equilibrio crítico.** Inserción, entre 0 %, 25 %, 50 %, 75 % y 100 %, cuyo `keff` queda más cerca de 1.
2. **Tiempo de vida media del neutrón.** Media de los tiempos de vuelo de los neutrones simulados en cada régimen de moderación.
3. **Evolución térmica y eléctrica con la moderación.** Con las barras fijas, recorrido de `keff`, temperatura y potencia en tres regímenes: moderación pobre, nominal y fuerte.
4. **Respuesta ante un transitorio.** Extracción total de barras, inyección de neutrones, disparo del SCRAM por temperatura y retorno a la inserción nominal.
5. **Respuesta al caudal.** Con las barras quietas, variación de la temperatura del primario y de la potencia eléctrica al cambiar el flujo de la bomba.

### Diferencia respecto al documento anterior

Las cuestiones 1 y 2 conservan el enunciado del PDF:

> «Posición de equilibrio crítico: determinar el porcentaje de inserción de las barras necesario para mantener la población neutrónica estable.»
>
> «Tiempo de vida media del neutrón: calcular el tiempo promedio desde la emisión hasta su desaparición por captura, fuga o absorción.»

La cuestión 1 se concreta en los cinco niveles que ya pedía el experimento del apartado 6 de aquel PDF. El indicador que se minimiza respecto de 1 es el `keff` del lote, no un recuento libre de población. El motivo está en el apartado 3: la población visible tiene suelo, techo y un paso máximo, para que la vasija siga siendo legible.

La cuestión 3 del PDF decía:

> «Analizar la evolución de la potencia térmica y eléctrica ante variaciones en la velocidad y capacidad de moderación del agua.»

El objetivo se mantiene. El mecanismo queda escrito en el experimento 2: el régimen de moderación fija la media de vuelo y, además, un sesgo de inserción efectiva y una escala de calor y de potencia. El tiempo de vuelo por sí solo no cambia la probabilidad de fisión.

La cuestión 4 del PDF decía:

> «Evaluar cómo reaccionan el bucle de control y la parada de emergencia ante un pico repentino de reactividad por inyección de neutrones.»

El experimento 3 conserva la inyección y el SCRAM. Durante el fallo las barras se mantienen al 0 % hasta el disparo, de modo que se observa la parada y no la amortiguación del lazo automático. Ese lazo sí opera en LIVE, con el pseudocódigo del apartado 4.2.

La cuestión 5 del PDF decía:

> «Medir la eficiencia en la generación de megavatios eléctricos respecto al flujo de calor extraído del reactor.»

El caudal sigue entrando en la temperatura de equilibrio. La potencia eléctrica de la ventana es proporcional a los neutrones producidos. El factor 0,33 del balance de referencia es constante. Por eso la cuestión queda formulada como respuesta de temperatura y potencia al caudal, que es lo que el experimento 4 registra.

## 3. Estructura lógica del ciclo

Un ciclo es una generación de los neutrones presentes. La población visible no baja de 12 neutrones en operación normal ni de 4 durante el SCRAM, no sube de 40, y de un ciclo al siguiente cambia como mucho en 2 neutrones. El `keff` no sufre ese recorte. El recorte afecta a cuántos neutrones se dibujan y cuántos entran en el lote siguiente.

Por cada neutrón del lote se hacen dos sorteos en el mismo ciclo:

- un tiempo de vuelo exponencial de media `τ` (`1e-4` s en condiciones nominales; el experimento 2 cambia esa media);
- un uniforme en (0, 1) que clasifica fisión, captura o fuga.

La colisión se resuelve en ese ciclo. La media de los vuelos del lote es el salto de reloj hasta el ciclo siguiente. Esa media es la duración de trayecto que usa el modelo: alimenta el reloj y la vida media.

Si el uniforme cae en fisión, se suman 3 producidos y 1 destruido, y el calor de esa fisión pasa al agua. Captura y fuga solo suman un destruido.

```text
keff = producidos / destruidos
```

A continuación se actualiza la población y se calculan temperatura y potencia. En modo automático el ciclo termina con el control de barras o con el SCRAM.

El ciclo se cita a sí mismo. El primero queda a `1e-4` s. Cada siguiente queda a la media de vuelos recién medida. La ventana solicita como mucho un ciclo por frame. El intervalo de 0,2 s de la interfaz es el ritmo de dibujo. El reloj de simulación es la suma de las medias de vuelo.

### Diferencia respecto al documento anterior

El apartado 3 del PDF decía:

> «El ciclo simulado arranca con la emisión de un neutrón activo tras un evento de fisión. […] El neutrón entra en una fase de tiempo de vuelo y moderación. La duración de este trayecto hasta la colisión se calcula mediante una distribución de probabilidad. Al llegar la colisión, se procesa el evento mediante un muestreo estocástico entre tres salidas. […] De forma paralela, un proceso de control periódico evalúa la población y la temperatura. […] Finalmente, el módulo térmico calcula la energía transferida.»

El muestreo entre fisión, captura y fuga se conserva, igual que los 3 neutrones por fisión de aquel párrafo (el listado en Python del apartado 8 sumaba 2; el modelo usa 3).

El cambio está en el orden. En el PDF el vuelo era una espera y la colisión llegaba después, en otro suceso, mientras el control corría en paralelo. En el simulador los dos sorteos ocurren en el mismo ciclo y la media de los vuelos solo decide cuándo vuelve a ejecutarse el ciclo. El control y el calor van al final de ese mismo ciclo, cuando el lote ya tiene `keff` y temperatura.

La población acotada no estaba en el PDF. Se introduce para que la demostración en pantalla no vacíe ni sature la vasija.

## 4. Sucesos y flujo de datos

El suceso planificado es el ciclo térmico-neutrónico. En modo manual el suceso se llama paso manual y aplica la misma física. Las barras, en ese modo, cambian solo por acción del operador. Durante un experimento el suceso es el tick del experimento: escribe antes las condiciones de la fase y después ejecuta el mismo ciclo.

El SCRAM y el retoque de barras no tienen hora propia. Se evalúan al final del ciclo.

### 4.1 Ciclo neutrónico

La población que entra es la que dejó el ciclo anterior, más el suelo académico si la población había quedado por debajo.

```text
n = población acotada entre el suelo y 40
producidos = 0
destruidos = 0
suma_vuelos = 0
para cada neutrón de 1 a n:
    suma_vuelos += Exponencial(media = τ)
    dado = Uniforme(0, 1)
    si dado < p_fisión:
        producidos += 3
        destruidos += 1
    si no, si dado < p_fisión + p_captura:
        destruidos += 1
    si no:
        destruidos += 1
keff = producidos / destruidos    si destruidos > 0; si no, 0
vida_del_ciclo = suma_vuelos / n
citar el siguiente ciclo en reloj + vida_del_ciclo
```

Con `r` la fracción de inserción (1 si hay SCRAM):

```text
p_fuga    = 0,15
p_fisión  = 0,45 * (1 - 0,90 * r)
p_captura = 0,35 + 0,15 * r + 0,45 * 0,90 * r
```

Las tres probabilidades se dividen por su suma.

#### Diferencia respecto al documento anterior

El suceso de nacimiento del PDF decía:

> «Inicializa la entidad neutrón en el núcleo con sus atributos de estado iniciales (instante de creación y tiempo de vuelo proyectado). Calcula la demora hasta la colisión mediante una distribución exponencial basada en la tasa de moderación del medio y programa el suceso de interacción correspondiente.»

Ese suceso individual no existe. No hay un instante de creación por neutrón ni una interacción citada a `t + vuelo` de ese neutrón. El vuelo exponencial sí se sortea, uno por neutrón del lote, y su media cita el ciclo siguiente.

El suceso de interacción del PDF decía:

> «Evalúa mediante un muestreo estocástico si se produce fisión, captura o fuga según las probabilidades vigentes (ajustadas por las barras de control). En caso de fisión, transfiere energía al circuito térmico y genera nuevos neutrones (3 por evento).»

Ese muestreo es el `dado` del pseudocódigo. La transferencia de energía no ocurre dentro del `si` de la fisión como suceso distinto: los producidos entran luego en el balance del apartado 4.4.

El listado de ejemplo del apartado 8 era:

```text
p_fision = 0,45
p_fuga = 0,15
p_captura = 0,35 + (barras_insercion * 0,15)
t_vuelo = random.expovariate(1 / 1e-4)
si dado < p_fision: producidos += 2
```

Las probabilidades de partida coinciden (0,45, 0,15 y 0,35). El simulador, además, pasa a captura la parte de fisión que las barras suprimen (factor 0,90) y normaliza, porque si no las tres probabilidades no suman 1. Los neutrones por fisión son 3, como el apartado 3 del PDF, y no 2, como el ejemplo.

### 4.2 Ajuste de control

Se ejecuta en modo automático, después del sorteo y del balance. Lee `keff` y temperatura. Mueve las barras. El caudal no entra en este ajuste: vale 18000 en LIVE y en los experimentos 1 a 3, y es la variable del experimento 4.

```text
si temperatura > 350 °C:
    SCRAM = activo
    barras = 100 %
si no, si SCRAM está activo:
    barras = 100 %
    si temperatura < 318 °C:
        SCRAM = inactivo
        barras = 55 %
si no:
    si keff > 1,03:
        barras = min(100, barras + 0,6)
    si keff < 0,97:
        barras = max(0, barras - 0,6)
```

El paso manual aplica el mismo umbral de SCRAM y omite el retoque por `keff`.

#### Diferencia respecto al documento anterior

El PDF describía el ajuste así:

> «Suceso periódico que actúa como el bucle de control automático del reactor. Lee los contadores del sistema, calcula el valor instantáneo de `keff`, ajusta la posición mecánica de las barras de control para actualizar la probabilidad de captura y regula el caudal de agua.»

Se conservan la lectura del `keff` y el movimiento de barras, que actualiza las probabilidades del ciclo siguiente. El caudal deja de ser una salida de este suceso. Regular la bomba a la vez que las barras mezclaba la cuestión 5 con el control de criticidad. El caudal queda como entrada del escenario.

Los umbrales 1,03 y 0,97, el paso de 0,6 puntos y las temperaturas 350 °C y 318 °C no estaban numerados en el PDF. Son los valores con los que opera el simulador.

### 4.3 Parada de emergencia

Se activa dentro del ciclo cuando la temperatura del primario supera 350 °C. Las barras pasan al 100 % y la fracción de inserción del sorteo pasa a 1. El calor y la potencia de ese ciclo se multiplican por 0,12. Por debajo de 318 °C el SCRAM se libera y las barras vuelven al 55 %.

Si la temperatura asignada al estado supera 350 °C, el estado fuerza por sí mismo barras al 100 % y SCRAM activo.

#### Diferencia respecto al documento anterior

El PDF decía:

> «Protocolo de seguridad crítica activado cuando los parámetros superan las ventanas de tolerancia operativa. Fuerza la caída total inmediata de las barras de control al 100 %, elevando la probabilidad de captura al máximo para sofocar la reacción en cadena.»

La caída al 100 % y el máximo de absorción se mantienen. El cambio es de encaje: no es un suceso con hora propia en la cola, sino la rama de temperatura del apartado 4.2. La ventana de tolerancia queda fijada en 350 °C para disparar y 318 °C para liberar.

### 4.4 Transferencia energética

```text
calor = producidos * calor_por_fisión
T_equilibrio = 290 + calor / (caudal * 0,01)
T = T + α * (T_equilibrio - T)
T acotada a [20, 600] °C
```

`α` vale 0,35 en operación y 0,55 con SCRAM. En la ventana, `calor_por_fisión` vale 780 en operación y 780 × 0,12 con SCRAM. La potencia de la ventana es `producidos × 1,6` en operación y ese producto por 0,12 con SCRAM.

El balance de referencia, usado por el ejemplo original y por la eficiencia archivada del experimento 4, usa `calor_por_fisión = 0,05` y potencia = calor × 0,33.

#### Diferencia respecto al documento anterior

El PDF decía:

> «Convierte la energía generada por las fisiones en un incremento de temperatura del fluido según el flujo másico y calcula la potencia eléctrica en MWe entregada por la turbina.»

Esa relación se conserva: la temperatura de equilibrio depende del caudal. El ejemplo en Python la escribía de un golpe:

```text
calor = producidos * 0,05
temp = 290 + calor / (flujo * 0,01)
potencia = calor * 0,33
```

El simulador de ventana no sustituye la temperatura por el equilibrio en un solo paso. Se acerca a ese equilibrio con el factor `α`, para que el enfriamiento después del SCRAM se vea a lo largo de varios ciclos. Las escalas 780 y 1,6 existen porque la población en pantalla es de unas decenas de neutrones. Con 0,05 el termómetro no se movería. El 0,33 permanece en el balance de referencia.

### 4.5 Flujo de datos de un ciclo

```text
población y barras del ciclo anterior
        │
        ▼
sorteo de vuelo y de interacción de cada neutrón
        │
        ├── keff = producidos / destruidos
        ├── población nueva (suelo, techo, ±2)
        └── media de vuelos → hora del ciclo siguiente
        │
        ▼
calor, temperatura (depende del caudal) y potencia eléctrica
        │
        ▼
si el modo es automático: barras o SCRAM, según el apartado 4.2
        │
        ▼
estado listo para el ciclo siguiente
```

En un experimento, antes de ese esquema la fase escribe barras, caudal, `τ`, sesgo de moderación y permiso de SCRAM.

#### Diferencia respecto al documento anterior

El flujo del PDF encadenaba cinco cajas: nacimiento, retardo de vuelo, interacción, control periódico y transferencia al secundario, cada una alimentando a la siguiente como proceso distinto. El flujo actual es el de un ciclo. La media de vuelos no retrasa la interacción de esos neutrones. Retrasa el ciclo siguiente.

## 5. Variables

| Variable | Papel | Cómo se obtiene |
|---|---|---|
| Tiempo de simulación | Reloj | Suma de las medias de vuelo de cada ciclo |
| Neutrones activos | Estado | Lote anterior, suelo 12 (4 con SCRAM), techo 40, cambio máximo ±2 |
| Barras (%) | Estado | 0 a 100. En LIVE las mueve el apartado 4.2. En un experimento las fija la fase |
| `p_fisión`, `p_captura`, `p_fuga` | Derivadas | Fórmulas del apartado 4.1, normalizadas a 1 |
| Temperatura del primario (°C) | Estado térmico | Balance del apartado 4.4. Depende del caudal |
| Caudal | Entrada | 18000 por defecto. El experimento 4 usa 9000, 14000, 18000 y 24000 |
| `keff` | Salida | Producidos / destruidos del lote. En el experimento 1, cociente acumulado de la fase |
| Vida media (s) | Salida | Media de los exponenciales de vuelo de los neutrones del tramo |
| Potencia eléctrica (MWe) | Salida | Ventana: producidos × 1,6 (× 0,12 con SCRAM). Referencia: calor × 0,33 |
| Tiempo de vuelo (s) | Sorteo | Exponencial de media `τ`. Nominal `1e-4`. Experimento 2: `2e-4`, `1e-4`, `5e-5` |
| SCRAM | Estado | Activo por encima de 350 °C. Se libera por debajo de 318 °C |

### Diferencia respecto al documento anterior

La tabla del PDF clasificaba cada magnitud como entrada, estado o salida y le asignaba una ley: el vuelo como exponencial de media `τ`, el `keff` como producidos partido por absorbidos más fugados, la vida media como promedio muestral de exponenciales, el caudal como parámetro determinista y la potencia como determinista. Esas clasificaciones se mantienen.

Cambian tres celdas:

- El tiempo de simulación del PDF no fijaba la ley del reloj. Ahora es la suma de las medias de vuelo.
- Los neutrones activos del PDF no tenían suelo, techo ni paso máximo.
- El caudal del PDF podía entenderse como algo que el control regula. Ahora es entrada del escenario.

La vida media sigue siendo «promedio muestral de distribuciones exponenciales», como decía la tabla. La muestra es la de los neutrones del tramo, no una muestra aparte.

## 6. Experimentos

Los cuatro corren en la ventana sobre el ciclo del apartado 3. Al cerrar cada uno, el resultado se escribe en `logs/experimentos/<sesión>/expN.json`. Las gráficas de esa sesión se escriben en `logs/validacion/<sesión>/graficas_validacion.html`. Cada sesión tiene su carpeta. Una sesión nueva no pisa el HTML de la anterior.

### Experimento 1. Punto de equilibrio (cuestión 1)

Barras fijas, por tramos, en 0 %, 25 %, 50 %, 75 % y 100 %. El resto de entradas no cambia. El SCRAM no puede dispararse. El `keff` del tramo es el de los neutrones que atravesaron el núcleo en ese tramo. Se elige la inserción más cercana a 1.

#### Diferencia respecto al documento anterior

El PDF decía:

> «Se fijan las barras de control en cinco niveles discretos de inserción: 0 %, 25 %, 50 %, 75 % y 100 %, manteniendo constantes los demás parámetros. Objetivo: identificar el grado de inserción que produce un `keff` = 1,0.»

El diseño del experimento no cambia. El `keff` que se archiva es el cociente acumulado de ese tramo.

### Experimento 2. Moderación y vida media (cuestiones 2 y 3)

Barras fijas al 45 %. Tres regímenes:

| Régimen | `τ` | Inserción efectiva | Escala de calor y de potencia |
|---|---|---|---|
| Pobre | `2e-4` s | 22 puntos más de barra | 0,75 |
| Nominal | `1e-4` s | sin sesgo | 1 |
| Fuerte | `5e-5` s | 22 puntos menos de barra | 1,40 |

La vida media archivada es la media de los vuelos sorteados en el tramo. Temperatura y potencia son las del ciclo bajo ese régimen. La temperatura puede subir hasta 348 °C y el SCRAM permanece apagado. En LIVE, el apartado 4.2 sí mueve las barras.

#### Diferencia respecto al documento anterior

El PDF decía:

> «Se ajustan los parámetros del tiempo de vuelo medio entre colisiones del neutrón en el moderador. Objetivo: medir la duración media del ciclo de vida del neutrón y analizar cómo impacta la tasa de moderación en la acumulación de calor y en la curva de potencia.»

La medición de la vida media se conserva y es la media de los vuelos del tramo. El impacto sobre calor y potencia no sale de cambiar solo `τ`, porque `τ` no entra en `p_fisión`. Sale del régimen completo de la tabla: sesgo de inserción y escalas. Por eso el experimento deja las barras reales al 45 % y aplica el sesgo solo al sorteo.

### Experimento 3. Transitorio y SCRAM (cuestión 4)

1. Nominal, barras al 45 %, sin SCRAM.
2. Fallo: barras al 0 % e inyección de neutrones sobre la población presente. El SCRAM queda permitido.
3. Por encima de 350 °C, barras al 100 % hasta bajar de 318 °C.
4. Retorno hacia el 45 %.

Se anotan el ciclo del disparo, si la población final no supera la del disparo, el `keff` final y los neutrones finales.

#### Diferencia respecto al documento anterior

El PDF decía:

> «Se introduce una inyección instantánea de neutrones adicionales en un instante t. Objetivo: observar la capacidad del bucle de control automático para amortiguar el desvío y comprobar si el pico alcanza el umbral del SCRAM.»

La inyección y el umbral de SCRAM se conservan. Durante el fallo las barras no quedan libres para que el lazo las vaya insertando: se mantienen al 0 % hasta la parada. Así el experimento separa el fallo de la recuperación. El lazo automático es el de LIVE, no el de esta fase.

### Experimento 4. Caudal (cuestión 5)

Barras fijas al 45 %. Caudales 9000, 14000, 18000 y 24000. De cada tramo se guardan la temperatura del primario, la potencia eléctrica media y el calor del balance de referencia. A más caudal, la temperatura de equilibrio se acerca a 290 °C. La potencia de la ventana sigue a los neutrones producidos.

#### Diferencia respecto al documento anterior

El PDF decía:

> «Se altera el flujo másico del refrigerante durante la simulación. Objetivo: cuantificar las variaciones en la transferencia de calor y determinar la relación de eficiencia entre el calor extraído y los megavatios de la turbina.»

El barrido de caudal y el efecto sobre la temperatura se conservan, por la fórmula `290 + calor / (caudal × 0,01)`. La eficiencia calor × 0,33 del balance de referencia no cambia con el caudal: el 0,33 es fijo. Lo que el experimento muestra al variar la bomba es la temperatura y la potencia del lote, con las barras quietas.

## 7. Aclaraciones

### keff

```text
keff = neutrones producidos / neutrones destruidos
```

El neutrón que colisiona se cuenta como destruido en la fisión, en la captura y en la fuga. La fisión añade tres producidos.

- `keff > 1`: el lote produce más de lo que pierde. El control automático inserta barra.
- `keff < 1`: el lote pierde neutrones. El control retira barra.
- Entre 0,97 y 1,03 las barras automáticas no se mueven.

La población dibujada no sigue ese cociente sin límite. El apartado 3 fija suelo, techo y paso de ±2. La cuestión 1 se responde con el `keff`.

#### Diferencia respecto al documento anterior

El PDF definía:

> `keff = neutrones producidos / (absorbidos + fugados)`
>
> `keff > 1`: la reacción se acelera y la potencia crece de forma exponencial.
>
> `keff < 1`: la reacción se apaga.
>
> `keff = 1`: la población se mantiene constante.

La fórmula coincide con producidos / destruidos, porque toda colisión destruye al neutrón incidente. Lo que no se mantiene es el crecimiento libre de la población. Ese crecimiento está limitado a propósito, como queda escrito en el apartado 3. La clasificación supercrítico / subcrítico / crítico sigue siendo la del `keff` del lote, y es la que usa el control.

### Caudal

Masa de agua por unidad de tiempo que las bombas circulan por el primario. Entra en la temperatura de equilibrio. No lo modifica el lazo de barras. Lo fija el escenario, y el experimento 4 lo recorre.

#### Diferencia respecto al documento anterior

El PDF presentaba el caudal con dos efectos: extracción de calor en el primario y eficiencia de conversión en el secundario. El primero se mantiene. El segundo, en el balance de referencia, es el factor fijo 0,33. La aclaración anterior podía leerse como si el lazo de control regulara la bomba. El apartado 4.2 deja el caudal fuera de ese lazo.

### Potencia eléctrica

En la ventana es proporcional a los neutrones producidos, con la escala del apartado 4.4. El factor 0,33 es la conversión del balance de referencia y es el que se archiva cuando el experimento 4 calcula la eficiencia sobre el calor de referencia.

### Sobre la redacción

El PDF inicial ordenó sucesos, tabla de variables y experimentos con ayuda de un modelo de lenguaje, a partir del análisis y de un primer paso en Python incluido en aquel apartado 8. Esta versión fija el texto contra el ciclo que ejecuta la ventana, y deja citado el párrafo anterior en cada punto en el que la redacción cambia.
