# Plan de mañana — iteración 2 (`develop2`)

Documento de trabajo local. **No requiere push** para usarlo en la defensa o en la siguiente sesión de código.

Base ya publicada (no repetir mañana):
- tag `checkpoint/demo-gui-estable` (`b82b42c`)
- `main` / `develop` / `release/0.1.0-demo` alineados
- rama de trabajo: **`develop2`**

**EXP3:** no tocar copy, banners ni panel visual. Se deja igual.

---

## Objetivo del día

Que la demo sea defendible en **salidas** (logs + gráficas) y en **arquitectura DES**, sin romper lo que ya “se ve bien” en la GUI.

---

## A. Suite de logs + gráficas (prioridad 1)

### Problema actual
La GUI solo rellena de forma fiable `logs/simulaciones/`.  
`logs/experimentos/` y las gráficas HTML **no** salen solos al pulsar EXP1–4.

### Qué hacer
1. Al terminar cada EXP (y al cerrar la sesión GUI): volcar resumen a  
   `logs/experimentos/<sesión>/`
2. Regenerar `logs/validacion/graficas_validacion.html` desde el JSON de `charts`  
   (script reutilizable; llamar desde validación y, si encaja, al cerrar el tour EXP)
3. Informe legible siempre regenerado (tablas + SVG), no un HTML manual viejo

### Archivos clave
- [`src/scripts/run_gui.py`](../src/scripts/run_gui.py)
- [`src/utils/logger.py`](../src/utils/logger.py)
- [`src/scripts/validate_experiments_report.py`](../src/scripts/validate_experiments_report.py)

### Hecho cuando
Tras una sesión GUI con EXP, existan carpeta de simulación + carpeta de experimentos + HTML de gráficas actualizado.

---

## B. Icono del ejecutable (prioridad 2)

### Problema actual
El `.ico` existe en `assets/`, pero en la práctica el icono del `.exe` no se ve bien / no aplica.

### Qué hacer
1. Rebuild con `--icon assets/reactorpwr.ico`
2. Verificar en el Explorador (a veces Windows cachea iconos viejos: reiniciar explorer o copiar el exe con otro nombre)

### Hecho cuando
`dist/ReactorPWR.exe` muestra el icono del reactor de forma reconocible.

---

## C. Adaptación asignatura: DES + VA (prioridad 3)

Después de A y B (o en paralelo solo si A ya va).

### Qué hacer
1. Encolar **EXP** y **manual** también vía `EventEngine.schedule_event` + `step`  
   (misma física; solo cambia el orquestado)
2. Helpers explícitos de VA en física:
   - U(0,1)
   - categórica fisión/captura/fuga
   - exponencial (vuelo / vida media)
3. Tests + CI verdes
4. **No** cambiar umbrales SCRAM ni `NEUTRONS_PER_FISSION = 3` en este pase

### Rama
Trabajar en `develop2` (o abrir `feature/des-academico` desde `develop2` si quieres PR limpia).

### Hecho cuando
LIVE + EXP + manual pasan por la cola de eventos; el relato oral de DES cuadra al 100 %; CI OK.

---

## D. Opcional (si sobra tiempo)

Documentar que el suelo `SOURCE_NEUTRONS_SCRAM` es **didáctico** (para seguir viendo partículas), no “congelación física” del núcleo.

---

## Orden recomendado mañana

```text
1) Logs + gráficas desde GUI
2) Icono exe
3) DES unificado + VA explícitas
4) (opc) nota suelo SCRAM
5) pytest / mirar Actions
```

---

## Criterio de cierre

| Criterio | OK si… |
|---|---|
| Salidas | Suite simulaciones + experimentos + gráficas tras usar la GUI |
| Icono | Exe con icono visible |
| Arquitectura | EXP/manual encolados en `EventEngine` |
| Demo visual | EXP3 se ve igual que hoy |
| Calidad | Tests locales (y CI) en verde |

---

## Documentos de apoyo (locales, defensa)

| Archivo | Para qué |
|---|---|
| [`guia_archivos.md`](guia_archivos.md) | “¿Qué hace este fichero?” |
| [`teoria_modulos_vs_codigo.md`](teoria_modulos_vs_codigo.md) | Temario `mod_*` ↔ código |
| [`arquitectura_orientada_a_eventos.md`](arquitectura_orientada_a_eventos.md) | Por qué es DES + hueco LIVE/EXP |

---

*Plan de iteración 2 — solo documentación de trabajo. No forma parte del entregable obligatorio hasta que se decida versionarlo.*
