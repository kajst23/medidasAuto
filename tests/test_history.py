"""Tests for the SQLite history store (storage/history.py)."""

from __future__ import annotations

import sqlite3

import pytest

from medidasauto.domain.models import OrderLine, ProductType
from medidasauto.domain.profiles import CompanyProfile
from medidasauto.extraction.postprocess import process_line
from medidasauto.storage.history import (
    delete_all_history,
    delete_batch,
    get_batch_messages,
    get_batch_rows,
    get_connection,
    list_batches,
    save_batch,
)


@pytest.fixture
def conn(tmp_path) -> sqlite3.Connection:
    connection = get_connection(tmp_path / "history_test.db")
    yield connection
    connection.close()


def _sample_rows(profile: CompanyProfile) -> list:
    line = OrderLine(
        id_mensaje="M001",
        num_linea=1,
        tipo_producto=ProductType.ESTOR,
        cita_original="cita",
        ancho_valor=120.0,
        ancho_unidad="cm",
        alto_valor=150.0,
        alto_unidad="cm",
        color_tejido="blanco",
    )
    return [process_line(line, profile)]


def test_save_and_list_batch(conn: sqlite3.Connection, generic_profile: CompanyProfile) -> None:
    rows = _sample_rows(generic_profile)
    lote_id = save_batch(conn, generic_profile.nombre, rows)
    batches = list_batches(conn)
    assert len(batches) == 1
    assert batches[0].id == lote_id
    assert batches[0].num_lineas == 1
    assert batches[0].incluye_mensajes_originales is False


def test_get_batch_rows_roundtrip(
    conn: sqlite3.Connection, generic_profile: CompanyProfile
) -> None:
    rows = _sample_rows(generic_profile)
    lote_id = save_batch(conn, generic_profile.nombre, rows)
    loaded = get_batch_rows(conn, lote_id)
    assert len(loaded) == 1
    assert loaded[0].ancho_mm == rows[0].ancho_mm
    assert loaded[0].tipo_producto == rows[0].tipo_producto


def test_messages_only_saved_when_provided(
    conn: sqlite3.Connection, generic_profile: CompanyProfile
) -> None:
    rows = _sample_rows(generic_profile)
    lote_id = save_batch(conn, generic_profile.nombre, rows, {"M001": "texto original"})
    mensajes = get_batch_messages(conn, lote_id)
    assert mensajes == {"M001": "texto original"}

    lote_sin_mensajes = save_batch(conn, generic_profile.nombre, rows)
    assert get_batch_messages(conn, lote_sin_mensajes) == {}


def test_delete_batch(conn: sqlite3.Connection, generic_profile: CompanyProfile) -> None:
    rows = _sample_rows(generic_profile)
    lote_id = save_batch(conn, generic_profile.nombre, rows)
    delete_batch(conn, lote_id)
    assert list_batches(conn) == []
    assert get_batch_rows(conn, lote_id) == []


def test_delete_all_history(conn: sqlite3.Connection, generic_profile: CompanyProfile) -> None:
    rows = _sample_rows(generic_profile)
    save_batch(conn, generic_profile.nombre, rows)
    save_batch(conn, generic_profile.nombre, rows)
    assert len(list_batches(conn)) == 2
    delete_all_history(conn)
    assert list_batches(conn) == []


def test_batches_ordered_most_recent_first(
    conn: sqlite3.Connection, generic_profile: CompanyProfile
) -> None:
    rows = _sample_rows(generic_profile)
    primero = save_batch(conn, generic_profile.nombre, rows)
    segundo = save_batch(conn, generic_profile.nombre, rows)
    batches = list_batches(conn)
    assert batches[0].id == segundo
    assert batches[1].id == primero
