"""Spanish-market vocabulary → canonical values.

Used only by the deterministic postprocessing step, never by the LLM prompt
(the prompt keeps the customer's own wording). Unknown colors or terms are
left untouched — we never "fix" what we don't recognize; we only normalize
what we're confident about, and always keep the customer's original text
alongside the canonical value.
"""

from __future__ import annotations

import unicodedata

# Canonical color name -> set of recognized customer spellings (lowercase,
# accent-insensitive comparison is applied before lookup).
COLOR_CANONICO: dict[str, tuple[str, ...]] = {
    "blanco": ("blanco", "blanca", "blancas", "blancos", "blanco roto"),
    "gris antracita": ("gris antracita", "antracita"),
    "gris": ("gris", "grises", "gris claro", "gris oscuro"),
    "marrón": ("marron", "marrones", "café", "cafe"),
    "beige": ("beige", "beis"),
    "crudo": ("crudo", "cruda"),
    "negro": ("negro", "negra", "negros", "negras"),
    "verde": ("verde", "verdes"),
    "azul": ("azul", "azules"),
    "efecto madera": ("efecto madera", "imitación madera", "imitacion madera", "madera"),
}


def _strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(c for c in normalized if not unicodedata.combining(c))


def canonicalize_color(raw: str | None) -> str | None:
    """Map a customer's color text to a canonical name, or return it unchanged.

    Recognizes common spelling variants (gender, plural, accents). RAL codes
    and unrecognized colors are returned as-is (only whitespace-trimmed).
    """
    if raw is None:
        return None
    cleaned = raw.strip()
    if not cleaned:
        return None
    key = _strip_accents(cleaned.lower())
    for canonical, variants in COLOR_CANONICO.items():
        if key in {_strip_accents(v) for v in variants}:
            return canonical
    return cleaned


# Common WhatsApp-style abbreviations for product subtypes, used by the
# extractor prompt as vocabulary hints (kept here so the list has one home).
ABREVIATURAS_PRODUCTO: dict[str, str] = {
    "mosq": "mosquitera",
    "persi": "persiana",
    "est": "estor",
    "toldo brazos inv": "toldo de brazos invisibles",
}
