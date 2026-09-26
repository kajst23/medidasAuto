"""Tests for the message splitter (extraction/splitter.py)."""

from __future__ import annotations

from medidasauto.extraction.splitter import build_messages, split_messages


def test_single_message_no_split() -> None:
    texto = "Hola, quiero 2 toldos de 4x3 grises."
    assert split_messages(texto) == [texto]


def test_split_on_dash_separator() -> None:
    texto = "Mensaje uno.\n---\nMensaje dos."
    result = split_messages(texto)
    assert result == ["Mensaje uno.", "Mensaje dos."]


def test_split_on_double_blank_line() -> None:
    texto = "Mensaje uno.\n\n\nMensaje dos."
    result = split_messages(texto)
    assert result == ["Mensaje uno.", "Mensaje dos."]


def test_single_blank_line_does_not_split() -> None:
    texto = "Mensaje uno.\n\nSigue siendo el mismo mensaje."
    result = split_messages(texto)
    assert len(result) == 1


def test_split_on_sender_header() -> None:
    texto = "De: Juan\nQuiero un estor.\nDe: María\nQuiero una persiana."
    result = split_messages(texto)
    assert len(result) == 2
    assert result[0].startswith("De: Juan")
    assert result[1].startswith("De: María")


def test_split_on_lone_numbering() -> None:
    texto = "1.\nMensaje uno.\n2.\nMensaje dos."
    result = split_messages(texto)
    assert result == ["Mensaje uno.", "Mensaje dos."]


def test_bulleted_list_within_message_not_split() -> None:
    """A numbered/bulleted list of products inside ONE message must stay one message."""
    texto = "Pedido:\n- 2 estores 110x140 gris\n- 1 estor blackout 60x100 blanco"
    result = split_messages(texto)
    assert len(result) == 1


def test_empty_input_returns_empty_list() -> None:
    assert split_messages("") == []
    assert split_messages("   \n  ") == []


def test_build_messages_ids_are_stable_and_not_random() -> None:
    mensajes = build_messages(["Hola A", "Hola B"])
    mensajes_repetidos = build_messages(["Hola A", "Hola B"])
    assert [m.id for m in mensajes] == [m.id for m in mensajes_repetidos]


def test_build_messages_ids_are_sequential_and_unique() -> None:
    mensajes = build_messages(["Hola A", "Hola B", "Hola A"])
    ids = [m.id for m in mensajes]
    assert len(set(ids)) == 3  # same text at different positions still differs
    assert ids[0].startswith("M001-")
    assert ids[1].startswith("M002-")
    assert ids[2].startswith("M003-")
