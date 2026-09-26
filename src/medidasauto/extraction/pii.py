"""Optional PII masking applied to customer text before it is sent to the LLM.

Masks phone numbers, emails, and Spanish DNI/NIE numbers with clear
placeholders. This is best-effort pattern matching, not a certified PII
scrubber — it is meant to reduce what leaves the workshop's machine before
an external AI provider sees it, not to guarantee zero personal data.
The original, unmasked text is always what gets stored/shown locally; only
the text sent to the LLM is masked.
"""

from __future__ import annotations

import re

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")

# Exactly 9 digits (the length of a Spanish phone number), optionally grouped
# with single spaces/dots/dashes and an optional +34/0034 prefix. Bounded by
# non-digit lookaround so it never eats into a longer number, and it will not
# match dimension pairs like "120 x 140" (the letter "x" is not a valid
# separator inside the pattern, so no 9-digit run forms across it).
_TELEFONO_RE = re.compile(r"(?<!\d)(?:\+34[\s.-]?|0034[\s.-]?)?(?:\d[\s.-]?){9}(?!\d)")

# DNI: 8 digits + a letter. NIE: X/Y/Z + 7 digits + a letter.
_DNI_RE = re.compile(r"\b\d{8}[A-Za-z]\b")
_NIE_RE = re.compile(r"\b[XYZxyz]\d{7}[A-Za-z]\b")

# Best-effort street-address heuristic: a street-type word followed by text
# up to the next comma/line break. Deliberately conservative in scope.
_DIRECCION_RE = re.compile(
    r"\b(calle|c/|avenida|avda\.?|plaza|paseo)\s+[^\n,;]{2,40}",
    re.IGNORECASE,
)


def mask_pii(text: str) -> str:
    """Replace phone numbers, emails, DNI/NIE and likely addresses with placeholders."""
    masked = _EMAIL_RE.sub("[EMAIL]", text)
    masked = _NIE_RE.sub("[DNI]", masked)
    masked = _DNI_RE.sub("[DNI]", masked)
    masked = _TELEFONO_RE.sub("[TELÉFONO]", masked)
    masked = _DIRECCION_RE.sub("[DIRECCIÓN]", masked)
    return masked
