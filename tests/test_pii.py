"""Tests for PII masking (extraction/pii.py)."""

from __future__ import annotations

from medidasauto.extraction.pii import mask_pii


def test_masks_email() -> None:
    result = mask_pii("Escríbeme a juan.perez@example.com por favor.")
    assert "[EMAIL]" in result
    assert "juan.perez@example.com" not in result


def test_masks_spanish_phone_with_spaces() -> None:
    result = mask_pii("Mi número es 600 123 456, llámame.")
    assert "[TELÉFONO]" in result
    assert "600 123 456" not in result


def test_masks_spanish_phone_no_spaces() -> None:
    result = mask_pii("Tel: 600123456")
    assert "[TELÉFONO]" in result


def test_masks_dni() -> None:
    result = mask_pii("Mi DNI es 12345678Z para el contrato.")
    assert "[DNI]" in result
    assert "12345678Z" not in result


def test_masks_nie() -> None:
    result = mask_pii("NIE: X1234567L")
    assert "[DNI]" in result


def test_does_not_mask_dimensions() -> None:
    """A window measurement like '120 x 140' must never be mistaken for a phone number."""
    result = mask_pii("Persiana 120 x 140 blanca, mando derecha.")
    assert "[TELÉFONO]" not in result
    assert "120 x 140" in result


def test_does_not_mask_dimension_with_decimal() -> None:
    result = mask_pii("Toldo 3,5 x 2,5 gris antracita.")
    assert "[TELÉFONO]" not in result
    assert "3,5 x 2,5" in result


def test_masks_street_address_heuristic() -> None:
    result = mask_pii("Vivo en calle Betis 12, segundo piso.")
    assert "[DIRECCIÓN]" in result


def test_preserves_unrelated_text() -> None:
    result = mask_pii("Quiero un toldo gris de 4 metros.")
    assert result == "Quiero un toldo gris de 4 metros."
