# Los tres modos de ReactorPWR

Texto para ponerse al día. Describe qué hace el programa cuando está en LIVE, cuando corre un experimento en la ventana y cuando se lanza la validación por consola.

El modelo es académico. No es una central real. Los números (probabilidades, temperaturas, potencia) están elegidos para que en clase se vea el fenómeno, no para reproducir un PWR de verdad.

## Qué comparten los tres

El núcleo se resume en un estado: cuántos neutrones hay, a qué porcentaje están las barras, la temperatura del refrigerante, el `keff`, la potencia eléctrica, el caudal y si el SCRAM está activo.

En cada paso físico, cada neutrón de ese lote hace un sorteo. Se pide un número al azar entre 0 y 1. Según las barras de ese momento, el neutrón fisiona (y cuenta como tres neutrones nuevos), se captura o se fuga. El `keff` es neutrones producidos dividido entre neutrones destruidos. Más barras bajan la probabilidad de fisión y suben la de captura.

Ese sorteo no usa una semilla en la ventana. Cada tirada es el siguiente número del generador. Por eso dos pasadas no salen idénticas. La semilla solo se fija en la validación, para que la comprobación automática vea siempre la misma secuencia.

Los puntos que se mueven en la vasija son dibujo. Su posición no entra en el `keff`.

## LIVE

Es lo que aparece al abrir la ventana (`ReactorPWR.sh` o `ReactorPWR.bat`).

Cada 0,2 segundos de reloj de simulación la ventana encola un suceso y lo ejecuta. Si nadie ha tocado las barras, el suceso se llama ciclo térmico-neutrónico. Lee el estado que dejó el paso anterior, hace el sorteo de neutrones, actualiza temperatura y potencia, y al final aplica una sola decisión:

- si la temperatura pasa de 350 °C, entra el SCRAM y las barras van al 100 %;
- si el SCRAM ya estaba y la temperatura baja de 318 °C, se libera y las barras vuelven al 55 %;
- si no hay SCRAM y el `keff` se va por encima de 1,03, las barras se insertan un poco; si se va por debajo de 0,97, se retiran un poco.

El paso siguiente vuelve a leer esas barras, esa temperatura y ese SCRAM. Nadie elige un suceso distinto porque haya habido SCRAM: se encola otra vez el mismo ciclo, y el ciclo se encuentra el estado ya cambiado.

Si pulsas `+` o `−`, el automático se apaga. El suceso pasa a ser un paso manual: misma física y mismo SCRAM, pero las barras solo cambian cuando tú las mueves. La tecla `A` devuelve el ciclo automático. `R` reinicia. Espacio pausa.

## Experimentos en la ventana

Se entra con `E` (empieza el 1), con los botones o teclas EXP1–4, y con `N` se pasa al siguiente cuando el actual ha terminado. `L` vuelve a LIVE.

A partir de ese momento la ventana deja de encolar el ciclo automático y encola, cada 0,2 s, un tick de experimento. El reloj y la lista de sucesos son los mismos que en LIVE. Cambia la función: antes del sorteo el guion escribe las condiciones de esa prueba.

- EXP1. Barras fijas en 0 %, 25 %, 50 %, 75 % y 100 %, un tramo cada una. SCRAM apagado. Sirve para ver con qué inserción el `keff` se acerca a 1. Además del lote normal, mide el `keff` con un segundo sorteo de 2000 neutrones.
- EXP2. Barras clavadas al 45 %. Cambia el tiempo de vuelo del neutrón (moderación). El SCRAM no puede dispararse. Se ve que, sin mover barras, `keff`, temperatura y potencia se desvían. Por eso en LIVE las barras sí se adaptan.
- EXP3. Empieza estable al 45 %. Luego las barras bajan al 0 % y se deja que la temperatura dispare el SCRAM. Después se recupera hacia el 45 %. Es el único experimento de la ventana que usa el SCRAM de verdad.
- EXP4. Barras fijas al 45 %. Cambia el caudal de la bomba. Se mira cómo varía la potencia eléctrica.

Cuando un experimento termina, la sesión guarda su resultado en `logs/experimentos/` y regenera el HTML de gráficas en `logs/validacion/`.

## Validación

No es un tercer modo de la ventana. Es una comprobación que se lanza sola, en tu máquina con pytest o en GitHub al subir la rama. No hay vasija ni botones.

Hace dos recorridos distintos de los mismos cuatro experimentos:

1. Un script calcula los números del enunciado en bucles (barras, vida media, transitorio, caudal) y escribe un JSON. No usa la lista de sucesos ni el reloj.
2. Otro script repite el guion de la ventana (el mismo que EXP1–4) con un bucle y una semilla fija, y comprueba cosas que tienen que seguir siendo ciertas: los cuatro terminan, en EXP1 más barras dan menos `keff`, en EXP2 la moderación desvía potencia y temperatura, en EXP3 hay SCRAM. También escribe el informe y las gráficas.

Si alguien cambia la física y esas afirmaciones dejan de cumplirse, el test sale en rojo. La ventana, en cambio, no fija semilla: cada ejecución es otra muestra del mismo modelo.

## Qué no hay que contar como si fuera el simulador

El dibujo de los neutrones, el icono del ejecutable y los PDF del temario no deciden el siguiente suceso. El script que solo imprime la primera página del enunciado tampoco: sirve para comprobar que el PDF se puede leer.
