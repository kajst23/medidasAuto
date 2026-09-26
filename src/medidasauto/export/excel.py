"""Builds the production Excel workbook: what the workshop floor prints.

Four sheets: "Producción" (one row per line, colored by warning severity,
required-but-missing fields marked "FALTA"), "Avisos" (every warning with
its source quote), "Resumen" (totals per product type and color), and
"Mensajes" (only included when the user consented to storing raw message
text — see ``pii.py`` / the history/privacy settings in the UI).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from medidasauto.domain.models import ProductionRow
from medidasauto.domain.profiles import CompanyProfile
from medidasauto.extraction.postprocess import campo_valor

_COLOR_HEADER_BG = "1B3B5F"
_COLOR_HEADER_FONT = "FFFFFF"
_COLOR_ADVERTENCIA = "FFF3CD"
_COLOR_ERROR = "F8D7DA"
_COLOR_FALTA = "FFEB3B"

_FILL_HEADER = PatternFill(
    start_color=_COLOR_HEADER_BG, end_color=_COLOR_HEADER_BG, fill_type="solid"
)
_FONT_HEADER = Font(bold=True, color=_COLOR_HEADER_FONT)
_FILL_ADVERTENCIA = PatternFill(
    start_color=_COLOR_ADVERTENCIA, end_color=_COLOR_ADVERTENCIA, fill_type="solid"
)
_FILL_ERROR = PatternFill(start_color=_COLOR_ERROR, end_color=_COLOR_ERROR, fill_type="solid")
_FILL_FALTA = PatternFill(start_color=_COLOR_FALTA, end_color=_COLOR_FALTA, fill_type="solid")
_WRAP_LEFT_TOP = Alignment(wrap_text=True, vertical="top")

# Column label -> (cell value getter, is this a "required field" column, and
# if so which profile field name it corresponds to for the FALTA check).
_COLUMN_GETTERS: dict[str, Callable[[ProductionRow], object]] = {
    "Pedido": lambda r: r.id_mensaje,
    "Línea": lambda r: r.num_linea,
    "Producto": lambda r: r.tipo_producto.value,
    "Tipo": lambda r: r.subtipo or "",
    "Subtipo": lambda r: r.subtipo or "",
    "Cant.": lambda r: r.cantidad,
    "Ancho (mm)": lambda r: r.ancho_mm,
    "Alto (mm)": lambda r: r.alto_mm,
    "Salida (mm)": lambda r: r.salida_mm,
    "Tejido/Color": lambda r: r.color_tejido or "",
    "Estructura/Color": lambda r: r.color_estructura or "",
    "Accionamiento": lambda r: r.accionamiento or "",
    "Lado": lambda r: r.lado_mando or "",
    "Instalación": lambda r: r.instalacion or "",
    "Extras": lambda r: ", ".join(r.extras),
    "Observaciones": lambda r: r.observaciones or "",
    "Avisos": lambda r: "; ".join(a.mensaje for a in r.avisos),
}

# Column label -> profile field name (see domain.profiles.CampoRequerible),
# only for columns that can be "required" and therefore marked FALTA.
_COLUMN_TO_CAMPO: dict[str, str] = {
    "Tipo": "subtipo",
    "Subtipo": "subtipo",
    "Ancho (mm)": "ancho",
    "Alto (mm)": "alto",
    "Salida (mm)": "salida",
    "Tejido/Color": "color_tejido",
    "Estructura/Color": "color_estructura",
    "Accionamiento": "accionamiento",
    "Lado": "lado_mando",
    "Instalación": "instalacion",
}

_ANCHOS_COLUMNA: dict[str, int] = {
    "Pedido": 14,
    "Línea": 7,
    "Producto": 12,
    "Tipo": 16,
    "Subtipo": 16,
    "Cant.": 7,
    "Ancho (mm)": 11,
    "Alto (mm)": 11,
    "Salida (mm)": 11,
    "Tejido/Color": 18,
    "Estructura/Color": 18,
    "Accionamiento": 14,
    "Lado": 10,
    "Instalación": 16,
    "Extras": 22,
    "Observaciones": 30,
    "Avisos": 40,
}

_COLUMNAS_LARGAS = {"Extras", "Observaciones", "Avisos"}


def generate_filename(now: datetime | None = None) -> str:
    """Production Excel filename: pedidos_YYYY-MM-DD_HHMM.xlsx."""
    momento = now or datetime.now(UTC)
    return f"pedidos_{momento:%Y-%m-%d_%H%M}.xlsx"


def production_rows_to_table(
    rows: list[ProductionRow], profile: CompanyProfile
) -> list[dict[str, object]]:
    """Flatten ProductionRows into plain dicts keyed by the profile's Excel columns.

    Shared by the Excel "Producción" sheet and the CSV export so both stay
    in sync with the profile's column configuration.
    """
    columnas = profile.columnas_excel
    tabla = []
    for row in rows:
        fila = {}
        for columna in columnas:
            getter = _COLUMN_GETTERS.get(columna)
            fila[columna] = getter(row) if getter else ""
        tabla.append(fila)
    return tabla


def _severidad_fila(row: ProductionRow) -> PatternFill | None:
    if row.tiene_errores():
        return _FILL_ERROR
    if row.tiene_advertencias():
        return _FILL_ADVERTENCIA
    return None


def _escribir_hoja_produccion(
    ws: Worksheet, rows: list[ProductionRow], profile: CompanyProfile
) -> None:
    columnas = profile.columnas_excel
    ws.append(columnas)
    for col_idx, _ in enumerate(columnas, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = _FONT_HEADER
        cell.fill = _FILL_HEADER

    for row in rows:
        campos_requeridos = set(profile.campos_requeridos(row.tipo_producto))
        valores = []
        for columna in columnas:
            getter = _COLUMN_GETTERS.get(columna)
            valores.append(getter(row) if getter else "")
        ws.append(valores)
        excel_row_idx = ws.max_row

        fill_fila = _severidad_fila(row)
        for col_idx, columna in enumerate(columnas, start=1):
            cell = ws.cell(row=excel_row_idx, column=col_idx)
            if columna in _COLUMNAS_LARGAS:
                cell.alignment = _WRAP_LEFT_TOP

            campo = _COLUMN_TO_CAMPO.get(columna)
            if campo is not None and campo in campos_requeridos and not campo_valor(row, campo):
                cell.value = "FALTA"
                cell.fill = _FILL_FALTA
                cell.font = Font(bold=True)
            elif fill_fila is not None:
                cell.fill = fill_fila

    for col_idx, columna in enumerate(columnas, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = _ANCHOS_COLUMNA.get(columna, 14)

    if rows:
        ws.auto_filter.ref = f"A1:{get_column_letter(len(columnas))}{ws.max_row}"
    ws.freeze_panes = "A2"

    ws.print_title_rows = "1:1"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def _escribir_hoja_avisos(ws: Worksheet, rows: list[ProductionRow]) -> None:
    encabezados = ["Pedido", "Línea", "Producto", "Nivel", "Campo", "Mensaje", "Cita original"]
    ws.append(encabezados)
    for col_idx in range(1, len(encabezados) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = _FONT_HEADER
        cell.fill = _FILL_HEADER

    for row in rows:
        for aviso in row.avisos:
            ws.append(
                [
                    row.id_mensaje,
                    row.num_linea,
                    row.tipo_producto.value,
                    aviso.nivel,
                    aviso.campo,
                    aviso.mensaje,
                    row.cita_original,
                ]
            )

    anchos = [14, 7, 12, 12, 16, 45, 45]
    for col_idx, ancho in enumerate(anchos, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = ancho
    ws.freeze_panes = "A2"
    if ws.max_row > 1:
        ws.auto_filter.ref = f"A1:{get_column_letter(len(encabezados))}{ws.max_row}"


def _escribir_hoja_resumen(ws: Worksheet, rows: list[ProductionRow]) -> None:
    por_tipo: Counter[str] = Counter()
    lineas_por_tipo: Counter[str] = Counter()
    por_color: Counter[str] = Counter()

    for row in rows:
        por_tipo[row.tipo_producto.value] += row.cantidad
        lineas_por_tipo[row.tipo_producto.value] += 1
        if row.color_tejido:
            por_color[row.color_tejido] += row.cantidad

    ws.append(["Resumen por tipo de producto"])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append(["Producto", "Unidades", "Líneas"])
    for col_idx in range(1, 4):
        ws.cell(row=2, column=col_idx).font = _FONT_HEADER
        ws.cell(row=2, column=col_idx).fill = _FILL_HEADER
    for tipo, cantidad in sorted(por_tipo.items()):
        ws.append([tipo, cantidad, lineas_por_tipo[tipo]])

    fila_color_inicio = ws.max_row + 2
    ws.cell(row=fila_color_inicio, column=1, value="Resumen por color de tejido").font = Font(
        bold=True, size=13
    )
    fila_header_color = fila_color_inicio + 1
    ws.cell(row=fila_header_color, column=1, value="Color")
    ws.cell(row=fila_header_color, column=2, value="Unidades")
    for col_idx in (1, 2):
        ws.cell(row=fila_header_color, column=col_idx).font = _FONT_HEADER
        ws.cell(row=fila_header_color, column=col_idx).fill = _FILL_HEADER
    for color, cantidad in sorted(por_color.items(), key=lambda kv: -kv[1]):
        ws.append([color, cantidad])

    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 10


def _escribir_hoja_mensajes(ws: Worksheet, mensajes_originales: dict[str, str]) -> None:
    ws.append(["ID mensaje", "Texto original"])
    for col_idx in (1, 2):
        ws.cell(row=1, column=col_idx).font = _FONT_HEADER
        ws.cell(row=1, column=col_idx).fill = _FILL_HEADER
    for id_mensaje, texto in mensajes_originales.items():
        ws.append([id_mensaje, texto])
        ws.cell(row=ws.max_row, column=2).alignment = _WRAP_LEFT_TOP
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 80
    ws.freeze_panes = "A2"


def build_workbook(
    rows: list[ProductionRow],
    profile: CompanyProfile,
    mensajes_originales: dict[str, str] | None = None,
) -> Workbook:
    """Build the full production workbook in memory."""
    wb = Workbook()
    ws_produccion = wb.active
    ws_produccion.title = "Producción"
    _escribir_hoja_produccion(ws_produccion, rows, profile)

    ws_avisos = wb.create_sheet("Avisos")
    _escribir_hoja_avisos(ws_avisos, rows)

    ws_resumen = wb.create_sheet("Resumen")
    _escribir_hoja_resumen(ws_resumen, rows)

    if mensajes_originales:
        ws_mensajes = wb.create_sheet("Mensajes")
        _escribir_hoja_mensajes(ws_mensajes, mensajes_originales)

    return wb


def export_to_excel_bytes(
    rows: list[ProductionRow],
    profile: CompanyProfile,
    mensajes_originales: dict[str, str] | None = None,
) -> bytes:
    """Build the production workbook and return it as .xlsx bytes."""
    wb = build_workbook(rows, profile, mensajes_originales)
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
