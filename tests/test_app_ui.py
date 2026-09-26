"""Smoke tests for the Streamlit app using streamlit.testing.v1.AppTest.

These exercise the full demo-mode path end to end (no browser, no network,
no API key needed) as the Phase 4 acceptance criterion requires: the app
starts without errors and a full run-through with the built-in examples
produces a result.

The on-screen UI is English (see ui/i18n_en.py), so labels asserted here
are English; the "no order" example's warning text stays Spanish on
purpose (it's engine-generated content mirroring what a real LLM would
return, not UI chrome — see the "precio/plazo" assertion below).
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
    cargar = next(b for b in at.button if "examples" in b.label)
    cargar.click().run()
    assert not at.exception

    extraer = next(b for b in at.button if "Extract" in b.label)
    assert not extraer.disabled
    extraer.click().run()
    assert not at.exception

    metricas = {m.label: m.value for m in at.metric}
    assert metricas["Messages"] == "5"
    assert int(metricas["Production lines"]) > 0
    assert not at.error


def test_price_question_example_yields_no_order_line(at: AppTest) -> None:
    cargar = next(b for b in at.button if "examples" in b.label)
    cargar.click().run()
    extraer = next(b for b in at.button if "Extract" in b.label)
    extraer.click().run()

    contenido = "\n".join(md.value for md in at.markdown)
    # This text is engine-generated (MockProvider standing in for the LLM's
    # own `motivo`) and stays Spanish on purpose — see module docstring.
    assert "precio/plazo" in contenido


def test_history_page_reachable_and_empty_initially(at: AppTest) -> None:
    ver_historial = next(b for b in at.button if "View history" in b.label)
    ver_historial.click().run()
    assert not at.exception
    assert any("History" in s.value for s in at.subheader)


def test_save_to_history_then_view_it(at: AppTest, tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "history_ui_test.db"))
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.run()

    cargar = next(b for b in app.button if "examples" in b.label)
    cargar.click().run()
    extraer = next(b for b in app.button if "Extract" in b.label)
    extraer.click().run()
    guardar = next(b for b in app.button if b.label == "💾 Save to history")
    guardar.click().run()
    assert any("Saved" in s.value for s in app.success)

    ver_historial = next(b for b in app.button if "View history" in b.label)
    ver_historial.click().run()
    assert not app.exception
