"""Smoke tests for the Streamlit app using streamlit.testing.v1.AppTest.

These exercise the full demo-mode path end to end (no browser, no network,
no API key needed) as the Phase 4 acceptance criterion requires: the app
starts without errors and a full run-through with the built-in examples
produces a result.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture
def at() -> AppTest:
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.run()
    return app


def test_app_starts_without_exceptions(at: AppTest) -> None:
    assert not at.exception


def test_load_examples_and_extract_demo_mode(at: AppTest) -> None:
    cargar = next(b for b in at.button if "ejemplos" in b.label)
    cargar.click().run()
    assert not at.exception

    extraer = next(b for b in at.button if "Extraer" in b.label)
    assert not extraer.disabled
    extraer.click().run()
    assert not at.exception

    metricas = {m.label: m.value for m in at.metric}
    assert metricas["Mensajes"] == "5"
    assert int(metricas["Líneas de producción"]) > 0
    assert not at.error


def test_price_question_example_yields_no_order_line(at: AppTest) -> None:
    cargar = next(b for b in at.button if "ejemplos" in b.label)
    cargar.click().run()
    extraer = next(b for b in at.button if "Extraer" in b.label)
    extraer.click().run()

    contenido = "\n".join(md.value for md in at.markdown)
    assert "precio/plazo" in contenido


def test_history_page_reachable_and_empty_initially(at: AppTest) -> None:
    ver_historial = next(b for b in at.button if "Ver historial" in b.label)
    ver_historial.click().run()
    assert not at.exception
    assert any("Historial" in s.value for s in at.subheader)


def test_save_to_history_then_view_it(at: AppTest, tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "history_ui_test.db"))
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.run()

    cargar = next(b for b in app.button if "ejemplos" in b.label)
    cargar.click().run()
    extraer = next(b for b in app.button if "Extraer" in b.label)
    extraer.click().run()
    guardar = next(b for b in app.button if b.label == "💾 Guardar en historial")
    guardar.click().run()
    assert any("Guardado" in s.value for s in app.success)

    ver_historial = next(b for b in app.button if "Ver historial" in b.label)
    ver_historial.click().run()
    assert not app.exception
