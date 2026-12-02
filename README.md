# ReactorPWR

Simulador academico de reactor PWR orientado a la asignatura de Diseno de Modelos de Simulacion.

El proyecto implementa los bloques principales descritos en el PDF de especificacion:
- motor de eventos discretos para la evolucion temporal,
- modelo de estado validado con Pydantic,
- dinamica estocastica de neutrones (fision / captura / fuga),
- SCRAM acoplado a la reactividad efectiva,
- balance termico simplificado y potencia electrica,
- panel 2D de supervision con `pygame-ce`,
- runner de los 4 experimentos del PDF.

## Ejecutar

El mismo repo arranca en Fedora y en Windows. Cada sistema usa su propio `.venv` (no se comparte entre los dos).

Controles en la interfaz:
- **LIVE**: neutrones chocando en el nucleo + telemetria
- **E**: recorre los 4 experimentos del PDF en orden (objetivo, metodo y resultado)
- **N**: siguiente experimento
- **L**: volver a modo live
- **ESPACIO**: pausa
- **ESC**: salir

### Fedora

```bash
cd /home/david/Documentos/simulacion/reactorpwr
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
./ReactorPWR.sh
```

Si `pip` no encuentra rueda de `pygame-ce` y hay que compilarla, instala antes las librerias SDL:

```bash
sudo dnf install -y python3-devel gcc SDL2-devel SDL2_image-devel SDL2_mixer-devel SDL2_ttf-devel freetype-devel
```

Binario local (opcional, solo en esta maquina):

```bash
.venv/bin/pip install pyinstaller
.venv/bin/pyinstaller --noconfirm --clean --onefile --windowed --name ReactorPWR --icon assets/reactorpwr.ico --paths . --hidden-import=pygame --collect-binaries pygame run_reactor.py
./ReactorPWR.sh
```

`ReactorPWR.sh` usa `dist/ReactorPWR` si existe y, si no, `.venv/bin/python`.

### Windows

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
.\ReactorPWR.bat
```

Ejecutable `.exe` (opcional):

```powershell
pip install pyinstaller
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean --onefile --windowed --name ReactorPWR --icon assets/reactorpwr.ico --paths . --hidden-import=pygame --collect-binaries pygame run_reactor.py
.\ReactorPWR.bat
```

`ReactorPWR.bat` usa `dist\ReactorPWR.exe` si existe y, si no, `.venv\Scripts\python.exe`.

En Cursor, el interprete de este workspace queda en `.venv/bin/python` (Fedora). En Windows selecciona `.venv\Scripts\python.exe`.

### Experimentos del PDF

```bash
PYTHONPATH=. .venv/bin/python src/scripts/run_experiments.py
```

```powershell
$env:PYTHONPATH = (Get-Location).Path
python src/scripts/run_experiments.py
```

Salida: `logs/experimentos/resultados_experimentos.json`

## Requisitos

- Python 3.12+ (probado con 3.13 en Windows y 3.14 en Fedora 43)
- Dependencias en `requirements.txt`

## Leer la especificacion PDF

- En Cursor: extension PDF Viewer + abrir `docs/Especificación Diseño de Modelos de Simulación.pdf`
- Resumen: `docs/spec_summary.md`
- Trazabilidad: `docs/traceability.md`

```bash
PYTHONPATH=. .venv/bin/python src/scripts/read_pdf_spec.py
```

## Validacion

Suite grande (~100 tests): unitarios + integracion + validacion Monte Carlo/SCRAM.

```bash
PYTHONPATH=. .venv/bin/python -m pytest -q --cov=src --cov-report=term-missing --cov-fail-under=70
```

Solo validacion pesada:

```bash
PYTHONPATH=. .venv/bin/python -m pytest tests/validation -v
```

CI (`.github/workflows/ci-physics.yml`) en cada `push` / `pull_request`:
1. Lint + mypy
2. Unit tests en Python 3.12 y 3.13
3. Integracion + validacion + cobertura >= 70% + experimentos PDF
4. Artefactos: `coverage.xml` y `logs/`

## Flujo Git

- `main`: estable
- `develop`: integracion
- `feature/<tema>`: trabajo puntual (ej. `feature/scram-feedback-fix`)
