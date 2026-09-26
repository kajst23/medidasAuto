"""All user-facing text, in Spanish (Castilian, business register). No UI copy lives outside this file."""

from __future__ import annotations

APP_TITLE = "MedidasAuto · De mensajes a producción"
APP_ICON = "📐"

# --- Sidebar -----------------------------------------------------------

SIDEBAR_PERFIL_LABEL = "Perfil de la empresa"
SIDEBAR_PERFIL_HELP = "Define qué campos son obligatorios para cada tipo de producto."
SIDEBAR_CAMPOS_REQUERIDOS_EXPANDER = "Campos requeridos"
SIDEBAR_GUARDAR_PERFIL_BOTON = "Guardar como perfil nuevo"
SIDEBAR_GUARDAR_PERFIL_NOMBRE = "Nombre del nuevo perfil"
SIDEBAR_GUARDAR_PERFIL_OK = "Perfil guardado."

SIDEBAR_MODO_AVANZADO_EXPANDER = "Modo avanzado"
SIDEBAR_PROVEEDOR_LABEL = "Proveedor de IA"
SIDEBAR_MODELO_LABEL = "Modelo"
SIDEBAR_MODO_DEMO_LABEL = "Modo demo (sin IA)"
SIDEBAR_MODO_DEMO_HELP = (
    "Usa un extractor simplificado, sin conexión ni coste, para probar la aplicación "
    "sin clave de API. No tiene la misma precisión que un modelo real."
)
SIDEBAR_ESTADO_CLAVE_OK = "Clave de API configurada"
SIDEBAR_ESTADO_CLAVE_FALTA = "Sin clave de API para este proveedor"

SIDEBAR_PRIVACIDAD_EXPANDER = "Privacidad"
SIDEBAR_OCULTAR_DATOS_LABEL = "Ocultar datos personales antes de enviar a la IA"
SIDEBAR_OCULTAR_DATOS_HELP = (
    "Enmascara teléfonos, correos y DNI/NIE del texto antes de enviarlo al proveedor de IA."
)
SIDEBAR_GUARDAR_MENSAJES_LABEL = "Guardar mensajes originales en el historial"
SIDEBAR_GUARDAR_MENSAJES_HELP = (
    "Por defecto solo se guardan los resultados. Actívelo si también quiere conservar "
    "el texto original de los mensajes del cliente."
)
SIDEBAR_AVISO_PROVEEDOR_EXTERNO = (
    "El texto de los mensajes se envía a un proveedor de inteligencia artificial externo "
    "para su procesamiento."
)

SIDEBAR_HISTORIAL_LINK = "📜 Ver historial"
SIDEBAR_INICIO_LINK = "🏠 Inicio"

# --- Main page: step 1, paste messages ----------------------------------

PASO1_TITULO = "1. Pegar mensajes"
PASO1_TEXTAREA_LABEL = "Pega aquí los mensajes de tus clientes (uno o varios)"
PASO1_TEXTAREA_PLACEHOLDER = (
    "Ej: Hola, quería 2 toldos de 3,5 por 2,5 en gris antracita con motor y una "
    "mosquitera corredera para la ventana del salón, 120 x 140, blanca. Mando a la derecha."
)
PASO1_SEPARAR_BOTON = "✂️ Separar mensajes automáticamente"
PASO1_CARGAR_EJEMPLOS_BOTON = "📋 Cargar ejemplos"
PASO1_SUBIR_ARCHIVOS_LABEL = "O suba uno o varios archivos (.txt, .eml, .csv)"
PASO1_MENSAJES_DETECTADOS = "Mensajes detectados: {n}"
PASO1_MENSAJE_EXPANDER = "Mensaje {n}"
PASO1_ELIMINAR_MENSAJE_BOTON = "🗑️ Eliminar"
PASO1_ANADIR_MENSAJE_BOTON = "➕ Añadir otro mensaje"
PASO1_SIN_MENSAJES = "Todavía no hay mensajes. Pegue texto arriba o cargue los ejemplos."

# --- Main page: step 2, process ------------------------------------------

PASO2_TITULO = "2. Procesar"
PASO2_EXTRAER_BOTON = "🚀 Extraer pedidos"
PASO2_SIN_MENSAJES_AVISO = "Añada al menos un mensaje antes de extraer los pedidos."
PASO2_ESTADO_ENMASCARANDO = "Ocultando datos personales…"
PASO2_ESTADO_LLAMANDO_IA = "Consultando al proveedor de IA…"
PASO2_ESTADO_VALIDANDO = "Validando y normalizando los datos…"
PASO2_ESTADO_LISTO = "Listo."
PASO2_ERROR_SIN_CLAVE = (
    "No hay una clave de API configurada para el proveedor seleccionado. Active el "
    "«Modo demo» para probar sin clave, o configure la clave en el archivo .env."
)
PASO2_ERROR_GENERICO = (
    "No se ha podido completar la extracción. Revise su conexión o inténtelo de nuevo "
    "en unos minutos."
)
PASO2_MENSAJES_FALLIDOS = "{n} mensaje(s) no se pudieron procesar tras varios intentos."

# --- Main page: step 3, review and export --------------------------------

PASO3_TITULO = "3. Revisar y exportar"
PASO3_METRICA_MENSAJES = "Mensajes"
PASO3_METRICA_LINEAS = "Líneas de producción"
PASO3_METRICA_UNIDADES = "Unidades totales"
PASO3_METRICA_AVISOS = "Avisos"
PASO3_METRICA_TIEMPO_AHORRADO = "Tiempo estimado ahorrado"
PASO3_TIEMPO_AHORRADO_NOTA = "Estimación: {segundos} s por mensaje procesado manualmente."

PASO3_FILTRO_TIPO_LABEL = "Tipo de producto"
PASO3_FILTRO_TIPO_TODOS = "Todos"
PASO3_FILTRO_SOLO_AVISOS_LABEL = "Solo con avisos"

PASO3_TABLA_SIN_DATOS = "No hay líneas de producción que coincidan con los filtros."
PASO3_CITA_ORIGINAL_TITULO = "Cita original"
PASO3_CITA_ORIGINAL_VACIA = "Seleccione una fila de la tabla para ver la cita original."

PASO3_DESCARGAR_EXCEL_BOTON = "⬇️ Descargar Excel de producción"
PASO3_DESCARGAR_CSV_BOTON = "⬇️ Descargar CSV"
PASO3_GUARDAR_HISTORIAL_BOTON = "💾 Guardar en historial"
PASO3_GUARDAR_HISTORIAL_OK = "Guardado en el historial."

PASO3_MENSAJES_SIN_PEDIDO_EXPANDER = "Mensajes sin pedido detectado ({n})"
PASO3_MENSAJES_CON_ERROR_EXPANDER = "Mensajes que no se pudieron procesar ({n})"

PASO3_ICONO_INFERIDO = "🔎"
PASO3_ICONO_ADVERTENCIA = "⚠️"
PASO3_ICONO_ERROR = "🛑"

# --- History page ----------------------------------------------------------

HISTORIAL_TITULO = "Historial"
HISTORIAL_SIN_LOTES = "Todavía no ha guardado ningún lote en el historial."
HISTORIAL_COLUMNA_FECHA = "Fecha"
HISTORIAL_COLUMNA_PERFIL = "Perfil"
HISTORIAL_COLUMNA_LINEAS = "Líneas"
HISTORIAL_VER_BOTON = "👁️ Ver"
HISTORIAL_DESCARGAR_BOTON = "⬇️ Exportar de nuevo"
HISTORIAL_ELIMINAR_BOTON = "🗑️ Eliminar"
HISTORIAL_ELIMINAR_TODO_BOTON = "🗑️ Borrar todo el historial"
HISTORIAL_CONFIRMAR_BORRADO = (
    "¿Seguro que quiere borrar todo el historial? Esta acción no se puede deshacer."
)
HISTORIAL_CONFIRMAR_BOTON = "Sí, borrar todo"
HISTORIAL_CANCELAR_BOTON = "Cancelar"

# --- Product type labels ----------------------------------------------------

TIPO_PRODUCTO_LABELS = {
    "TOLDO": "Toldo",
    "PERSIANA": "Persiana",
    "ESTOR": "Estor",
    "MOSQUITERA": "Mosquitera",
    "OTRO": "Otro",
}

CAMPO_REQUERIBLE_LABELS = {
    "ancho": "Ancho",
    "alto": "Alto",
    "salida": "Salida",
    "color_tejido": "Color del tejido",
    "color_estructura": "Color de la estructura",
    "accionamiento": "Accionamiento",
    "lado_mando": "Lado del mando",
    "subtipo": "Subtipo",
    "instalacion": "Instalación",
}
