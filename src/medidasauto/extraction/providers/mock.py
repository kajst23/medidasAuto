"""A deterministic, rule-based provider for tests and the API-key-free demo mode.

This is NOT a re-implementation of what a real LLM does. It is a small,
predictable regex-based parser that handles the common, explicit patterns
in the product's example messages (quantity, "AxB" or "de ancho ... de
alto/salida" dimensions, known colors, accionamiento, lado) well enough to
give a convincing first-run demo and a stable target for unit tests. It
will not handle free-form storytelling messages ("bełkot") or subtle
context the way the real Gemini/Anthropic providers are expected to —
that gap is intentional and called out in the project README.
"""

from __future__ import annotations

import re

from medidasauto.domain.glossary_es import COLOR_CANONICO
from medidasauto.domain.models import ExtractionResult, MensajeSinPedido, OrderLine, ProductType
from medidasauto.extraction.providers.base import ExtractionUsage, LLMProvider

_TIPO_KEYWORDS: dict[str, ProductType] = {
    "toldo": ProductType.TOLDO,
    "toldos": ProductType.TOLDO,
    "persiana": ProductType.PERSIANA,
    "persianas": ProductType.PERSIANA,
    "shutter": ProductType.PERSIANA,
    "shutters": ProductType.PERSIANA,
    "estor": ProductType.ESTOR,
    "estores": ProductType.ESTOR,
    "mosquitera": ProductType.MOSQUITERA,
    "mosquiteras": ProductType.MOSQUITERA,
    "mosq": ProductType.MOSQUITERA,
}

_SUBTIPO_KEYWORDS = (
    "brazos invisibles",
    "brazos articulados",
    "punto recto",
    "semicofre",
    "cofre",
    "veranda",
    "corredera",
    "plisada",
    "abatible",
    "enrollable",
    "veneciana",
    "alicantina",
    "screen",
    "blackout",
    "dúo",
    "duo",
    "fija",
)

_NUM = r"(\d+(?:[.,]\d+)?)"
_UNIDAD = r"(m|cm|mm)?"

_RE_CANTIDAD_PREFIJO = re.compile(
    r"\b(\d+)\s*(?:toldos?|persianas?|estores?|mosquiteras?)", re.IGNORECASE
)
_RE_CANTIDAD_SUFIJO = re.compile(r"\bx\s?(\d+)\b", re.IGNORECASE)

_RE_DE_ANCHO = re.compile(rf"{_NUM}\s*{_UNIDAD}\s*de\s*(?:ancho|anchura)", re.IGNORECASE)
_RE_DE_ALTO = re.compile(rf"{_NUM}\s*{_UNIDAD}\s*de\s*(?:alto|altura)", re.IGNORECASE)
_RE_DE_SALIDA = re.compile(
    rf"{_NUM}\s*{_UNIDAD}\s*de\s*(?:salida|proyecci[oó]n|avance)", re.IGNORECASE
)
_RE_AXB = re.compile(rf"{_NUM}\s*{_UNIDAD}\s*[xX×]\s*{_NUM}\s*{_UNIDAD}")

_RE_MOTOR = re.compile(r"\bmotor|motorizad|el[eé]ctric|domótic", re.IGNORECASE)
_RE_MANUAL = re.compile(r"\bmanual|manivela|cadena|cord[oó]n|a mano\b", re.IGNORECASE)
_RE_DERECHA = re.compile(r"\bderecha\b", re.IGNORECASE)
_RE_IZQUIERDA = re.compile(r"\bizquierda\b", re.IGNORECASE)

_RE_SOLO_PREGUNTA = re.compile(
    r"\b(cu[aá]nto cuesta|precio|presupuesto|plazo|cu[aá]nto tarda|horario)s?\b",
    re.IGNORECASE,
)

_ALL_COLOR_WORDS = sorted(
    (variant for variants in COLOR_CANONICO.values() for variant in variants),
    key=len,
    reverse=True,
)


def _detectar_tipo(texto: str) -> ProductType | None:
    lower = texto.lower()
    for palabra, tipo in _TIPO_KEYWORDS.items():
        if re.search(rf"\b{re.escape(palabra)}\b", lower):
            return tipo
    return None


def _detectar_subtipo(texto: str) -> str | None:
    lower = texto.lower()
    for palabra in _SUBTIPO_KEYWORDS:
        if palabra in lower:
            return palabra
    return None


def _detectar_color(texto: str) -> str | None:
    lower = texto.lower()
    for palabra in _ALL_COLOR_WORDS:
        if re.search(rf"\b{re.escape(palabra)}\b", lower):
            return palabra
    return None


def _detectar_cantidad(texto: str) -> int:
    match = _RE_CANTIDAD_PREFIJO.search(texto)
    if match:
        return int(match.group(1))
    match_sufijo = _RE_CANTIDAD_SUFIJO.search(texto)
    if match_sufijo:
        return int(match_sufijo.group(1))
    return 1


def _num(texto: str) -> float:
    return float(texto.replace(",", "."))


def _extraer_dimensiones(
    texto: str, tipo: ProductType
) -> tuple[float | None, str | None, float | None, str | None, float | None, str | None]:
    ancho_v = ancho_u = alto_v = alto_u = salida_v = salida_u = None

    m_ancho = _RE_DE_ANCHO.search(texto)
    if m_ancho:
        ancho_v, ancho_u = _num(m_ancho.group(1)), m_ancho.group(2)
    m_alto = _RE_DE_ALTO.search(texto)
    if m_alto:
        alto_v, alto_u = _num(m_alto.group(1)), m_alto.group(2)
    m_salida = _RE_DE_SALIDA.search(texto)
    if m_salida:
        salida_v, salida_u = _num(m_salida.group(1)), m_salida.group(2)

    if ancho_v is None and (alto_v is None or (tipo == ProductType.TOLDO and salida_v is None)):
        m_axb = _RE_AXB.search(texto)
        if m_axb:
            a_val, a_unit, b_val, b_unit = m_axb.groups()
            ancho_v, ancho_u = _num(a_val), a_unit
            if tipo == ProductType.TOLDO and salida_v is None:
                salida_v, salida_u = _num(b_val), b_unit
            elif alto_v is None:
                alto_v, alto_u = _num(b_val), b_unit

    return ancho_v, ancho_u, alto_v, alto_u, salida_v, salida_u


def _extraer_linea(id_mensaje: str, num_linea: int, texto: str) -> OrderLine | None:
    tipo = _detectar_tipo(texto)
    if tipo is None:
        return None

    ancho_v, ancho_u, alto_v, alto_u, salida_v, salida_u = _extraer_dimensiones(texto, tipo)
    color = _detectar_color(texto)
    accionamiento = None
    if _RE_MOTOR.search(texto):
        accionamiento = "motor"
    elif _RE_MANUAL.search(texto):
        accionamiento = "manual"

    lado = None
    if _RE_DERECHA.search(texto):
        lado = "derecha"
    elif _RE_IZQUIERDA.search(texto):
        lado = "izquierda"

    return OrderLine(
        id_mensaje=id_mensaje,
        num_linea=num_linea,
        tipo_producto=tipo,
        subtipo=_detectar_subtipo(texto),
        cantidad=_detectar_cantidad(texto),
        ancho_valor=ancho_v,
        ancho_unidad=ancho_u,  # type: ignore[arg-type]
        alto_valor=alto_v,
        alto_unidad=alto_u,  # type: ignore[arg-type]
        salida_valor=salida_v,
        salida_unidad=salida_u,  # type: ignore[arg-type]
        color_tejido=color,
        accionamiento=accionamiento,  # type: ignore[arg-type]
        lado_mando=lado,  # type: ignore[arg-type]
        cita_original=texto.strip()[:300],
    )


def _es_pregunta_sin_pedido(texto: str) -> bool:
    """A message that only asks about price/timing, with no dimensions given at all."""
    if not _RE_SOLO_PREGUNTA.search(texto):
        return False
    tiene_dimensiones = bool(
        _RE_AXB.search(texto)
        or _RE_DE_ANCHO.search(texto)
        or _RE_DE_ALTO.search(texto)
        or _RE_DE_SALIDA.search(texto)
    )
    return not tiene_dimensiones


_RE_SEGMENTO = re.compile(
    r"[.\n;]|(?=\b(?:salón|salon|cocina|baño|bano|terraza|dormitorio)\s*:)", re.IGNORECASE
)


def _segmentar(texto: str) -> list[str]:
    partes = [p.strip() for p in _RE_SEGMENTO.split(texto)]
    return [p for p in partes if p]


class MockProvider(LLMProvider):
    """Rule-based provider: no network calls, fully deterministic, no API key needed."""

    name = "mock"

    def __init__(self, max_retries: int = 0) -> None:
        super().__init__(max_retries=max_retries)

    def _call_raw(self, system_prompt: str, user_prompt: str) -> tuple[str, ExtractionUsage]:
        raise NotImplementedError("MockProvider overrides extract() directly; no raw API call.")

    def extract(
        self, system_prompt: str, user_prompt: str
    ) -> tuple[ExtractionResult, ExtractionUsage]:
        mensajes = self._parse_mensaje_blocks(user_prompt)
        lineas: list[OrderLine] = []
        sin_pedido: list[MensajeSinPedido] = []

        for msg_id, texto in mensajes:
            if _es_pregunta_sin_pedido(texto):
                sin_pedido.append(
                    MensajeSinPedido(
                        id_mensaje=msg_id, motivo="Solo pregunta precio/plazo (modo demo)."
                    )
                )
                continue

            encontradas = []
            for i, segmento in enumerate(_segmentar(texto), start=1):
                linea = _extraer_linea(msg_id, i, segmento)
                if linea is not None:
                    encontradas.append(linea)

            if encontradas:
                lineas.extend(encontradas)
            else:
                sin_pedido.append(
                    MensajeSinPedido(
                        id_mensaje=msg_id,
                        motivo="No se detectó ningún producto reconocible (modo demo).",
                    )
                )

        return ExtractionResult(lineas=lineas, mensajes_sin_pedido=sin_pedido), ExtractionUsage()

    @staticmethod
    def _parse_mensaje_blocks(user_prompt: str) -> list[tuple[str, str]]:
        pattern = re.compile(r'<mensaje id="([^"]+)">\n?(.*?)\n?</mensaje>', re.DOTALL)
        return [(m.group(1), m.group(2)) for m in pattern.finditer(user_prompt)]
