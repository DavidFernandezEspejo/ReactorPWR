# ReactorPWR

Simulador académico de un reactor de agua a presión (PWR), desarrollado para la asignatura Diseño de Modelos de Simulación.

La especificación que describe el modelo ejecutado por la ventana es [`docs/especificacion_actualizada.md`](docs/especificacion_actualizada.md). El PDF [`docs/Especificación Diseño de Modelos de Simulación.pdf`](docs/Especificación%20Diseño%20de%20Modelos%20de%20Simulación.pdf) es el documento de partida. Cada apartado en el que el modelo se aparta de ese PDF cita el texto anterior y el motivo.

El simulador incluye:

- un motor de eventos discretos cuyo reloj avanza con la media de vuelo de los neutrones del ciclo;
- el estado del núcleo validado con Pydantic;
- la dinámica estocástica de fisión, captura y fuga;
- el lazo de barras y el SCRAM acoplados a la temperatura;
- un balance térmico simplificado y la potencia eléctrica;
- un panel de supervisión en 2D con `pygame-ce`;
- los cuatro experimentos de la especificación, en la ventana y en un runner de consola.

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

Este runner no usa la cola de eventos. Sirve para el informe numérico y para la integración continua.

```bash
PYTHONPATH=. .venv/bin/python src/scripts/run_experiments.py
```

```powershell
$env:PYTHONPATH = (Get-Location).Path
python src/scripts/run_experiments.py
```

Salida de esa corrida: `logs/experimentos/pdf_runner_<fecha>/resultados_experimentos.json`. También deja una copia en `logs/experimentos/resultados_experimentos.json`. Esos caudales y esa vida media no son los de la ventana. La diferencia está en `docs/traceability.md`.

## Registros de una sesión

Cada arranque de la ventana crea una carpeta con el nombre de la sesión:

- `logs/simulaciones/<sesión>/`: traza, informe y telemetría
- `logs/experimentos/<sesión>/expN.json`: resultado al cerrar cada experimento
- `logs/validacion/<sesión>/`: `graficas_validacion.html` de la ventana, o `report_experimentos.json` y el HTML cuando el informe lo lanza el script de validación

Una sesión nueva no sustituye los ficheros de otra. El contenido de `logs/` no se versiona.

## Requisitos

- Python 3.12 o superior (probado con 3.13 en Windows y 3.14 en Fedora 43)
- Dependencias en `requirements.txt`

## Documentación

- Especificación vigente: `docs/especificacion_actualizada.md`
- Especificación inicial: `docs/Especificación Diseño de Modelos de Simulación.pdf`
- Resumen: `docs/spec_summary.md`
- Trazabilidad requisito–código: `docs/traceability.md`
- Mapa de ejecución: `docs/como_corre_la_aplicacion.md`
- Los dos modos y qué es una simulación aquí: `docs/tres_modos.md`
- Reloj y mediciones de EXP1 y EXP2: `docs/arreglo_reloj_exp1_exp2.md`
- Arquitectura de eventos: `docs/arquitectura_orientada_a_eventos.md`
- Temario y código: `docs/teoria_modulos_vs_codigo.md`
- Ficheros y funciones: `docs/guia_archivos.md`
- Clases: `docs/classes_reference.md`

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

## Flujo Git

- `main`: línea estable
- `develop` y `develop2`: integración
- `feature/<tema>`: trabajo puntual
- `release/<nombre>`: instantánea publicada de una línea de integración
