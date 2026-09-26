"""Reusable Streamlit UI pieces: CSS, metrics, the editable table, warning banners.

No business logic here — only display and the thin data-shape glue needed
to round-trip a ``ProductionRow`` list through ``st.data_editor``. The
actual re-validation after an edit is ``postprocess.revalidate_row``.
"""

from __future__ import annotations

import html
from typing import Any, get_args

import pandas as pd
import streamlit as st

from medidasauto.config import Settings
from medidasauto.domain.models import Accionamiento, LadoMando, ProductionRow, ProductType
from medidasauto.domain.profiles import CompanyProfile
from medidasauto.extraction.postprocess import revalidate_row
from medidasauto.ui import i18n_en as t

_CSS = """
<style>
.mda-hero {
    padding: 0.9rem 1.1rem;
    border-radius: 0.6rem;
    background: linear-gradient(135deg, #10243e 0%, #1b3b5f 100%);
    color: #f4f1ea;
    margin-bottom: 1rem;
}
.mda-hero small { opacity: 0.85; }
.mda-badge {
    display: inline-block;
    padding: 0.1rem 0.55rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    margin-right: 0.3rem;
}
.mda-badge-error { background: #f8d7da; color: #7a1f27; }
.mda-badge-advertencia { background: #fff3cd; color: #7a5b00; }
.mda-badge-ok { background: #d4edda; color: #1e5c2f; }
mark.mda-cita { background: #ffe58a; padding: 0 0.15rem; border-radius: 0.2rem; }
</style>
"""

_COL = t.TABLA_COLUMNAS  # shorthand: single source of truth for these headers is i18n_en.py

_COLUMNAS_TABLA = [
    _COL["pedido"],
    _COL["linea"],
    _COL["estado"],
    _COL["producto"],
    _COL["subtipo"],
    _COL["cantidad"],
    _COL["ancho"],
    _COL["alto"],
    _COL["salida"],
    _COL["color_tejido"],
    _COL["color_estructura"],
    _COL["accionamiento"],
    _COL["lado"],
    _COL["instalacion"],
    _COL["ubicacion"],
    _COL["observaciones"],
    _COL["avisos"],
]

_ACCIONAMIENTO_OPCIONES: list[str] = ["", *get_args(Accionamiento)]
_LADO_OPCIONES: list[str] = ["", *get_args(LadoMando)]
_TIPO_OPCIONES: list[str] = [tp.value for tp in ProductType]


def inject_css() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def render_hero() -> None:
    st.markdown(
        f'<div class="mda-hero"><h2 style="margin:0">{t.APP_ICON} {t.APP_TITLE}</h2>'
        f"<small>{t.HERO_SUBTITLE}</small>"
        "</div>",
        unsafe_allow_html=True,
    )


def _severidad_row(row: ProductionRow) -> str:
    if row.tiene_errores():
        return t.PASO3_ICONO_ERROR
    if row.tiene_advertencias():
        return t.PASO3_ICONO_ADVERTENCIA
    return "✅"


def render_metrics(rows: list[ProductionRow], num_mensajes: int, settings: Settings) -> None:
    num_lineas = len(rows)
    num_unidades = sum(row.cantidad for row in rows)
    num_avisos = sum(len(row.avisos) for row in rows)
    segundos_ahorrados = num_mensajes * settings.estimated_seconds_saved_per_message

    cols = st.columns(5)
    cols[0].metric(t.PASO3_METRICA_MENSAJES, num_mensajes)
    cols[1].metric(t.PASO3_METRICA_LINEAS, num_lineas)
    cols[2].metric(t.PASO3_METRICA_UNIDADES, num_unidades)
    cols[3].metric(t.PASO3_METRICA_AVISOS, num_avisos)
    minutos = segundos_ahorrados // 60
    segundos_resto = segundos_ahorrados % 60
    cols[4].metric(t.PASO3_METRICA_TIEMPO_AHORRADO, f"{minutos} min {segundos_resto} s")
    st.caption(
        t.PASO3_TIEMPO_AHORRADO_NOTA.format(segundos=settings.estimated_seconds_saved_per_message)
    )


def rows_to_dataframe(rows: list[ProductionRow]) -> pd.DataFrame:
    """Flatten ProductionRows into the fixed internal editing table."""
    registros: list[dict[str, Any]] = []
    for row in rows:
        registros.append(
            {
                _COL["pedido"]: row.id_mensaje,
                _COL["linea"]: row.num_linea,
                _COL["estado"]: _severidad_row(row),
                _COL["producto"]: row.tipo_producto.value,
                _COL["subtipo"]: row.subtipo or "",
                _COL["cantidad"]: row.cantidad,
                _COL["ancho"]: row.ancho_mm,
                _COL["alto"]: row.alto_mm,
                _COL["salida"]: row.salida_mm,
                _COL["color_tejido"]: row.color_tejido or "",
                _COL["color_estructura"]: row.color_estructura or "",
                _COL["accionamiento"]: row.accionamiento or "",
                _COL["lado"]: row.lado_mando or "",
                _COL["instalacion"]: row.instalacion or "",
                _COL["ubicacion"]: row.ubicacion or "",
                _COL["observaciones"]: row.observaciones or "",
                _COL["avisos"]: "; ".join(a.mensaje for a in row.avisos),
            }
        )
    return pd.DataFrame(registros, columns=_COLUMNAS_TABLA)


def dataframe_to_rows(
    df: pd.DataFrame, rows_originales: list[ProductionRow], profile: CompanyProfile
) -> list[ProductionRow]:
    """Apply an edited DataFrame back onto the original rows and re-validate."""
    resultado: list[ProductionRow] = []
    for original, (_, edited) in zip(rows_originales, df.iterrows(), strict=True):
        actualizado = original.model_copy(
            update={
                "tipo_producto": ProductType(edited[_COL["producto"]]),
                "subtipo": edited[_COL["subtipo"]] or None,
                "cantidad": int(edited[_COL["cantidad"]])
                if pd.notna(edited[_COL["cantidad"]])
                else 1,
                "ancho_mm": int(edited[_COL["ancho"]]) if pd.notna(edited[_COL["ancho"]]) else None,
                "alto_mm": int(edited[_COL["alto"]]) if pd.notna(edited[_COL["alto"]]) else None,
                "salida_mm": int(edited[_COL["salida"]])
                if pd.notna(edited[_COL["salida"]])
                else None,
                "color_tejido": edited[_COL["color_tejido"]] or None,
                "color_estructura": edited[_COL["color_estructura"]] or None,
                "accionamiento": edited[_COL["accionamiento"]] or None,
                "lado_mando": edited[_COL["lado"]] or None,
                "instalacion": edited[_COL["instalacion"]] or None,
                "ubicacion": edited[_COL["ubicacion"]] or None,
                "observaciones": edited[_COL["observaciones"]] or None,
            }
        )
        resultado.append(revalidate_row(actualizado, profile))
    return resultado


def render_editable_table(
    rows: list[ProductionRow], profile: CompanyProfile, key: str
) -> list[ProductionRow]:
    """Render the review table; returns the (re-validated) edited rows."""
    if not rows:
        st.info(t.PASO3_TABLA_SIN_DATOS)
        return rows

    df = rows_to_dataframe(rows)
    edited_df = st.data_editor(
        df,
        key=key,
        hide_index=True,
        num_rows="fixed",
        disabled=[_COL["pedido"], _COL["linea"], _COL["estado"], _COL["avisos"]],
        column_config={
            _COL["producto"]: st.column_config.SelectboxColumn(
                options=_TIPO_OPCIONES, required=True
            ),
            _COL["accionamiento"]: st.column_config.SelectboxColumn(
                options=_ACCIONAMIENTO_OPCIONES
            ),
            _COL["lado"]: st.column_config.SelectboxColumn(options=_LADO_OPCIONES),
            _COL["cantidad"]: st.column_config.NumberColumn(min_value=1, step=1),
            _COL["ancho"]: st.column_config.NumberColumn(min_value=0, step=10),
            _COL["alto"]: st.column_config.NumberColumn(min_value=0, step=10),
            _COL["salida"]: st.column_config.NumberColumn(min_value=0, step=10),
        },
    )
    return dataframe_to_rows(edited_df, rows, profile)


def render_audit_panel(rows: list[ProductionRow], mensajes_originales: dict[str, str]) -> None:
    """Let the user pick one line and see its source quote highlighted in context."""
    if not rows:
        return
    opciones = {
        t.AUDIT_OPTION_LABEL.format(id=r.id_mensaje, n=r.num_linea, tipo=r.tipo_producto.value): r
        for r in rows
    }
    etiqueta = st.selectbox(t.PASO3_CITA_ORIGINAL_TITULO, list(opciones.keys()))
    row = opciones[etiqueta]

    st.markdown(f"**{t.PASO3_CITA_ORIGINAL_TITULO}:** _{row.cita_original}_")

    texto_original = mensajes_originales.get(row.id_mensaje)
    if texto_original and row.cita_original and row.cita_original in texto_original:
        antes, _, despues = texto_original.partition(row.cita_original)
        resaltado = (
            html.escape(antes)
            + f'<mark class="mda-cita">{html.escape(row.cita_original)}</mark>'
            + html.escape(despues)
        )
        st.markdown(f"<div>{resaltado}</div>", unsafe_allow_html=True)
    elif texto_original:
        st.caption(texto_original)


def render_avisos_badges(rows: list[ProductionRow]) -> None:
    num_error = sum(1 for r in rows if r.tiene_errores())
    num_advertencia = sum(1 for r in rows if r.tiene_advertencias() and not r.tiene_errores())
    num_ok = len(rows) - num_error - num_advertencia
    st.markdown(
        f'<span class="mda-badge mda-badge-error">{t.PASO3_ICONO_ERROR} {num_error}</span>'
        f'<span class="mda-badge mda-badge-advertencia">{t.PASO3_ICONO_ADVERTENCIA} {num_advertencia}</span>'
        f'<span class="mda-badge mda-badge-ok">✅ {num_ok}</span>',
        unsafe_allow_html=True,
    )
