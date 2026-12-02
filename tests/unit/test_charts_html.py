from src.scripts.validate_experiments_report import (
    charts_from_live_results,
    render_charts_html,
    write_charts_html,
)


def test_render_charts_html_includes_table_and_svg() -> None:
    charts = charts_from_live_results(
        {
            1: {
                "resultados": [
                    {"control_rods_pct": 0.0, "keff_medio": 1.2},
                    {"control_rods_pct": 50.0, "keff_medio": 1.0},
                ]
            }
        }
    )
    html = render_charts_html(charts)
    assert "<table>" in html
    assert "exp1_keff_vs_rods" in html
    assert "<svg" in html
    assert "No editar a mano" in html


def test_write_charts_html_overwrites_file(tmp_path) -> None:
    path = tmp_path / "validacion" / "graficas_validacion.html"
    write_charts_html({"vacio": []}, path)
    text = path.read_text(encoding="utf-8")
    assert "vacio" in text
    assert "(sin datos)" in text
