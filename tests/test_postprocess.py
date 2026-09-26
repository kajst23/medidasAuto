"""Tests for deterministic postprocessing (extraction/postprocess.py)."""

from __future__ import annotations

from medidasauto.domain.models import OrderLine, ProductType
from medidasauto.domain.profiles import CompanyProfile
from medidasauto.extraction.postprocess import (
    deduplicar_lineas,
    inferir_unidad,
    process_line,
    process_lines,
    unidad_a_mm,
)


def _line(**kwargs) -> OrderLine:
    base = dict(
        id_mensaje="M001",
        num_linea=1,
        tipo_producto=ProductType.TOLDO,
        cita_original="cita de prueba",
    )
    base.update(kwargs)
    return OrderLine(**base)


# --- unit conversion -------------------------------------------------------


def test_unidad_a_mm() -> None:
    assert unidad_a_mm(1, "m") == 1000
    assert unidad_a_mm(150, "cm") == 1500
    assert unidad_a_mm(1500, "mm") == 1500


def test_explicit_unit_is_respected(generic_profile: CompanyProfile) -> None:
    line = _line(ancho_valor=4.0, ancho_unidad="m", salida_valor=3.0, salida_unidad="m")
    row = process_line(line, generic_profile)
    assert row.ancho_mm == 4000
    assert row.salida_mm == 3000
    assert "unidad_ancho" not in row.campos_inferidos


def test_missing_unit_heuristic_meters(generic_profile: CompanyProfile) -> None:
    # 4 (< 10) with no unit for a toldo ancho -> assumed meters -> 4000mm.
    unidad, ambiguo = inferir_unidad(4, ProductType.TOLDO, "ancho", generic_profile)
    assert unidad == "m"
    assert ambiguo is False


def test_missing_unit_heuristic_cm(generic_profile: CompanyProfile) -> None:
    # 120 (10-400) for an estor ancho -> assumed centimeters.
    unidad, ambiguo = inferir_unidad(120, ProductType.ESTOR, "ancho", generic_profile)
    assert unidad == "cm"
    assert ambiguo is False


def test_missing_unit_heuristic_mm(generic_profile: CompanyProfile) -> None:
    unidad, ambiguo = inferir_unidad(1200, ProductType.MOSQUITERA, "ancho", generic_profile)
    assert unidad == "mm"
    assert ambiguo is False


def test_missing_unit_flagged_as_inferred(generic_profile: CompanyProfile) -> None:
    line = _line(ancho_valor=4.0, salida_valor=3.0)
    row = process_line(line, generic_profile)
    assert "unidad_ancho" in row.campos_inferidos
    assert "unidad_salida" in row.campos_inferidos
    assert any(a.nivel == "info" and a.campo == "ancho" for a in row.avisos)


# --- range checks ------------------------------------------------------


def test_out_of_range_produces_error(generic_profile: CompanyProfile) -> None:
    # 50 m ancho for a toldo is absurd -> should trip the range check as an error.
    line = _line(ancho_valor=50000.0, ancho_unidad="mm", salida_valor=3.0, salida_unidad="m")
    row = process_line(line, generic_profile)
    assert row.tiene_errores()
    assert any(a.campo == "ancho" and a.nivel == "error" for a in row.avisos)


def test_in_range_produces_no_error(generic_profile: CompanyProfile) -> None:
    line = _line(ancho_valor=4.0, ancho_unidad="m", salida_valor=3.0, salida_unidad="m")
    row = process_line(line, generic_profile)
    assert not row.tiene_errores()


# --- axis swap detection -------------------------------------------------


def test_axis_swap_suspicion_flagged(generic_profile: CompanyProfile) -> None:
    line = _line(
        tipo_producto=ProductType.MOSQUITERA,
        subtipo="corredera",
        ancho_valor=50.0,
        ancho_unidad="cm",
        alto_valor=140.0,
        alto_unidad="cm",
    )
    row = process_line(line, generic_profile)
    assert any("invertidos" in a.mensaje for a in row.avisos)
    # We only warn, never silently swap:
    assert row.ancho_mm == 500
    assert row.alto_mm == 1400


def test_no_swap_suspicion_when_proportions_normal(generic_profile: CompanyProfile) -> None:
    line = _line(
        tipo_producto=ProductType.ESTOR,
        ancho_valor=120.0,
        ancho_unidad="cm",
        alto_valor=150.0,
        alto_unidad="cm",
    )
    row = process_line(line, generic_profile)
    assert not any("invertidos" in a.mensaje for a in row.avisos)


# --- required fields -----------------------------------------------------


def test_missing_required_field_warns(generic_profile: CompanyProfile) -> None:
    line = _line(ancho_valor=4.0, ancho_unidad="m", salida_valor=3.0, salida_unidad="m")
    row = process_line(line, generic_profile)
    campos_con_aviso = {a.campo for a in row.avisos if a.nivel == "advertencia"}
    assert "color_tejido" in campos_con_aviso
    assert "lado_mando" in campos_con_aviso


def test_non_required_missing_field_is_silent(minimal_profile: CompanyProfile) -> None:
    line = _line(ancho_valor=4.0, ancho_unidad="m")
    row = process_line(line, minimal_profile)
    assert not any(a.nivel == "advertencia" and a.campo != "general" for a in row.avisos)


def test_unrequested_field_present_is_not_an_error(minimal_profile: CompanyProfile) -> None:
    """Data the customer volunteered, that nobody asked for, is kept, not flagged."""
    line = _line(
        tipo_producto=ProductType.MOSQUITERA,
        ancho_valor=100.0,
        ancho_unidad="cm",
        alto_valor=120.0,
        alto_unidad="cm",
    )
    row = process_line(line, minimal_profile)
    assert row.ancho_mm == 1000
    assert not row.tiene_errores()


# --- lado_mando / perspectiva ---------------------------------------------


def test_perspectiva_defaults_from_profile(generic_profile: CompanyProfile) -> None:
    line = _line(lado_mando="derecha")
    row = process_line(line, generic_profile)
    assert row.perspectiva_lado == generic_profile.convencion_lado
    assert "perspectiva_lado" in row.campos_inferidos


def test_perspectiva_kept_when_explicit(generic_profile: CompanyProfile) -> None:
    line = _line(lado_mando="derecha", perspectiva_lado="desde_fuera")
    row = process_line(line, generic_profile)
    assert row.perspectiva_lado == "desde_fuera"
    assert "perspectiva_lado" not in row.campos_inferidos


# --- colors ---------------------------------------------------------------


def test_color_canonicalized_but_original_kept(generic_profile: CompanyProfile) -> None:
    line = _line(color_tejido="GRIS ANTRACITA", color_estructura="RAL 9016")
    row = process_line(line, generic_profile)
    assert row.color_tejido == "gris antracita"
    assert row.color_tejido_original == "GRIS ANTRACITA"
    assert row.color_estructura == "RAL 9016"  # unknown -> left untouched
    assert row.color_estructura_original == "RAL 9016"


# --- deduplication ----------------------------------------------------


def test_dedup_merges_identical_variants() -> None:
    lineas = [
        _line(num_linea=1, cantidad=1, color_tejido="blanco"),
        _line(num_linea=2, cantidad=2, color_tejido="blanco"),
    ]
    result = deduplicar_lineas(lineas)
    assert len(result) == 1
    assert result[0].cantidad == 3


def test_dedup_keeps_distinct_variants() -> None:
    lineas = [
        _line(num_linea=1, cantidad=1, color_tejido="blanco"),
        _line(num_linea=2, cantidad=1, color_tejido="gris"),
    ]
    result = deduplicar_lineas(lineas)
    assert len(result) == 2


def test_dedup_does_not_cross_messages() -> None:
    lineas = [
        _line(id_mensaje="M001", num_linea=1, cantidad=1, color_tejido="blanco"),
        _line(id_mensaje="M002", num_linea=1, cantidad=1, color_tejido="blanco"),
    ]
    result = deduplicar_lineas(lineas)
    assert len(result) == 2


def test_process_lines_full_pipeline(generic_profile: CompanyProfile) -> None:
    lineas = [
        _line(num_linea=1, cantidad=1, color_tejido="blanco"),
        _line(num_linea=2, cantidad=1, color_tejido="blanco"),
    ]
    rows = process_lines(lineas, generic_profile)
    assert len(rows) == 1
    assert rows[0].cantidad == 2
