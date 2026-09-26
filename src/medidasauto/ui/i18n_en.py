"""All user-facing text, in English. No UI copy lives outside this file.

This is the visual layer only. It must never leak into the engine: the
Pydantic domain models, the Spanish system prompt sent to the LLM, the
Spanish glossary, and the Excel/CSV column headers all stay in Spanish on
purpose — those files are handed to Spanish-speaking clients. Only what
the operator sees on screen (buttons, navigation, labels, messages) is
English. Dict keys below that double as domain identifiers (product
types, profile field names) are also left as their Spanish business
values — only the *displayed* label is translated.
"""

from __future__ import annotations

APP_TITLE = "MedidasAuto · From messages to production"
APP_ICON = "📐"

# --- Sidebar -----------------------------------------------------------

SIDEBAR_SIN_PERFILES = "No profiles available in profiles/."

SIDEBAR_PERFIL_LABEL = "Company profile"
SIDEBAR_PERFIL_HELP = "Defines which fields are required for each product type."
SIDEBAR_CAMPOS_REQUERIDOS_EXPANDER = "Required fields"
SIDEBAR_GUARDAR_PERFIL_BOTON = "Save as new profile"
SIDEBAR_GUARDAR_PERFIL_NOMBRE = "New profile name"
SIDEBAR_GUARDAR_PERFIL_OK = "Profile saved."

SIDEBAR_MODO_AVANZADO_EXPANDER = "Advanced mode"
SIDEBAR_PROVEEDOR_LABEL = "AI provider"
SIDEBAR_MODELO_LABEL = "Model"
SIDEBAR_MODO_DEMO_LABEL = "Demo mode (no AI)"
SIDEBAR_MODO_DEMO_HELP = (
    "Uses a simplified extractor, with no connection or cost, to try the app "
    "without an API key. It is not as accurate as a real model."
)
SIDEBAR_ESTADO_CLAVE_OK = "API key configured"
SIDEBAR_ESTADO_CLAVE_FALTA = "No API key for this provider"

SIDEBAR_PRIVACIDAD_EXPANDER = "Privacy"
SIDEBAR_OCULTAR_DATOS_LABEL = "Hide personal data before sending to AI"
SIDEBAR_OCULTAR_DATOS_HELP = (
    "Masks phone numbers, emails and DNI/NIE in the text before sending it to the AI provider."
)
SIDEBAR_GUARDAR_MENSAJES_LABEL = "Save original messages in history"
SIDEBAR_GUARDAR_MENSAJES_HELP = (
    "By default only the results are saved. Turn this on if you also want to keep "
    "the original text of the customer's messages."
)
SIDEBAR_AVISO_PROVEEDOR_EXTERNO = "Message text is sent to an external AI provider for processing."

SIDEBAR_HISTORIAL_LINK = "📜 View history"
SIDEBAR_INICIO_LINK = "🏠 Home"

# --- Main page: step 1, paste messages ----------------------------------

PASO1_TITULO = "1. Paste messages"
PASO1_TEXTAREA_LABEL = "Paste your customers' messages here (one or several)"
PASO1_TEXTAREA_PLACEHOLDER = (
    "E.g.: Hola, quería 2 toldos de 3,5 por 2,5 en gris antracita con motor y una "
    "mosquitera corredera para la ventana del salón, 120 x 140, blanca. Mando a la derecha."
)
PASO1_SEPARAR_BOTON = "✂️ Split messages automatically"
PASO1_CARGAR_EJEMPLOS_BOTON = "📋 Load examples"
PASO1_SUBIR_ARCHIVOS_LABEL = "Or upload one or more files (.txt, .eml, .csv)"
PASO1_MENSAJES_DETECTADOS = "Messages detected: {n}"
PASO1_MENSAJE_EXPANDER = "Message {n}"
PASO1_ELIMINAR_MENSAJE_BOTON = "🗑️ Remove"
PASO1_ANADIR_MENSAJE_BOTON = "➕ Add another message"
PASO1_SIN_MENSAJES = "There are no messages yet. Paste text above or load the examples."

# --- Main page: step 2, process ------------------------------------------

PASO2_TITULO = "2. Process"
PASO2_EXTRAER_BOTON = "🚀 Extract orders"
PASO2_SIN_MENSAJES_AVISO = "Add at least one message before extracting orders."
PASO2_ESTADO_ENMASCARANDO = "Hiding personal data…"
PASO2_ESTADO_LLAMANDO_IA = "Querying the AI provider…"
PASO2_ESTADO_VALIDANDO = "Validating and normalizing the data…"
PASO2_ESTADO_LISTO = "Done."
PASO2_ERROR_SIN_CLAVE = (
    'No API key is configured for the selected provider. Turn on "Demo mode" to '
    "try it without a key, or set the key in the .env file."
)
PASO2_ERROR_GENERICO = (
    "The extraction could not be completed. Check your connection or try again in a few minutes."
)
PASO2_MENSAJES_FALLIDOS = "{n} message(s) could not be processed after several attempts."

# --- Main page: step 3, review and export --------------------------------

PASO3_TITULO = "3. Review and export"
PASO3_METRICA_MENSAJES = "Messages"
PASO3_METRICA_LINEAS = "Production lines"
PASO3_METRICA_UNIDADES = "Total units"
PASO3_METRICA_AVISOS = "Warnings"
PASO3_METRICA_TIEMPO_AHORRADO = "Estimated time saved"
PASO3_TIEMPO_AHORRADO_NOTA = "Estimate: {segundos} s per message processed manually."

PASO3_FILTRO_TIPO_LABEL = "Product type"
PASO3_FILTRO_TIPO_TODOS = "All"
PASO3_FILTRO_SOLO_AVISOS_LABEL = "Only with warnings"

PASO3_TABLA_SIN_DATOS = "No production lines match the filters."
PASO3_CITA_ORIGINAL_TITULO = "Original quote"
PASO3_CITA_ORIGINAL_VACIA = "Select a row from the table to see the original quote."
AUDIT_OPTION_LABEL = "{id} · line {n} · {tipo}"

PASO3_DESCARGAR_EXCEL_BOTON = "⬇️ Download production Excel"
PASO3_DESCARGAR_CSV_BOTON = "⬇️ Download CSV"
PASO3_GUARDAR_HISTORIAL_BOTON = "💾 Save to history"
PASO3_GUARDAR_HISTORIAL_OK = "Saved to history."

PASO3_MENSAJES_SIN_PEDIDO_EXPANDER = "Messages with no order detected ({n})"
PASO3_MENSAJES_CON_ERROR_EXPANDER = "Messages that could not be processed ({n})"

PASO3_ICONO_INFERIDO = "🔎"
PASO3_ICONO_ADVERTENCIA = "⚠️"
PASO3_ICONO_ERROR = "🛑"

# --- History page ----------------------------------------------------------

HISTORIAL_TITULO = "History"
HISTORIAL_SIN_LOTES = "You haven't saved any batch to history yet."
HISTORIAL_COLUMNA_FECHA = "Date"
HISTORIAL_COLUMNA_PERFIL = "Profile"
HISTORIAL_COLUMNA_LINEAS = "Lines"
HISTORIAL_LINEAS_ETIQUETA = "{n} lines"
HISTORIAL_MENSAJES_GUARDADOS = "{n} original message(s) saved."
HISTORIAL_VER_BOTON = "👁️ View"
HISTORIAL_DESCARGAR_BOTON = "⬇️ Export again"
HISTORIAL_ELIMINAR_BOTON = "🗑️ Delete"
HISTORIAL_ELIMINAR_TODO_BOTON = "🗑️ Clear entire history"
HISTORIAL_CONFIRMAR_BORRADO = (
    "Are you sure you want to clear the entire history? This action cannot be undone."
)
HISTORIAL_CONFIRMAR_BOTON = "Yes, delete everything"
HISTORIAL_CANCELAR_BOTON = "Cancel"

# --- Hero banner -------------------------------------------------------------

HERO_SUBTITLE = "Paste customer messages, review them, and download the production table."

# --- Editable review table + history preview table (internal column headers) -

# Keyed by the same stable, English identifier throughout the UI code, so the
# displayed header can be changed here without touching any lookup logic.
TABLA_COLUMNAS: dict[str, str] = {
    "pedido": "Order",
    "linea": "Line",
    "estado": "Status",
    "producto": "Product",
    "subtipo": "Subtype",
    "cantidad": "Qty.",
    "ancho": "Width (mm)",
    "alto": "Height (mm)",
    "salida": "Projection (mm)",
    "color_tejido": "Fabric color",
    "color_estructura": "Frame color",
    "accionamiento": "Operation",
    "lado": "Side",
    "instalacion": "Installation",
    "ubicacion": "Location",
    "observaciones": "Notes",
    "avisos": "Warnings",
}

# --- Product type labels ----------------------------------------------------
# Keys are the ProductType enum's own Spanish values (business identifiers,
# not display text) — only the label shown to the user is translated.

TIPO_PRODUCTO_LABELS = {
    "TOLDO": "Awning",
    "PERSIANA": "Roller shutter",
    "ESTOR": "Blind",
    "MOSQUITERA": "Mosquito screen",
    "OTRO": "Other",
}

# Keys are the CompanyProfile field identifiers (CampoRequerible, business
# identifiers used to look up requirements) — only the label is translated.

CAMPO_REQUERIBLE_LABELS = {
    "ancho": "Width",
    "alto": "Height",
    "salida": "Projection",
    "color_tejido": "Fabric color",
    "color_estructura": "Frame color",
    "accionamiento": "Operation",
    "lado_mando": "Control side",
    "subtipo": "Subtype",
    "instalacion": "Installation",
}
