"""Streamlit entry point: page config + routing only. No business logic here."""

from __future__ import annotations

import os

import streamlit as st

from medidasauto.config import get_settings
from medidasauto.ui import i18n_es as t
from medidasauto.ui.pages import render_history_page, render_main_page, render_sidebar
from medidasauto.ui.state import AppState

st.set_page_config(page_title=t.APP_TITLE, page_icon=t.APP_ICON, layout="wide")

_SECRET_KEYS = (
    "LLM_PROVIDER",
    "LLM_MODEL",
    "GEMINI_API_KEY",
    "ANTHROPIC_API_KEY",
    "BATCH_MAX_MESSAGES",
    "BATCH_MAX_TOKENS",
    "LLM_MAX_RETRIES",
    "PII_MASKING_ENABLED",
    "DATABASE_PATH",
    "ESTIMATED_SECONDS_SAVED_PER_MESSAGE",
)


def _load_streamlit_secrets_into_env() -> None:
    """Bridge Streamlit Community Cloud's st.secrets into env vars.

    Settings is a plain pydantic-settings object that only ever reads from
    the environment / .env — this is the one place that lets a Cloud
    deployment's secrets.toml reach it too, without teaching config.py
    about Streamlit. Locally, with no secrets.toml, this is a silent no-op.
    """
    try:
        for key in _SECRET_KEYS:
            if key in st.secrets and key not in os.environ:
                os.environ[key] = str(st.secrets[key])
    except Exception:
        pass


_load_streamlit_secrets_into_env()

AppState.init()
settings = get_settings()
profile = render_sidebar(settings)

if AppState.get_page() == "historial":
    render_history_page(settings, profile)
else:
    render_main_page(settings, profile)
