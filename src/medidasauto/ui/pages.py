"""Page-level composition: sidebar, the 3-step main workflow, and the history page.

All business logic (extraction, postprocessing, export, storage) is
imported from the ``medidasauto`` package proper — this module only wires
Streamlit widgets to it and to ``AppState``.
"""

from __future__ import annotations

import io
import re
from pathlib import Path
from typing import get_args

import pandas as pd
import streamlit as st

from medidasauto.config import Settings
from medidasauto.domain.models import ProductType
from medidasauto.domain.profiles import (
    CampoRequerible,
    CompanyProfile,
    list_profiles,
    load_profile,
    save_profile,
)
from medidasauto.export.csv import export_to_csv_bytes, generate_csv_filename
from medidasauto.export.excel import export_to_excel_bytes, generate_filename
from medidasauto.extraction.extractor import extract_messages
from medidasauto.extraction.pii import mask_pii
from medidasauto.extraction.postprocess import process_lines
from medidasauto.extraction.providers.base import LLMProvider
from medidasauto.extraction.providers.mock import MockProvider
from medidasauto.extraction.splitter import Mensaje, build_messages, split_messages
from medidasauto.storage.history import (
    delete_all_history,
    delete_batch,
    get_batch_messages,
    get_batch_rows,
    get_connection,
    list_batches,
    save_batch,
)
from medidasauto.ui import i18n_en as t
from medidasauto.ui.components import (
    inject_css,
    render_audit_panel,
    render_avisos_badges,
    render_editable_table,
    render_hero,
    render_metrics,
)
from medidasauto.ui.state import AppState

PROFILES_DIR = Path("profiles")

_CAMPOS_POSIBLES: list[CampoRequerible] = list(get_args(CampoRequerible))

_EJEMPLOS = [
    "Buenas, necesito 2 toldos de brazos invisibles, 4 m de ancho por 3 de salida, "
    "lona gris antracita, estructura blanca, con motor y mando a la derecha. Gracias.",
    "Hola, quiero 3 estores de 120 x 150.",
    "1 persiana blanca 100x120 y 2 marrones 90x120, todas manuales, cadena a la izquierda",
    "ola. mosq corredera 1,20x1,40 blanca x2 y otra plisada 80x210 marrón. gracias",
    "Buenos días, ¿cuánto cuesta más o menos un toldo para un balcón y cuánto tardan?",
]


def _slugify(nombre: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", nombre.strip().lower()).strip("-")
    return slug or "perfil"


def _leer_archivo_subido(uploaded_file: object) -> str:
    nombre = getattr(uploaded_file, "name", "").lower()
    contenido = uploaded_file.read()  # type: ignore[attr-defined]
    if nombre.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(contenido))
        columna = next(
            (c for c in df.columns if any(p in c.lower() for p in ("texto", "mensaje", "text"))),
            df.columns[0],
        )
        return "\n---\n".join(str(v) for v in df[columna].tolist())
    for encoding in ("utf-8", "latin-1"):
        try:
            return contenido.decode(encoding)
        except UnicodeDecodeError:
            continue
    return contenido.decode("utf-8", errors="replace")


def _build_provider(settings: Settings) -> LLMProvider | None:
    """Build the configured real provider, or None if it can't be built."""
    if settings.llm_provider == "gemini" and settings.gemini_api_key and settings.llm_model:
        from medidasauto.extraction.providers.gemini import GeminiProvider

        return GeminiProvider(settings.gemini_api_key, settings.llm_model, settings.llm_max_retries)
    if settings.llm_provider == "anthropic" and settings.anthropic_api_key and settings.llm_model:
        from medidasauto.extraction.providers.anthropic import AnthropicProvider

        return AnthropicProvider(
            settings.anthropic_api_key, settings.llm_model, settings.llm_max_retries
        )
    return None


# --- Sidebar -----------------------------------------------------------------


def render_sidebar(settings: Settings) -> CompanyProfile:
    st.sidebar.title(f"{t.APP_ICON} MedidasAuto")

    perfiles_disponibles = list_profiles(PROFILES_DIR)
    if not perfiles_disponibles:
        st.sidebar.error(t.SIDEBAR_SIN_PERFILES)
        st.stop()
    nombres_por_stem = {p.stem: p for p in perfiles_disponibles}

    profile_path_guardada = AppState.get_profile_path()
    stem_actual = Path(profile_path_guardada).stem if profile_path_guardada else None
    opciones = list(nombres_por_stem.keys())
    indice = opciones.index(stem_actual) if stem_actual in opciones else 0
    seleccion = st.sidebar.selectbox(
        t.SIDEBAR_PERFIL_LABEL, opciones, index=indice, help=t.SIDEBAR_PERFIL_HELP
    )
    profile_path = nombres_por_stem[seleccion]
    AppState.set_profile_path(str(profile_path))
    profile = load_profile(profile_path)

    with st.sidebar.expander(t.SIDEBAR_CAMPOS_REQUERIDOS_EXPANDER):
        nuevos_requeridos: dict[ProductType, list[CampoRequerible]] = {}
        for tipo in ProductType:
            if tipo == ProductType.OTRO:
                continue
            st.markdown(f"**{t.TIPO_PRODUCTO_LABELS[tipo.value]}**")
            seleccionados = []
            actuales = set(profile.campos_requeridos(tipo))
            cols = st.columns(2)
            for idx, campo in enumerate(_CAMPOS_POSIBLES):
                with cols[idx % 2]:
                    marcado = st.checkbox(
                        t.CAMPO_REQUERIBLE_LABELS[campo],
                        value=campo in actuales,
                        key=f"req_{tipo.value}_{campo}",
                    )
                if marcado:
                    seleccionados.append(campo)
            nuevos_requeridos[tipo] = seleccionados
        nuevos_requeridos[ProductType.OTRO] = []
        profile = profile.model_copy(update={"requeridos": nuevos_requeridos})

        nombre_nuevo = st.text_input(t.SIDEBAR_GUARDAR_PERFIL_NOMBRE)
        if st.button(t.SIDEBAR_GUARDAR_PERFIL_BOTON) and nombre_nuevo.strip():
            nuevo_perfil = profile.model_copy(update={"nombre": nombre_nuevo.strip()})
            destino = PROFILES_DIR / f"{_slugify(nombre_nuevo)}.yaml"
            save_profile(nuevo_perfil, destino)
            st.sidebar.success(t.SIDEBAR_GUARDAR_PERFIL_OK)

    with st.sidebar.expander(t.SIDEBAR_MODO_AVANZADO_EXPANDER):
        st.text(f"{t.SIDEBAR_PROVEEDOR_LABEL}: {settings.llm_provider}")
        st.text(f"{t.SIDEBAR_MODELO_LABEL}: {settings.llm_model or '—'}")
        demo = st.checkbox(
            t.SIDEBAR_MODO_DEMO_LABEL, value=AppState.get_demo_mode(), help=t.SIDEBAR_MODO_DEMO_HELP
        )
        AppState.set_demo_mode(demo)
        if not demo and settings.llm_provider != "mock":
            if settings.has_api_key_for_current_provider():
                st.success(t.SIDEBAR_ESTADO_CLAVE_OK)
            else:
                st.error(t.SIDEBAR_ESTADO_CLAVE_FALTA)

    with st.sidebar.expander(t.SIDEBAR_PRIVACIDAD_EXPANDER, expanded=True):
        pii = st.checkbox(
            t.SIDEBAR_OCULTAR_DATOS_LABEL,
            value=AppState.get_pii_masking(),
            help=t.SIDEBAR_OCULTAR_DATOS_HELP,
        )
        AppState.set_pii_masking(pii)
        guardar_msgs = st.checkbox(
            t.SIDEBAR_GUARDAR_MENSAJES_LABEL,
            value=AppState.get_save_raw_messages(),
            help=t.SIDEBAR_GUARDAR_MENSAJES_HELP,
        )
        AppState.set_save_raw_messages(guardar_msgs)
        st.caption(t.SIDEBAR_AVISO_PROVEEDOR_EXTERNO)

    st.sidebar.divider()
    col_a, col_b = st.sidebar.columns(2)
    if col_a.button(t.SIDEBAR_INICIO_LINK, use_container_width=True):
        AppState.set_page("inicio")
    if col_b.button(t.SIDEBAR_HISTORIAL_LINK, use_container_width=True):
        AppState.set_page("historial")

    return profile


# --- Main page: step 1 --------------------------------------------------------


def _render_paso1() -> None:
    st.subheader(t.PASO1_TITULO)
    texto = st.text_area(
        t.PASO1_TEXTAREA_LABEL,
        value=AppState.get_raw_text(),
        height=160,
        placeholder=t.PASO1_TEXTAREA_PLACEHOLDER,
    )
    AppState.set_raw_text(texto)

    col1, col2 = st.columns(2)
    with col1, st.container():
        if st.button(t.PASO1_SEPARAR_BOTON, use_container_width=True):
            AppState.set_messages(split_messages(texto))
    with col2, st.container():
        if st.button(t.PASO1_CARGAR_EJEMPLOS_BOTON, use_container_width=True):
            AppState.set_messages(list(_EJEMPLOS))
            AppState.set_raw_text("\n---\n".join(_EJEMPLOS))

    archivos = st.file_uploader(
        t.PASO1_SUBIR_ARCHIVOS_LABEL, type=["txt", "eml", "csv"], accept_multiple_files=True
    )
    if archivos:
        nuevos = list(AppState.get_messages())
        for archivo in archivos:
            nuevos.extend(split_messages(_leer_archivo_subido(archivo)))
        AppState.set_messages(nuevos)

    mensajes = AppState.get_messages()
    st.caption(t.PASO1_MENSAJES_DETECTADOS.format(n=len(mensajes)))
    if not mensajes:
        st.info(t.PASO1_SIN_MENSAJES)

    actualizados = list(mensajes)
    eliminar_idx: int | None = None
    for i, msg in enumerate(mensajes):
        with st.expander(t.PASO1_MENSAJE_EXPANDER.format(n=i + 1), expanded=False):
            actualizados[i] = st.text_area(
                f"mensaje-{i}", value=msg, key=f"msg_edit_{i}", label_visibility="collapsed"
            )
            if st.button(t.PASO1_ELIMINAR_MENSAJE_BOTON, key=f"msg_del_{i}"):
                eliminar_idx = i

    if eliminar_idx is not None:
        actualizados.pop(eliminar_idx)
        AppState.set_messages(actualizados)
    elif actualizados != mensajes:
        AppState.set_messages(actualizados)

    if st.button(t.PASO1_ANADIR_MENSAJE_BOTON):
        AppState.set_messages([*AppState.get_messages(), ""])


# --- Main page: step 2 --------------------------------------------------------


def _ejecutar_extraccion(settings: Settings, profile: CompanyProfile, textos: list[str]) -> None:
    mensajes: list[Mensaje] = build_messages(textos)
    mensajes_originales = {m.id: m.texto for m in mensajes}
    AppState.set_mensajes_originales(mensajes_originales)

    if AppState.get_demo_mode():
        provider: LLMProvider | None = MockProvider()
    else:
        provider = _build_provider(settings)

    if provider is None:
        st.error(t.PASO2_ERROR_SIN_CLAVE)
        return

    with st.status(t.PASO2_ESTADO_ENMASCARANDO, expanded=False) as status:
        if AppState.get_pii_masking():
            mensajes_enviar = [Mensaje(id=m.id, texto=mask_pii(m.texto)) for m in mensajes]
        else:
            mensajes_enviar = mensajes

        status.update(label=t.PASO2_ESTADO_LLAMANDO_IA)
        try:
            resultado = extract_messages(mensajes_enviar, provider, profile, settings)
        except Exception:
            status.update(label=t.PASO2_ERROR_GENERICO, state="error")
            st.error(t.PASO2_ERROR_GENERICO)
            return

        status.update(label=t.PASO2_ESTADO_VALIDANDO)
        rows = process_lines(resultado.lineas, profile)
        status.update(label=t.PASO2_ESTADO_LISTO, state="complete")

    AppState.set_result_rows(rows)
    AppState.set_result_sin_pedido(resultado.mensajes_sin_pedido)
    AppState.set_result_con_error(resultado.mensajes_con_error)
    AppState.set_run_stats(
        {"num_mensajes": len(mensajes), "num_llamadas_api": resultado.num_llamadas_api}
    )
    AppState.set_last_saved_lote_id(None)

    if resultado.mensajes_con_error:
        st.warning(t.PASO2_MENSAJES_FALLIDOS.format(n=len(resultado.mensajes_con_error)))


def _render_paso2(settings: Settings, profile: CompanyProfile) -> None:
    st.subheader(t.PASO2_TITULO)
    textos = [m for m in AppState.get_messages() if m.strip()]
    deshabilitado = not textos
    if st.button(t.PASO2_EXTRAER_BOTON, disabled=deshabilitado, type="primary"):
        _ejecutar_extraccion(settings, profile, textos)
    if deshabilitado:
        st.caption(t.PASO2_SIN_MENSAJES_AVISO)


# --- Main page: step 3 --------------------------------------------------------


def _render_paso3(settings: Settings, profile: CompanyProfile) -> None:
    run_stats = AppState.get_run_stats()
    if run_stats is None:
        return

    st.subheader(t.PASO3_TITULO)
    rows = AppState.get_result_rows()

    render_metrics(rows, run_stats.get("num_mensajes", 0), settings)
    if rows:
        render_avisos_badges(rows)

    tipos_disponibles = [t.PASO3_FILTRO_TIPO_TODOS, *sorted({r.tipo_producto.value for r in rows})]
    col_f1, col_f2 = st.columns([2, 1])
    with col_f1:
        filtro_actual = AppState.get_filter_tipo()
        indice = tipos_disponibles.index(filtro_actual) if filtro_actual in tipos_disponibles else 0
        filtro_tipo = st.selectbox(t.PASO3_FILTRO_TIPO_LABEL, tipos_disponibles, index=indice)
        AppState.set_filter_tipo(filtro_tipo)
    with col_f2:
        solo_avisos = st.checkbox(
            t.PASO3_FILTRO_SOLO_AVISOS_LABEL, value=AppState.get_filter_solo_avisos()
        )
        AppState.set_filter_solo_avisos(solo_avisos)

    filas = rows
    if filtro_tipo != t.PASO3_FILTRO_TIPO_TODOS:
        filas = [r for r in filas if r.tipo_producto.value == filtro_tipo]
    if solo_avisos:
        filas = [r for r in filas if r.avisos]

    editadas = render_editable_table(filas, profile, key="tabla_produccion")
    if filas:
        mapa = {(r.id_mensaje, r.num_linea): r for r in editadas}
        rows = [mapa.get((r.id_mensaje, r.num_linea), r) for r in rows]
        AppState.set_result_rows(rows)

    if rows:
        render_audit_panel(filas or rows, AppState.get_mensajes_originales())

    sin_pedido = AppState.get_result_sin_pedido()
    if sin_pedido:
        with st.expander(t.PASO3_MENSAJES_SIN_PEDIDO_EXPANDER.format(n=len(sin_pedido))):
            for m in sin_pedido:
                st.write(f"**{m.id_mensaje}** — {m.motivo}")

    con_error = AppState.get_result_con_error()
    if con_error:
        with st.expander(t.PASO3_MENSAJES_CON_ERROR_EXPANDER.format(n=len(con_error))):
            for m in con_error:
                st.write(f"**{m.id_mensaje}** — {m.motivo}")

    if not rows:
        return

    mensajes_para_exportar = (
        AppState.get_mensajes_originales() if AppState.get_save_raw_messages() else None
    )

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.download_button(
            t.PASO3_DESCARGAR_EXCEL_BOTON,
            data=export_to_excel_bytes(rows, profile, mensajes_para_exportar),
            file_name=generate_filename(),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    with col_b:
        st.download_button(
            t.PASO3_DESCARGAR_CSV_BOTON,
            data=export_to_csv_bytes(rows, profile),
            file_name=generate_csv_filename(),
            mime="text/csv",
            use_container_width=True,
        )
    with col_c:
        if st.button(t.PASO3_GUARDAR_HISTORIAL_BOTON, use_container_width=True):
            conn = get_connection(settings.database_file)
            try:
                lote_id = save_batch(conn, profile.nombre, rows, mensajes_para_exportar)
            finally:
                conn.close()
            AppState.set_last_saved_lote_id(lote_id)

    if AppState.get_last_saved_lote_id():
        st.success(t.PASO3_GUARDAR_HISTORIAL_OK)


def render_main_page(settings: Settings, profile: CompanyProfile) -> None:
    inject_css()
    render_hero()
    _render_paso1()
    st.divider()
    _render_paso2(settings, profile)
    st.divider()
    _render_paso3(settings, profile)


# --- History page --------------------------------------------------------------


def render_history_page(settings: Settings, profile: CompanyProfile) -> None:
    inject_css()
    st.subheader(f"📜 {t.HISTORIAL_TITULO}")

    conn = get_connection(settings.database_file)
    try:
        lotes = list_batches(conn)
        if not lotes:
            st.info(t.HISTORIAL_SIN_LOTES)
            return

        for lote in lotes:
            with st.container(border=True):
                cols = st.columns([3, 2, 1, 1, 1, 1])
                cols[0].write(f"**{lote.fecha[:16].replace('T', ' ')}**")
                cols[1].write(lote.perfil_nombre)
                cols[2].write(t.HISTORIAL_LINEAS_ETIQUETA.format(n=lote.num_lineas))
                if cols[3].button(t.HISTORIAL_VER_BOTON, key=f"ver_{lote.id}"):
                    st.session_state[f"mostrar_lote_{lote.id}"] = True
                if cols[4].button(t.HISTORIAL_DESCARGAR_BOTON, key=f"exp_{lote.id}"):
                    filas = get_batch_rows(conn, lote.id)
                    st.download_button(
                        t.PASO3_DESCARGAR_EXCEL_BOTON,
                        data=export_to_excel_bytes(filas, profile),
                        file_name=generate_filename(),
                        key=f"dl_{lote.id}",
                    )
                if cols[5].button(t.HISTORIAL_ELIMINAR_BOTON, key=f"del_{lote.id}"):
                    delete_batch(conn, lote.id)
                    st.rerun()

                if st.session_state.get(f"mostrar_lote_{lote.id}"):
                    filas = get_batch_rows(conn, lote.id)
                    mensajes = get_batch_messages(conn, lote.id)
                    st.dataframe(
                        [
                            {
                                t.TABLA_COLUMNAS["pedido"]: f.id_mensaje,
                                t.TABLA_COLUMNAS["producto"]: f.tipo_producto.value,
                                t.TABLA_COLUMNAS["ancho"]: f.ancho_mm,
                                t.TABLA_COLUMNAS["alto"]: f.alto_mm,
                                t.TABLA_COLUMNAS["cantidad"]: f.cantidad,
                            }
                            for f in filas
                        ],
                        use_container_width=True,
                    )
                    if mensajes:
                        st.caption(t.HISTORIAL_MENSAJES_GUARDADOS.format(n=len(mensajes)))

        st.divider()
        if st.button(t.HISTORIAL_ELIMINAR_TODO_BOTON):
            st.session_state["_confirmar_borrado_historial"] = True

        if st.session_state.get("_confirmar_borrado_historial"):
            st.warning(t.HISTORIAL_CONFIRMAR_BORRADO)
            col_si, col_no = st.columns(2)
            if col_si.button(t.HISTORIAL_CONFIRMAR_BOTON):
                delete_all_history(conn)
                st.session_state["_confirmar_borrado_historial"] = False
                st.rerun()
            if col_no.button(t.HISTORIAL_CANCELAR_BOTON):
                st.session_state["_confirmar_borrado_historial"] = False
    finally:
        conn.close()
