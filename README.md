# ReactorPWR

Simulador académico de un reactor de agua a presión (PWR), para la asignatura Diseño de Modelos de Simulación.

La especificación del modelo que ejecuta la ventana es [`docs/especificacion_actualizada.md`](docs/especificacion_actualizada.md). El PDF [`docs/Especificación Diseño de Modelos de Simulación.pdf`](docs/Especificación%20Diseño%20de%20Modelos%20de%20Simulación.pdf) es el documento de partida. Donde el modelo se aparta de ese PDF, la especificación cita el texto anterior y el motivo.

El simulador incluye:

- un motor de eventos discretos cuyo reloj avanza con la media de vuelo de los neutrones del ciclo;
- el estado del núcleo validado con Pydantic;
- la dinámica estocástica de fisión, captura y fuga;
- el lazo de barras y el SCRAM acoplados a la temperatura;
- un balance térmico simplificado y la potencia eléctrica;
- un panel de supervisión en 2D con `pygame-ce`;
- los cuatro experimentos de la especificación, en la ventana y en un runner de consola.

Los diagramas de clases, de secuencia y de los flujos están en `docs/diagrams/`.

## Los dos modos de la ventana

Los dos pasan por la misma cola de sucesos, el mismo estado y el mismo sorteo. En cada ciclo, cada neutrón del lote sortea un tiempo de vuelo exponencial y una interacción (fisión, captura o fuga). La fisión cuenta tres neutrones nuevos. La media de los vuelos es el salto de reloj hasta el ciclo siguiente. Los 0,2 s de la interfaz son el ritmo de dibujo.

La población visible tiene suelo (12 en operación, 4 con SCRAM), techo de 40 y un cambio máximo de 2 neutrones por ciclo. El `keff` es el cociente del lote y no sufre ese recorte.

**LIVE.** Al abrir, el ciclo automático cita el siguiente paso con la media de vuelo. Por encima de 350 °C las barras pasan al 100 %. Por debajo de 318 °C el SCRAM se libera. Fuera del intervalo 0,97–1,03 las barras se mueven 0,6 puntos. El caudal no lo toca este lazo. Con `+` y `−` el paso es manual: la misma física y el mismo SCRAM, y las barras solo cambian por el operador. `A` devuelve el automático.

**Experimentos.** `E` empieza el primero. EXP1–4 o los botones saltan a uno. `N` pasa al siguiente. `L` vuelve a LIVE.

- EXP1. Barras fijas en 0, 25, 50, 75 y 100 %. El `keff` de la fase es el del lote simulado.
- EXP2. Barras al 45 %. Tres regímenes de media de vuelo, sesgo de inserción y escala de calor y de potencia. La vida media es la de los vuelos de ese tramo. El tiempo de vuelo no cambia la probabilidad de fisión.
- EXP3. Barras al 0 % e inyección, SCRAM por encima de 350 °C y retorno hacia el 45 %.
- EXP4. Caudales 9000, 14000, 18000 y 24000, barras al 45 %. La temperatura de equilibrio depende del caudal. La potencia de la ventana sigue a los neutrones producidos.

## Ejecutar

El mismo repositorio arranca en Fedora y en Windows. Cada sistema usa su propio entorno virtual.

Controles de la interfaz:

- **LIVE**: neutrones en el núcleo y telemetría del ciclo automático
- **E**: recorre los cuatro experimentos en orden
- **N**: siguiente experimento
- **L**: volver a modo live
- **A**: reactivar el control automático de barras
- **+** / **−**: paso manual de barras
- **ESPACIO**: pausa
- **ESC**: salir

### Fedora

Desde la raíz del repositorio clonado:

```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
./ReactorPWR.sh
```

Si `pip` no encuentra rueda de `pygame-ce` y hay que compilarla, las librerías SDL del sistema son:

```bash
sudo dnf install -y python3-devel gcc SDL2-devel SDL2_image-devel SDL2_mixer-devel SDL2_ttf-devel freetype-devel
```

Binario local opcional:

```bash
.venv/bin/pip install pyinstaller
.venv/bin/pyinstaller --noconfirm --clean --onefile --windowed --name ReactorPWR --paths . --hidden-import=pygame --collect-binaries pygame run_reactor.py
./ReactorPWR.sh
```

`ReactorPWR.sh` usa `dist/ReactorPWR` si existe y, si no, `.venv/bin/python`.

### Windows

Desde la raíz del repositorio clonado:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
.\ReactorPWR.bat
```

Ejecutable `.exe` opcional:

```powershell
pip install pyinstaller
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean --onefile --windowed --name ReactorPWR --paths . --hidden-import=pygame --collect-binaries pygame run_reactor.py
.\ReactorPWR.bat
```

`ReactorPWR.bat` usa `dist\ReactorPWR.exe` si existe y, si no, `.venv\Scripts\python.exe`.

El intérprete del entorno es `.venv/bin/python` en Fedora y `.venv\Scripts\python.exe` en Windows.

### Experimentos de consola

Este recorrido no usa la cola de sucesos y no es el modelo de la ventana. EXP2 mide 800 vuelos aparte, EXP3 inyecta 25000 neutrones y EXP4 usa los caudales 10000, 14000, 18000 y 22000, con eficiencia 0,33. Lo usa también la integración continua.

```bash
PYTHONPATH=. .venv/bin/python src/scripts/run_experiments.py
```

```powershell
$env:PYTHONPATH = (Get-Location).Path
python src/scripts/run_experiments.py
```

Salida de esa corrida: `logs/experimentos/pdf_runner_<fecha>/resultados_experimentos.json`. También deja una copia en `logs/experimentos/resultados_experimentos.json`.

## Registros de una sesión

Cada arranque de la ventana crea una carpeta con el nombre de la sesión:

- `logs/simulaciones/<sesión>/`: traza (`execution.log`), informe y `telemetry.json` (una fila por ciclo: tiempo, neutrones, barras, caudal, temperatura, `keff`, potencia y SCRAM) más `telemetry.csv`
- `logs/experimentos/<sesión>/expN.json`: resultado al cerrar cada experimento
- `logs/validacion/<sesión>/`: `graficas_validacion.html` de la ventana, o `report_experimentos.json` y el HTML cuando el informe lo lanza el script de validación

Una sesión nueva no sustituye los ficheros de otra. El contenido de `logs/` no se versiona.

## Requisitos

- Python 3.12 o superior (probado con 3.13 en Windows y 3.14 en Fedora 43)
- Dependencias en `requirements.txt`

## Documentación

- Especificación vigente: `docs/especificacion_actualizada.md`
- Especificación inicial: `docs/Especificación Diseño de Modelos de Simulación.pdf`
- Diagramas: `docs/diagrams/`

El texto del PDF inicial también se puede volcar por consola:

```bash
PYTHONPATH=. .venv/bin/python src/scripts/read_pdf_spec.py
```

## Validación

La suite cubre pruebas unitarias, de integración y de validación del modelo (Monte Carlo y SCRAM).

```bash
PYTHONPATH=. .venv/bin/python -m pytest -q --cov=src --cov-report=term-missing --cov-fail-under=70
```

Solo la validación:

```bash
PYTHONPATH=. .venv/bin/python -m pytest tests/validation -v
```

La integración continua (`.github/workflows/ci-physics.yml`), en cada `push` y `pull_request`:

1. estilo y comprobación de tipos
2. pruebas unitarias en Python 3.12 y 3.13
3. integración, validación, cobertura mínima del 70 % y experimentos de consola
4. artefactos `coverage.xml` y `logs/`

## Ramas

- `main`: versión que se entrega para corrección
- `develop2`: línea de desarrollo
