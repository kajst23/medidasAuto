"""Tests for Spanish-language number parsing (domain/numbers_es.py)."""

from __future__ import annotations

import pytest

from medidasauto.domain.numbers_es import NumeroInvalidoError, parse_spanish_number


@pytest.mark.parametrize(
    ("raw", "esperado"),
    [
        ("3,5", 3.5),
        ("63,5", 63.5),
        ("3.5", 3.5),
        ("3.50", 3.5),
        ("1'20", 1.20),
        ("3'5", 3.5),
        ("1.200", 1200.0),
        ("1.200.000", 1200000.0),
        ("1.200,50", 1200.5),
        ("120", 120.0),
        ("  3,5  ", 3.5),
        ("3,5", 3.5),
    ],
)
def test_parse_numeric_literals(raw: str, esperado: float) -> None:
    assert parse_spanish_number(raw).valor == pytest.approx(esperado)


def test_parse_passthrough_float_and_int() -> None:
    assert parse_spanish_number(3.5).valor == 3.5
    assert parse_spanish_number(120).valor == 120.0


def test_parse_word_fraction_metro_y_medio() -> None:
    result = parse_spanish_number("metro y medio")
    assert result.valor == pytest.approx(1.5)
    assert result.incierto is False


def test_parse_word_fraction_dos_metros_y_medio() -> None:
    result = parse_spanish_number("dos metros y medio")
    assert result.valor == pytest.approx(2.5)


def test_parse_word_fraction_medio_metro() -> None:
    result = parse_spanish_number("medio metro")
    assert result.valor == pytest.approx(0.5)


def test_parse_word_fraction_y_pico_is_uncertain() -> None:
    result = parse_spanish_number("cuatro metros y pico")
    assert result.valor == pytest.approx(4.0)
    assert result.incierto is True


def test_parse_plain_word_number() -> None:
    result = parse_spanish_number("tres metros")
    assert result.valor == pytest.approx(3.0)
    assert result.incierto is False


def test_parse_invalid_raises() -> None:
    with pytest.raises(NumeroInvalidoError):
        parse_spanish_number("no es un numero")


def test_parse_empty_raises() -> None:
    with pytest.raises(NumeroInvalidoError):
        parse_spanish_number("   ")
