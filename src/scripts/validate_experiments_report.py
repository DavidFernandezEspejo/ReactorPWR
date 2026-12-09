"""Informe de los experimentos de la ventana, sin abrir la interfaz.

``main`` escribe ``logs/validacion/<sesion>/report_experimentos.json`` y
``graficas_validacion.html`` en esa misma carpeta. Una sesion nueva no
sustituye el informe de otra.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from src.models.entities import CoreState
from src.utils.logger import SimulationLogger
from src.visualization.live_experiments import LiveExperimentSession


def run_experiment(
    index: int,
    seed: int,
    logger: SimulationLogger | None = None,
) -> dict[str, Any]:
    """Ejecuta un experimento live completo y devuelve status/result/trace."""
    np.random.seed(seed)
    state = CoreState(
        active_neutrons=24,
        control_rods_pct=45.0,
        coolant_temp_celsius=295.0,
        scram_active=False,
    )
    session = LiveExperimentSession.create(index)
    session.start(state)
    if logger is not None:
        logger.log_phase(f"EXP{index}", f"inicio | seed={seed}")
    trace: list[dict] = []
    last_phase = -1
    for _ in range(5000):
        if session.status != "running":
            break
        if logger is not None and session.phase_i != last_phase:
            last_phase = session.phase_i
            logger.log_phase(
                f"EXP{index} fase {session.phase_i + 1}",
                session.banner or session.title,
            )
        session.tick(state)
        sample = {
            "step": session.total_steps,
            "phase": session.phase_i,
            "rods": state.control_rods_pct,
            "n": state.active_neutrons,
            "keff": state.keff,
            "temp": state.coolant_temp_celsius,
            "mwe": state.electric_power_mwe,
            "scram": state.scram_active,
        }
        trace.append(sample)
        if logger is not None:
            logger.log_state(
                {
                    "sim_time": state.sim_time,
                    "active_neutrons": state.active_neutrons,
                    "control_rods_pct": state.control_rods_pct,
                    "coolant_temp_celsius": state.coolant_temp_celsius,
                    "keff": state.keff,
                    "electric_power_mwe": state.electric_power_mwe,
                    "coolant_flow": state.coolant_flow,
                    "scram_active": state.scram_active,
                }
            )
    if logger is not None:
        logger.log_phase(
            f"EXP{index} fin",
            f"status={session.status} | result={str(session.result)[:160]}",
        )
        logger.export_telemetry()
    return {
        "index": index,
        "status": session.status,
        "result": session.result,
        "final": {
            "rods": state.control_rods_pct,
            "n": state.active_neutrons,
            "keff": state.keff,
            "temp": state.coolant_temp_celsius,
            "mwe": state.electric_power_mwe,
            "scram": state.scram_active,
        },
        "trace": trace,
    }


def build_charts(report: dict[str, Any]) -> dict[str, Any]:
    """Series de EXP1 a EXP4 a partir del informe ya corrido, para el HTML."""
    exp1 = report["experimentos"]["exp1"]["result"] or {}
    exp2 = report["experimentos"]["exp2"]["result"] or {}
    exp3 = report["experimentos"]["exp3"]
    exp4 = report["experimentos"]["exp4"]["result"] or {}
    return {
        "exp1_keff_vs_rods": [
            {"rods": r["control_rods_pct"], "keff": r["keff_medio"]}
            for r in exp1.get("resultados", [])
        ],
        "exp2_moderation": [
            {
                "flight_s": m["mean_flight_s"],
                "keff": m.get("keff_medio", 0),
                "mwe": m["mwe"],
                "temp": m.get("temp_final", 0),
            }
            for m in exp2.get("muestras", [])
        ],
        "exp3_trace_temp": [
            {
                "step": t["step"],
                "temp": t["temp"],
                "rods": t["rods"],
                "scram": t["scram"],
            }
            for t in exp3["trace"][:: max(1, len(exp3["trace"]) // 80)]
        ],
        "exp4_mwe_vs_flow": [
            {"flujo": r["flujo_masico"], "mwe": r["mwe"], "temp": r["temp"]}
            for r in exp4.get("resultados", [])
        ],
    }


def build_report(
    *,
    logger: SimulationLogger | None = None,
    seeds: tuple[tuple[int, int], ...] = ((1, 11), (2, 3), (3, 9), (4, 5)),
) -> dict[str, Any]:
    """Corre EXP1-4 live y construye el informe completo."""
    report: dict[str, Any] = {"experimentos": {}}
    for idx, seed in seeds:
        report["experimentos"][f"exp{idx}"] = run_experiment(idx, seed, logger)
    report["charts"] = build_charts(report)
    return report


def charts_from_live_results(results: dict[int, dict[str, Any]]) -> dict[str, Any]:
    """Series para el HTML a partir de los resultados que cierra la ventana."""
    exp1 = results.get(1) or {}
    exp2 = results.get(2) or {}
    exp3 = results.get(3) or {}
    exp4 = results.get(4) or {}
    exp3_rows: list[dict[str, Any]] = []
    if exp3:
        exp3_rows.append(
            {
                "scram_step": exp3.get("scram_activado_en_step"),
                "keff_final": exp3.get("keff_final"),
                "neutrones_final": exp3.get("neutrones_final"),
                "decay_post_scram": exp3.get("decay_post_scram"),
            }
        )
    return {
        "exp1_keff_vs_rods": [
            {"rods": row["control_rods_pct"], "keff": row["keff_medio"]}
            for row in exp1.get("resultados", [])
        ],
        "exp2_moderation": [
            {
                "flight_s": row["mean_flight_s"],
                "keff": row.get("keff_medio", 0),
                "mwe": row["mwe"],
                "temp": row.get("temp_final", 0),
            }
            for row in exp2.get("muestras", [])
        ],
        "exp3_outcome": exp3_rows,
        "exp4_mwe_vs_flow": [
            {"flujo": row["flujo_masico"], "mwe": row["mwe"], "temp": row["temp"]}
            for row in exp4.get("resultados", [])
        ],
    }


def _esc(value: Any) -> str:
    """Escapa un valor para meterlo en el HTML de las graficas."""
    text = "" if value is None else str(value)
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _svg_polyline(rows: list[dict[str, Any]]) -> str:
    """Polilinea SVG de una serie numerica. No es una grafica externa."""
    if not rows:
        return ""
    keys = list(rows[0].keys())
    y_key = next(
        (
            key
            for key in keys[1:]
            if isinstance(rows[0].get(key), (int, float))
            and not isinstance(rows[0].get(key), bool)
        ),
        None,
    )
    if y_key is None:
        return ""
    numeric: list[tuple[float, float]] = []
    for index, row in enumerate(rows):
        raw_x = row.get(keys[0], index)
        raw_y = row.get(y_key)
        if isinstance(raw_x, bool) or not isinstance(raw_x, (int, float)):
            raw_x = index
        if isinstance(raw_y, bool) or not isinstance(raw_y, (int, float)):
            continue
        numeric.append((float(raw_x), float(raw_y)))
    if len(numeric) < 2:
        return ""
    xs = [point[0] for point in numeric]
    ys = [point[1] for point in numeric]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    span_x = max(max_x - min_x, 1e-9)
    span_y = max(max_y - min_y, 1e-9)
    coords = []
    for x_val, y_val in numeric:
        px = 20 + (x_val - min_x) / span_x * 360
        py = 140 - (y_val - min_y) / span_y * 110
        coords.append(f"{px:.1f},{py:.1f}")
    points = " ".join(coords)
    return (
        "<svg viewBox='0 0 400 160' width='400' height='160'>"
        f"<polyline fill='none' stroke='#2f6fad' stroke-width='2' points='{points}'/>"
        f"</svg><p>{_esc(keys[0])} → {_esc(y_key)}</p>"
    )


def render_charts_html(charts: dict[str, Any]) -> str:
    """Tablas y SVG a partir del JSON de charts. No es un HTML escrito a mano."""
    parts = [
        "<!DOCTYPE html>",
        "<html lang='es'><head><meta charset='utf-8'>",
        "<title>Graficas de validacion — ReactorPWR</title>",
        (
            "<style>body{font-family:sans-serif;margin:24px}"
            "table{border-collapse:collapse;margin:8px 0 16px}"
            "td,th{border:1px solid #889;padding:4px 8px;text-align:right}"
            "th{background:#eef3f8}</style></head><body>"
        ),
        "<h1>Graficas de validacion</h1>",
        "<p>Generado desde el JSON de charts. No editar a mano.</p>",
    ]
    for name, rows in charts.items():
        parts.append(f"<h2>{_esc(name)}</h2>")
        if not rows:
            parts.append("<p>(sin datos)</p>")
            continue
        keys = list(rows[0].keys())
        header = "".join(f"<th>{_esc(key)}</th>" for key in keys)
        parts.append(f"<table><tr>{header}</tr>")
        for row in rows:
            cells = "".join(f"<td>{_esc(row.get(key))}</td>" for key in keys)
            parts.append(f"<tr>{cells}</tr>")
        parts.append("</table>")
        parts.append(_svg_polyline(rows))
    parts.append("</body></html>")
    return "\n".join(parts)


def write_charts_html(charts: dict[str, Any], path: Path) -> Path:
    """Escribe el HTML en ``path``, creando la carpeta. Otra ruta no se toca."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_charts_html(charts), encoding="utf-8")
    return path


def write_report(
    report: dict[str, Any],
    out_dir: Path | None = None,
    session_name: str | None = None,
) -> Path:
    """JSON y HTML juntos. Con ``session_name``, van a ``logs/validacion/<sesion>/``."""
    from src.utils.logger import resolve_logs_root

    out = out_dir or (resolve_logs_root() / "validacion")
    if session_name:
        out = out / session_name
    out.mkdir(parents=True, exist_ok=True)
    path = out / "report_experimentos.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_charts_html(report.get("charts") or {}, out / "graficas_validacion.html")
    return path


def main() -> None:
    """Corre los cuatro experimentos de la ventana y guarda el informe de esta sesion."""
    logger = SimulationLogger(
        run_name="validation_report",
        text_every=1,
        informe_every=10,
    )
    report = build_report(logger=logger)
    path = write_report(report, session_name=logger.log_dir.name)
    logger.export_telemetry()
    print(f"Guardado: {path}")
    print(f"Logs: {logger.log_dir}")
    print(f"Informe: {logger.log_dir / 'informe_academico.txt'}")
    print(json.dumps(report["charts"], indent=2))


if __name__ == "__main__":
    main()
