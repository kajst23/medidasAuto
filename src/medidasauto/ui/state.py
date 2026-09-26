"""Typed wrapper around ``st.session_state``. Every UI state key lives here, nowhere else.

No scattered ``st.session_state["some_key"]`` calls in page/component code —
everything goes through ``AppState`` so the set of keys the app uses is
visible in one place.
"""

from __future__ import annotations

from typing import Any

import streamlit as st

from medidasauto.domain.models import ProductionRow
from medidasauto.extraction.extractor import MensajeConError
from medidasauto.ui import i18n_en as t

_PREFIX = "medidasauto__"


def _k(name: str) -> str:
    return f"{_PREFIX}{name}"


class AppState:
    """Typed accessors over ``st.session_state``."""

    _RAW_TEXT = _k("raw_text")
    _MESSAGES = _k("messages")
    _PROFILE_PATH = _k("profile_path")
    _DEMO_MODE = _k("demo_mode")
    _PII_MASKING = _k("pii_masking")
    _SAVE_RAW_MESSAGES = _k("save_raw_messages")
    _RESULT_ROWS = _k("result_rows")
    _RESULT_SIN_PEDIDO = _k("result_sin_pedido")
    _RESULT_CON_ERROR = _k("result_con_error")
    _RUN_STATS = _k("run_stats")
    _FILTER_TIPO = _k("filter_tipo")
    _FILTER_SOLO_AVISOS = _k("filter_solo_avisos")
    _SELECTED_ROW_ID = _k("selected_row_id")
    _PAGE = _k("page")
    _LAST_SAVED_LOTE_ID = _k("last_saved_lote_id")
    _MENSAJES_ORIGINALES = _k("mensajes_originales")

    @staticmethod
    def init() -> None:
        defaults: dict[str, Any] = {
            AppState._RAW_TEXT: "",
            AppState._MESSAGES: [],
            AppState._PROFILE_PATH: None,
            AppState._DEMO_MODE: True,
            AppState._PII_MASKING: True,
            AppState._SAVE_RAW_MESSAGES: False,
            AppState._RESULT_ROWS: [],
            AppState._RESULT_SIN_PEDIDO: [],
            AppState._RESULT_CON_ERROR: [],
            AppState._RUN_STATS: None,
            AppState._FILTER_TIPO: t.PASO3_FILTRO_TIPO_TODOS,
            AppState._FILTER_SOLO_AVISOS: False,
            AppState._SELECTED_ROW_ID: None,
            AppState._PAGE: "inicio",
            AppState._LAST_SAVED_LOTE_ID: None,
            AppState._MENSAJES_ORIGINALES: {},
        }
        for key, value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = value

    # --- raw pasted text ---
    @staticmethod
    def get_raw_text() -> str:
        return str(st.session_state[AppState._RAW_TEXT])

    @staticmethod
    def set_raw_text(value: str) -> None:
        st.session_state[AppState._RAW_TEXT] = value

    # --- detected/editable messages ---
    @staticmethod
    def get_messages() -> list[str]:
        return list(st.session_state[AppState._MESSAGES])

    @staticmethod
    def set_messages(value: list[str]) -> None:
        st.session_state[AppState._MESSAGES] = list(value)

    # --- profile ---
    @staticmethod
    def get_profile_path() -> str | None:
        return st.session_state[AppState._PROFILE_PATH]

    @staticmethod
    def set_profile_path(value: str) -> None:
        st.session_state[AppState._PROFILE_PATH] = value

    # --- provider / demo mode ---
    @staticmethod
    def get_demo_mode() -> bool:
        return bool(st.session_state[AppState._DEMO_MODE])

    @staticmethod
    def set_demo_mode(value: bool) -> None:
        st.session_state[AppState._DEMO_MODE] = value

    # --- privacy toggles ---
    @staticmethod
    def get_pii_masking() -> bool:
        return bool(st.session_state[AppState._PII_MASKING])

    @staticmethod
    def set_pii_masking(value: bool) -> None:
        st.session_state[AppState._PII_MASKING] = value

    @staticmethod
    def get_save_raw_messages() -> bool:
        return bool(st.session_state[AppState._SAVE_RAW_MESSAGES])

    @staticmethod
    def set_save_raw_messages(value: bool) -> None:
        st.session_state[AppState._SAVE_RAW_MESSAGES] = value

    # --- extraction results ---
    @staticmethod
    def get_result_rows() -> list[ProductionRow]:
        return list(st.session_state[AppState._RESULT_ROWS])

    @staticmethod
    def set_result_rows(value: list[ProductionRow]) -> None:
        st.session_state[AppState._RESULT_ROWS] = list(value)

    @staticmethod
    def get_result_sin_pedido() -> list[Any]:
        return list(st.session_state[AppState._RESULT_SIN_PEDIDO])

    @staticmethod
    def set_result_sin_pedido(value: list[Any]) -> None:
        st.session_state[AppState._RESULT_SIN_PEDIDO] = list(value)

    @staticmethod
    def get_result_con_error() -> list[MensajeConError]:
        return list(st.session_state[AppState._RESULT_CON_ERROR])

    @staticmethod
    def set_result_con_error(value: list[MensajeConError]) -> None:
        st.session_state[AppState._RESULT_CON_ERROR] = list(value)

    @staticmethod
    def get_run_stats() -> dict[str, Any] | None:
        return st.session_state[AppState._RUN_STATS]

    @staticmethod
    def set_run_stats(value: dict[str, Any] | None) -> None:
        st.session_state[AppState._RUN_STATS] = value

    # --- filters ---
    @staticmethod
    def get_filter_tipo() -> str:
        return str(st.session_state[AppState._FILTER_TIPO])

    @staticmethod
    def set_filter_tipo(value: str) -> None:
        st.session_state[AppState._FILTER_TIPO] = value

    @staticmethod
    def get_filter_solo_avisos() -> bool:
        return bool(st.session_state[AppState._FILTER_SOLO_AVISOS])

    @staticmethod
    def set_filter_solo_avisos(value: bool) -> None:
        st.session_state[AppState._FILTER_SOLO_AVISOS] = value

    # --- audit selection ---
    @staticmethod
    def get_selected_row_id() -> tuple[str, int] | None:
        return st.session_state[AppState._SELECTED_ROW_ID]

    @staticmethod
    def set_selected_row_id(value: tuple[str, int] | None) -> None:
        st.session_state[AppState._SELECTED_ROW_ID] = value

    # --- page routing ---
    @staticmethod
    def get_page() -> str:
        return str(st.session_state[AppState._PAGE])

    @staticmethod
    def set_page(value: str) -> None:
        st.session_state[AppState._PAGE] = value

    # --- last saved batch (for a one-time confirmation message) ---
    @staticmethod
    def get_last_saved_lote_id() -> int | None:
        return st.session_state[AppState._LAST_SAVED_LOTE_ID]

    @staticmethod
    def set_last_saved_lote_id(value: int | None) -> None:
        st.session_state[AppState._LAST_SAVED_LOTE_ID] = value

    # --- original message text, keyed by id (for the audit panel + history) ---
    @staticmethod
    def get_mensajes_originales() -> dict[str, str]:
        return dict(st.session_state[AppState._MENSAJES_ORIGINALES])

    @staticmethod
    def set_mensajes_originales(value: dict[str, str]) -> None:
        st.session_state[AppState._MENSAJES_ORIGINALES] = dict(value)

    @staticmethod
    def clear_results() -> None:
        AppState.set_result_rows([])
        AppState.set_result_sin_pedido([])
        AppState.set_result_con_error([])
        AppState.set_run_stats(None)
        AppState.set_selected_row_id(None)
        AppState.set_last_saved_lote_id(None)
