"""Streamlit entry point: page config + routing only. No business logic here."""

from __future__ import annotations

import streamlit as st

from medidasauto.config import get_settings
from medidasauto.ui import i18n_es as t
from medidasauto.ui.pages import render_history_page, render_main_page, render_sidebar
from medidasauto.ui.state import AppState

st.set_page_config(page_title=t.APP_TITLE, page_icon=t.APP_ICON, layout="wide")

AppState.init()
settings = get_settings()
profile = render_sidebar(settings)

if AppState.get_page() == "historial":
    render_history_page(settings, profile)
else:
    render_main_page(settings, profile)
