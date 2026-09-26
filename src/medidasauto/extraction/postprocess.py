"""Deterministic postprocessing: turns raw ``OrderLine``s into review-ready ``ProductionRow``s.

Everything here is plain Python, not the LLM — unit conversion, range
sanity checks, required-field checks and color canonicalization must be
100% reproducible and testable without ever calling an API. See section
5.3 of the product spec for the full rule set this module implements.
"""

from __future__ import annotations

from collections.abc import Callable

from medidasauto.domain.glossary_es import canonicalize_color
from medidasauto.domain.models import (
    Aviso,
    OrderLine,
    ProductionRow,
    ProductType,
    Unidad,
)
from medidasauto.domain.profiles import CompanyProfile

# Heuristic thresholds (in the customer's raw number, unit-less) used when no
# unit was given at all. Chosen so that typical window/awning dimensions land
# in the right bucket: nobody orders a 9 mm toldo or a 500 m estor.
_HEURISTICA_METROS_MAX = 10
_HEURISTICA_CM_MAX = 400

_UNIDAD_A_MM: dict[Unidad, int] = {"mm": 1, "cm": 10, "m": 1000}
_TODAS_LAS_UNIDADES: tuple[Unidad, ...] = ("mm", "cm", "m")

# If alto is this many times larger than ancho (or vice versa for products
# that are typically wider than tall), the two are probably swapped.
_RATIO_SOSPECHA_EJES = 1.8

_ETIQUETA_CAMPO_ES: dict[str, str] = {
    "ancho": "el ancho",
    "alto": "el alto",
    "salida": "la salida",
    "color_tejido": "el color del tejido",
    "color_estructura": "el color de la estructura",
    "accionamiento": "el accionamiento",
    "lado_mando": "el lado del mando",
    "subtipo": "el subtipo de producto",
    "instalacion": "el tipo de instalación",
}


def _fmt(valor: float) -> str:
    """Format a float without a trailing '.0' for a cleaner user-facing message."""
    if valor == int(valor):
        return str(int(valor))
    return f"{valor:g}"


def unidad_a_mm(valor: float, unidad: Unidad) -> int:
    """Convert a value + unit to whole millimeters."""
    return round(valor * _UNIDAD_A_MM[unidad])


def inferir_unidad(
    valor: float,
    tipo: ProductType,
    campo: str,
    profile: CompanyProfile,
) -> tuple[Unidad, bool]:
    """Guess the unit for a number the customer gave without one.

    Base heuristic: < 10 -> meters, 10-400 -> centimeters, > 400 -> millimeters.
    If the profile defines a sensible range for this field and the base guess
    falls outside it, try the other units and switch to the one that fits.
    Returns ``(unidad, ambiguo)`` — ``ambiguo`` is True when more than one
    unit would plausibly fit (a genuine tie the user should double-check).
    """
    if valor < _HEURISTICA_METROS_MAX:
        base: Unidad = "m"
    elif valor <= _HEURISTICA_CM_MAX:
        base = "cm"
    else:
        base = "mm"

    rango = profile.rango_mm(tipo, campo)
    if rango is None:
        return base, False

    minimo, maximo = rango
    if minimo <= unidad_a_mm(valor, base) <= maximo:
        return base, False

    candidatos_validos: list[Unidad] = [
        unidad for unidad in _TODAS_LAS_UNIDADES if minimo <= unidad_a_mm(valor, unidad) <= maximo
    ]
    if len(candidatos_validos) == 1:
        return candidatos_validos[0], False
    if len(candidatos_validos) > 1:
        return base, True
    return base, False


def _sugerencia_rango(valor_mm: int, valor_crudo: float, unidad_usada: Unidad) -> str:
    """Build a human-readable suggestion for an out-of-range measurement."""
    otra_unidad: Unidad = "mm" if unidad_usada != "mm" else "cm"
    return f"¿Serán {_fmt(valor_crudo)} {unidad_usada} o {valor_mm} {otra_unidad}?"


def _resolver_medida(
    valor: float | None,
    unidad: Unidad | None,
    campo: str,
    tipo: ProductType,
    profile: CompanyProfile,
    campos_inferidos: list[str],
    avisos: list[Aviso],
) -> int | None:
    """Resolve one dimension (ancho/alto/salida) to millimeters, flagging assumptions."""
    if valor is None:
        return None

    unidad_final = unidad
    if unidad_final is None:
        unidad_final, ambiguo = inferir_unidad(valor, tipo, campo, profile)
        campos_inferidos.append(f"unidad_{campo}")
        if ambiguo:
            avisos.append(
                Aviso(
                    nivel="advertencia",
                    campo=campo,
                    mensaje=(
                        f"Unidad ambigua para {_ETIQUETA_CAMPO_ES.get(campo, campo)} "
                        f"({_fmt(valor)}); se asumió {unidad_final}."
                    ),
                )
            )
        else:
            avisos.append(
                Aviso(
                    nivel="info",
                    campo=campo,
                    mensaje=(
                        f"Se asumió la unidad '{unidad_final}' para "
                        f"{_ETIQUETA_CAMPO_ES.get(campo, campo)} (no especificada)."
                    ),
                )
            )

    valor_mm = unidad_a_mm(valor, unidad_final)

    rango = profile.rango_mm(tipo, campo)
    if rango is not None and not (rango[0] <= valor_mm <= rango[1]):
        avisos.append(
            Aviso(
                nivel="error",
                campo=campo,
                mensaje=(
                    f"Medida sospechosa en {_ETIQUETA_CAMPO_ES.get(campo, campo)}: "
                    f"{valor_mm} mm está fuera del rango habitual "
                    f"({rango[0]}-{rango[1]} mm). "
                    + _sugerencia_rango(valor_mm, valor, unidad_final)
                ),
            )
        )

    return valor_mm


def _detectar_ejes_invertidos(
    tipo: ProductType, ancho_mm: int | None, alto_mm: int | None, avisos: list[Aviso]
) -> None:
    """Flag a likely ancho/alto swap without ever swapping the values ourselves."""
    if ancho_mm is None or alto_mm is None or ancho_mm == 0 or alto_mm == 0:
        return
    if alto_mm > ancho_mm * _RATIO_SOSPECHA_EJES:
        avisos.append(
            Aviso(
                nivel="advertencia",
                campo="ancho",
                mensaje=(
                    f"El alto ({alto_mm} mm) es mucho mayor que el ancho ({ancho_mm} mm); "
                    "verifique que no estén invertidos."
                ),
            )
        )


_CAMPO_GETTERS: dict[str, Callable[[ProductionRow], object]] = {
    "ancho": lambda r: r.ancho_mm,
    "alto": lambda r: r.alto_mm,
    "salida": lambda r: r.salida_mm,
    "color_tejido": lambda r: r.color_tejido,
    "color_estructura": lambda r: r.color_estructura,
    "accionamiento": lambda r: r.accionamiento,
    "lado_mando": lambda r: r.lado_mando,
    "subtipo": lambda r: r.subtipo,
    "instalacion": lambda r: r.instalacion,
}


def campo_valor(row: ProductionRow, campo: str) -> object | None:
    """Read a ProductionRow's value for a profile field name (e.g. "ancho" -> ancho_mm).

    Used by the Excel export to know which cells to mark "FALTA" for a
    required-but-missing field, without duplicating the field-name mapping.
    """
    getter = _CAMPO_GETTERS.get(campo)
    return getter(row) if getter else None


def _campo_presente(row_parcial: dict, campo: str) -> bool:
    valores = {
        "ancho": row_parcial.get("ancho_mm"),
        "alto": row_parcial.get("alto_mm"),
        "salida": row_parcial.get("salida_mm"),
        "color_tejido": row_parcial.get("color_tejido"),
        "color_estructura": row_parcial.get("color_estructura"),
        "accionamiento": row_parcial.get("accionamiento"),
        "lado_mando": row_parcial.get("lado_mando"),
        "subtipo": row_parcial.get("subtipo"),
        "instalacion": row_parcial.get("instalacion"),
    }
    return valores.get(campo) is not None


def _verificar_campos_requeridos(
    tipo: ProductType, row_parcial: dict, profile: CompanyProfile, avisos: list[Aviso]
) -> None:
    for campo in profile.campos_requeridos(tipo):
        if campo in profile.opcionales_ignorar:
            continue
        if not _campo_presente(row_parcial, campo):
            etiqueta = _ETIQUETA_CAMPO_ES.get(campo, campo)
            avisos.append(Aviso(nivel="advertencia", campo=campo, mensaje=f"Falta {etiqueta}."))


_DEDUP_IGNORED_FIELDS = frozenset(
    {"num_linea", "cantidad", "cita_original", "campos_inferidos", "avisos_modelo"}
)


def _clave_dedup(line: OrderLine) -> tuple:
    data = line.model_dump()
    return tuple(
        sorted((k, _to_hashable(v)) for k, v in data.items() if k not in _DEDUP_IGNORED_FIELDS)
    )


def _to_hashable(value: object) -> object:
    if isinstance(value, list):
        return tuple(value)
    return value


def deduplicar_lineas(lineas: list[OrderLine]) -> list[OrderLine]:
    """Merge identical variants from the same message, summing their quantities.

    Two lines only merge when every field matches except quantity/line
    number/quote/warnings — a genuine repeated order, not two similar
    but distinct products.
    """
    merged: dict[tuple, OrderLine] = {}
    order: list[tuple] = []
    for line in lineas:
        key = (line.id_mensaje, _clave_dedup(line))
        if key in merged:
            existing = merged[key]
            combined_avisos = list(dict.fromkeys(existing.avisos_modelo + line.avisos_modelo))
            merged[key] = existing.model_copy(
                update={
                    "cantidad": existing.cantidad + line.cantidad,
                    "avisos_modelo": combined_avisos,
                }
            )
        else:
            merged[key] = line
            order.append(key)
    return [merged[key] for key in order]


def process_line(line: OrderLine, profile: CompanyProfile) -> ProductionRow:
    """Apply deterministic normalization + validation to one extracted line."""
    campos_inferidos = list(line.campos_inferidos)
    avisos: list[Aviso] = [
        Aviso(nivel="advertencia", campo="general", mensaje=texto) for texto in line.avisos_modelo
    ]

    ancho_mm = _resolver_medida(
        line.ancho_valor,
        line.ancho_unidad,
        "ancho",
        line.tipo_producto,
        profile,
        campos_inferidos,
        avisos,
    )
    alto_mm = _resolver_medida(
        line.alto_valor,
        line.alto_unidad,
        "alto",
        line.tipo_producto,
        profile,
        campos_inferidos,
        avisos,
    )
    salida_mm = _resolver_medida(
        line.salida_valor,
        line.salida_unidad,
        "salida",
        line.tipo_producto,
        profile,
        campos_inferidos,
        avisos,
    )
    _detectar_ejes_invertidos(line.tipo_producto, ancho_mm, alto_mm, avisos)

    color_tejido = canonicalize_color(line.color_tejido)
    color_estructura = canonicalize_color(line.color_estructura)

    perspectiva_lado = line.perspectiva_lado
    if line.lado_mando is not None and perspectiva_lado is None:
        perspectiva_lado = profile.convencion_lado
        campos_inferidos.append("perspectiva_lado")
        avisos.append(
            Aviso(
                nivel="info",
                campo="perspectiva_lado",
                mensaje=f"Se asume la convención de fábrica: {profile.convencion_lado}.",
            )
        )

    row_parcial = {
        "ancho_mm": ancho_mm,
        "alto_mm": alto_mm,
        "salida_mm": salida_mm,
        "color_tejido": color_tejido,
        "color_estructura": color_estructura,
        "accionamiento": line.accionamiento,
        "lado_mando": line.lado_mando,
        "subtipo": line.subtipo,
        "instalacion": line.instalacion,
    }
    _verificar_campos_requeridos(line.tipo_producto, row_parcial, profile, avisos)

    return ProductionRow(
        id_mensaje=line.id_mensaje,
        num_linea=line.num_linea,
        tipo_producto=line.tipo_producto,
        subtipo=line.subtipo,
        cantidad=line.cantidad,
        ancho_mm=ancho_mm,
        alto_mm=alto_mm,
        salida_mm=salida_mm,
        tipo_medida=line.tipo_medida,
        color_tejido=color_tejido,
        color_tejido_original=line.color_tejido,
        color_estructura=color_estructura,
        color_estructura_original=line.color_estructura,
        accionamiento=line.accionamiento,
        lado_mando=line.lado_mando,
        perspectiva_lado=perspectiva_lado,
        instalacion=line.instalacion,
        extras=list(line.extras),
        ubicacion=line.ubicacion,
        observaciones=line.observaciones,
        cita_original=line.cita_original,
        campos_inferidos=campos_inferidos,
        avisos=avisos,
    )


def process_lines(lineas: list[OrderLine], profile: CompanyProfile) -> list[ProductionRow]:
    """Deduplicate and normalize a full list of extracted order lines."""
    return [process_line(line, profile) for line in deduplicar_lineas(lineas)]


def revalidate_row(row: ProductionRow, profile: CompanyProfile) -> ProductionRow:
    """Recompute a ProductionRow's warnings after a human edits it in the UI.

    The editable review table works directly in millimeters, so there is no
    unit to re-infer here — only the range/axis-swap/required-field checks
    are re-run against the edited values, and colors are re-canonicalized.
    Model-provenance warnings (assumed unit, corrections the LLM flagged)
    are intentionally dropped: they described the original extraction, not
    a value the user just reviewed and corrected themselves.
    """
    avisos: list[Aviso] = []

    for campo, valor_mm in (
        ("ancho", row.ancho_mm),
        ("alto", row.alto_mm),
        ("salida", row.salida_mm),
    ):
        if valor_mm is None:
            continue
        rango = profile.rango_mm(row.tipo_producto, campo)
        if rango is not None and not (rango[0] <= valor_mm <= rango[1]):
            avisos.append(
                Aviso(
                    nivel="error",
                    campo=campo,
                    mensaje=(
                        f"Medida sospechosa en {_ETIQUETA_CAMPO_ES.get(campo, campo)}: "
                        f"{valor_mm} mm está fuera del rango habitual "
                        f"({rango[0]}-{rango[1]} mm)."
                    ),
                )
            )

    _detectar_ejes_invertidos(row.tipo_producto, row.ancho_mm, row.alto_mm, avisos)

    color_tejido = canonicalize_color(row.color_tejido)
    color_estructura = canonicalize_color(row.color_estructura)

    row_parcial = {
        "ancho_mm": row.ancho_mm,
        "alto_mm": row.alto_mm,
        "salida_mm": row.salida_mm,
        "color_tejido": color_tejido,
        "color_estructura": color_estructura,
        "accionamiento": row.accionamiento,
        "lado_mando": row.lado_mando,
        "subtipo": row.subtipo,
        "instalacion": row.instalacion,
    }
    _verificar_campos_requeridos(row.tipo_producto, row_parcial, profile, avisos)

    return row.model_copy(
        update={
            "color_tejido": color_tejido,
            "color_estructura": color_estructura,
            "avisos": avisos,
        }
    )
