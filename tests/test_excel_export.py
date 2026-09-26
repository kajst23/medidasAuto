"""Tests for the Excel/CSV export (export/excel.py, export/csv.py)."""

from __future__ import annotations

from io import BytesIO

from openpyxl import load_workbook

from medidasauto.domain.models import OrderLine, ProductType
from medidasauto.domain.profiles import CompanyProfile
from medidasauto.export.csv import export_to_csv_bytes
from medidasauto.export.excel import export_to_excel_bytes, generate_filename
from medidasauto.extraction.postprocess import process_line


def _row(profile: CompanyProfile, **kwargs):
    base = dict(
        id_mensaje="M001",
        num_linea=1,
        tipo_producto=ProductType.TOLDO,
        cita_original="cita",
        ancho_valor=4.0,
        ancho_unidad="m",
        salida_valor=3.0,
        salida_unidad="m",
        color_tejido="gris",
        color_estructura="blanco",
        accionamiento="motor",
        lado_mando="derecha",
    )
    base.update(kwargs)
    line = OrderLine(**base)
    return process_line(line, profile)


def test_generate_filename_format() -> None:
    from datetime import UTC, datetime

    name = generate_filename(datetime(2025, 3, 7, 14, 5, tzinfo=UTC))
    assert name == "pedidos_2025-03-07_1405.xlsx"


def test_excel_opens_and_has_expected_sheets(generic_profile: CompanyProfile) -> None:
    rows = [_row(generic_profile)]
    data = export_to_excel_bytes(rows, generic_profile)
    wb = load_workbook(BytesIO(data))
    assert wb.sheetnames == ["Producción", "Avisos", "Resumen"]


def test_excel_header_matches_profile_columns(generic_profile: CompanyProfile) -> None:
    rows = [_row(generic_profile)]
    data = export_to_excel_bytes(rows, generic_profile)
    wb = load_workbook(BytesIO(data))
    ws = wb["Producción"]
    header = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]
    assert header == generic_profile.columnas_excel


def test_missing_required_field_shows_falta(generic_profile: CompanyProfile) -> None:
    rows = [_row(generic_profile, color_tejido=None)]
    data = export_to_excel_bytes(rows, generic_profile)
    wb = load_workbook(BytesIO(data))
    ws = wb["Producción"]
    header = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]
    idx_tejido = header.index("Tejido/Color") + 1
    valor = ws.cell(row=2, column=idx_tejido).value
    assert valor == "FALTA"


def test_avisos_sheet_lists_warnings(generic_profile: CompanyProfile) -> None:
    rows = [_row(generic_profile, color_tejido=None)]
    data = export_to_excel_bytes(rows, generic_profile)
    wb = load_workbook(BytesIO(data))
    ws = wb["Avisos"]
    mensajes = [row[5].value for row in ws.iter_rows(min_row=2)]
    assert any("color del tejido" in (m or "") for m in mensajes)


def test_resumen_sheet_has_totals(generic_profile: CompanyProfile) -> None:
    rows = [_row(generic_profile, cantidad=2), _row(generic_profile, cantidad=3)]
    data = export_to_excel_bytes(rows, generic_profile)
    wb = load_workbook(BytesIO(data))
    ws = wb["Resumen"]
    valores = [cell.value for row in ws.iter_rows() for cell in row]
    assert "TOLDO" in valores
    assert 5 in valores  # 2 + 3 units total


def test_mensajes_sheet_only_when_consented(generic_profile: CompanyProfile) -> None:
    rows = [_row(generic_profile)]
    sin_mensajes = export_to_excel_bytes(rows, generic_profile)
    assert "Mensajes" not in load_workbook(BytesIO(sin_mensajes)).sheetnames

    con_mensajes = export_to_excel_bytes(rows, generic_profile, {"M001": "texto original"})
    wb = load_workbook(BytesIO(con_mensajes))
    assert "Mensajes" in wb.sheetnames
    assert wb["Mensajes"]["A2"].value == "M001"
    assert wb["Mensajes"]["B2"].value == "texto original"


def test_csv_export_has_header_and_row(generic_profile: CompanyProfile) -> None:
    rows = [_row(generic_profile)]
    data = export_to_csv_bytes(rows, generic_profile)
    text = data.decode("utf-8-sig")
    lines = text.strip().splitlines()
    assert lines[0].split(",") == generic_profile.columnas_excel
    assert len(lines) == 2


def test_error_row_has_no_crash(generic_profile: CompanyProfile) -> None:
    """A row with an out-of-range error still exports without crashing."""
    rows = [_row(generic_profile, ancho_valor=50000.0, ancho_unidad="mm")]
    data = export_to_excel_bytes(rows, generic_profile)
    wb = load_workbook(BytesIO(data))
    assert wb["Producción"].max_row == 2
