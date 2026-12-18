import json

import pytest

from cartpole_rl import plots


def test_metrics():
    runs = [dict(final=[500, 300], curve=[[2500, [450]], [5000, [475]]], seconds=2),
            dict(final=[100, 100], curve=[[2500, [200]], [5000, [300]]], seconds=4)]
    row = plots.metrics("prueba", runs)
    assert row[2] == 250
    assert row[4] == pytest.approx(212.132034)
    assert row[5:] == [25, 1, 5000, 3]


def test_figures(tmp_path, monkeypatch):
    # Datos sintéticos solo en memoria. Nunca se escriben en results.
    def fixture(tag):
        return dict(final=[400, 500], curve=[[2500, [100]], [50000, [490]]], seconds=1)
    monkeypatch.setattr(plots, "load", fixture)
    monkeypatch.setattr(plots, "OUT", tmp_path)
    plots.sweep_plot()
    plots.comparison()
    assert len((tmp_path / "metricas.csv").read_text(encoding="utf-8-sig").splitlines()) == 11
    for name in ["aprendizaje", "barrido"]:
        assert (tmp_path / f"{name}.png").stat().st_size > 10000
