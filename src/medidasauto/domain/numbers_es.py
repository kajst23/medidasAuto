"""Spanish-language number parsing.

Handles decimal commas ("3,5"), dot thousands separators ("1.200"),
apostrophe decimals ("1'20"), and a handful of common word fractions
("metro y medio", "cuatro metros y pico").

The LLM is instructed to already return normalized floats with the decimal
point (see ``extraction/prompts.py``), so in the happy path this module is
only exercised as a defensive fallback on the Pydantic boundary. It is also
directly unit-tested, per the project's number-parsing test taxonomy, and
kept reusable for any future raw-text handling.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_WORD_NUMBERS: dict[str, float] = {
    "medio": 0.5,
    "media": 0.5,
    "un": 1.0,
    "uno": 1.0,
    "una": 1.0,
    "dos": 2.0,
    "tres": 3.0,
    "cuatro": 4.0,
    "cinco": 5.0,
    "seis": 6.0,
    "siete": 7.0,
    "ocho": 8.0,
    "nueve": 9.0,
    "diez": 10.0,
    "once": 11.0,
    "doce": 12.0,
}

_UNCERTAINTY_MARKERS = ("y pico", "pico", "más o menos", "mas o menos", "a ojo", "aprox")


class NumeroInvalidoError(ValueError):
    """Raised when a string cannot be parsed as a Spanish-formatted number."""


@dataclass(frozen=True)
class NumeroParseado:
    """The parsed numeric value, plus whether the source phrasing was approximate."""

    valor: float
    incierto: bool = False


def parse_spanish_number(raw: float | int | str) -> NumeroParseado:
    """Parse a number written the way a Spanish customer would write it.

    Accepts an already-numeric value (passed through unchanged) or a string
    such as ``"3,5"``, ``"1.200"``, ``"1'20"``, or ``"metro y medio"``.
    Raises ``NumeroInvalidoError`` if the string cannot be interpreted.
    """
    if isinstance(raw, int | float):
        return NumeroParseado(valor=float(raw))

    text = raw.strip().lower()
    if not text:
        raise NumeroInvalidoError("Cadena vacía")

    word_result = _parse_word_fraction(text)
    if word_result is not None:
        return word_result

    return NumeroParseado(valor=_parse_numeric_literal(text))


def _parse_numeric_literal(text: str) -> float:
    cleaned = text.replace(" ", "")
    if "," in cleaned:
        # Dots (if any) are thousands separators; comma is the decimal mark.
        cleaned = cleaned.replace(".", "").replace(",", ".")
        return _to_float(cleaned, text)
    if "'" in cleaned:
        cleaned = cleaned.replace(".", "").replace("'", ".")
        return _to_float(cleaned, text)
    if "." in cleaned:
        if cleaned.count(".") > 1:
            # Multiple dots: all are thousands separators (e.g. "1.200.000").
            return _to_float(cleaned.replace(".", ""), text)
        integer_part, _, frac_part = cleaned.rpartition(".")
        if len(frac_part) == 3 and integer_part.isdigit():
            # Exactly 3 digits after a single dot: thousands separator (e.g. "1.200").
            return _to_float(cleaned.replace(".", ""), text)
        return _to_float(cleaned, text)
    return _to_float(cleaned, text)


def _to_float(cleaned: str, original: str) -> float:
    try:
        return float(cleaned)
    except ValueError as exc:
        raise NumeroInvalidoError(f"No se pudo interpretar el número: {original!r}") from exc


def _parse_word_fraction(text: str) -> NumeroParseado | None:
    incierto = any(marker in text for marker in _UNCERTAINTY_MARKERS)
    text_norm = text
    for marker in _UNCERTAINTY_MARKERS:
        text_norm = text_norm.replace(marker, "")
    text_norm = text_norm.strip()

    match = re.fullmatch(r"medio\s+metros?", text_norm)
    if match:
        return NumeroParseado(valor=0.5, incierto=incierto)

    match = re.fullmatch(r"metros?\s+y\s+medio", text_norm)
    if match:
        return NumeroParseado(valor=1.5, incierto=incierto)

    match = re.fullmatch(r"([a-záéíóúñ]+)\s+metros?\s+y\s+medio", text_norm)
    if match:
        base = _WORD_NUMBERS.get(match.group(1))
        if base is not None:
            return NumeroParseado(valor=base + 0.5, incierto=incierto)

    match = re.fullmatch(r"([a-záéíóúñ]+)\s+metros?", text_norm)
    if match:
        base = _WORD_NUMBERS.get(match.group(1))
        if base is not None:
            return NumeroParseado(valor=base, incierto=incierto)

    return None
