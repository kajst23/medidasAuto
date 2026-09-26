"""Splits a block of pasted text into individual customer messages.

This is a heuristic, not a guarantee: the UI always shows the detected
messages for the user to merge/delete/add before extraction (see
``ui/pages.py``), so it is deliberately conservative — it only splits on
strong signals (explicit separator lines, a double blank line, an email
"De:"/"From:" header, or a lone numbering marker on its own line) and never
touches bulleted lists or numbered items that share a line with content,
since those are usually multiple products *within* one message, not
separate messages.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

_SEPARADOR_LINEA = re.compile(r"^\s*[-_=*]{3,}\s*$")
_CABECERA_REMITENTE = re.compile(r"^\s*(De|From|Para|To)\s*:\s*\S.*$", re.IGNORECASE)
_NUMERACION_SOLA = re.compile(r"^\s*\d{1,3}[).]\s*$")


@dataclass(frozen=True)
class Mensaje:
    """One customer message with a stable, non-random id."""

    id: str
    texto: str


def _bloque_tiene_contenido(bloque: list[str]) -> bool:
    return any(linea.strip() for linea in bloque)


def split_messages(raw_text: str) -> list[str]:
    """Split raw pasted text into a list of candidate customer messages."""
    if not raw_text or not raw_text.strip():
        return []

    texto = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    lineas = texto.split("\n")

    bloques: list[list[str]] = [[]]
    racha_en_blanco = 0

    for linea in lineas:
        if _SEPARADOR_LINEA.match(linea):
            if _bloque_tiene_contenido(bloques[-1]):
                bloques.append([])
            racha_en_blanco = 0
            continue

        if _NUMERACION_SOLA.match(linea):
            if _bloque_tiene_contenido(bloques[-1]):
                bloques.append([])
            racha_en_blanco = 0
            continue

        if _CABECERA_REMITENTE.match(linea):
            if _bloque_tiene_contenido(bloques[-1]):
                bloques.append([])
            bloques[-1].append(linea)
            racha_en_blanco = 0
            continue

        if linea.strip() == "":
            racha_en_blanco += 1
            if racha_en_blanco >= 2 and _bloque_tiene_contenido(bloques[-1]):
                bloques.append([])
            continue

        racha_en_blanco = 0
        bloques[-1].append(linea)

    mensajes = ["\n".join(bloque).strip() for bloque in bloques]
    return [m for m in mensajes if m]


def build_messages(raw_texts: list[str]) -> list[Mensaje]:
    """Assign stable ids: sequence number + a short content hash (no randomness)."""
    mensajes = []
    for idx, texto in enumerate(raw_texts, start=1):
        digest = hashlib.sha256(texto.encode("utf-8")).hexdigest()[:6]
        mensajes.append(Mensaje(id=f"M{idx:03d}-{digest}", texto=texto))
    return mensajes
