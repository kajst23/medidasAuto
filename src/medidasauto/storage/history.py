"""SQLite history: processed batches, their production rows, and (optionally) raw messages.

By default only *results* are stored — raw customer message text is only
kept when the user explicitly opts in (see the "Guardar mensajes originales"
toggle in the UI), per the project's privacy rules. Nothing here is
git-tracked; the database file lives under ``data/`` (git-ignored).
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from medidasauto.domain.models import ProductionRow

_SCHEMA = """
CREATE TABLE IF NOT EXISTS lotes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    perfil_nombre TEXT NOT NULL,
    num_mensajes INTEGER NOT NULL,
    num_lineas INTEGER NOT NULL,
    incluye_mensajes_originales INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS lineas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lote_id INTEGER NOT NULL REFERENCES lotes(id) ON DELETE CASCADE,
    datos_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS mensajes_originales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lote_id INTEGER NOT NULL REFERENCES lotes(id) ON DELETE CASCADE,
    id_mensaje TEXT NOT NULL,
    texto TEXT NOT NULL
);
"""


@dataclass(frozen=True)
class BatchSummary:
    """One row of the "Historial" listing: a saved batch, without its full data."""

    id: int
    fecha: str
    perfil_nombre: str
    num_mensajes: int
    num_lineas: int
    incluye_mensajes_originales: bool


def get_connection(db_path: str | Path) -> sqlite3.Connection:
    """Open (creating if needed) the history database, with foreign keys enforced."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    init_db(conn)
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create the schema if it doesn't already exist."""
    conn.executescript(_SCHEMA)
    conn.commit()


def save_batch(
    conn: sqlite3.Connection,
    perfil_nombre: str,
    rows: list[ProductionRow],
    mensajes_originales: dict[str, str] | None = None,
) -> int:
    """Persist a processed batch. Returns the new lote_id."""
    ids_mensajes = {row.id_mensaje for row in rows}
    fecha = datetime.now(UTC).isoformat()
    cursor = conn.execute(
        "INSERT INTO lotes (fecha, perfil_nombre, num_mensajes, num_lineas, "
        "incluye_mensajes_originales) VALUES (?, ?, ?, ?, ?)",
        (
            fecha,
            perfil_nombre,
            len(ids_mensajes),
            len(rows),
            1 if mensajes_originales else 0,
        ),
    )
    lote_id = cursor.lastrowid
    assert lote_id is not None

    conn.executemany(
        "INSERT INTO lineas (lote_id, datos_json) VALUES (?, ?)",
        [(lote_id, row.model_dump_json()) for row in rows],
    )

    if mensajes_originales:
        conn.executemany(
            "INSERT INTO mensajes_originales (lote_id, id_mensaje, texto) VALUES (?, ?, ?)",
            [(lote_id, id_mensaje, texto) for id_mensaje, texto in mensajes_originales.items()],
        )

    conn.commit()
    return lote_id


def list_batches(conn: sqlite3.Connection) -> list[BatchSummary]:
    """List all saved batches, most recent first."""
    filas = conn.execute(
        "SELECT id, fecha, perfil_nombre, num_mensajes, num_lineas, "
        "incluye_mensajes_originales FROM lotes ORDER BY id DESC"
    ).fetchall()
    return [
        BatchSummary(
            id=fila["id"],
            fecha=fila["fecha"],
            perfil_nombre=fila["perfil_nombre"],
            num_mensajes=fila["num_mensajes"],
            num_lineas=fila["num_lineas"],
            incluye_mensajes_originales=bool(fila["incluye_mensajes_originales"]),
        )
        for fila in filas
    ]


def get_batch_rows(conn: sqlite3.Connection, lote_id: int) -> list[ProductionRow]:
    """Load the ProductionRows of a saved batch."""
    filas = conn.execute(
        "SELECT datos_json FROM lineas WHERE lote_id = ? ORDER BY id", (lote_id,)
    ).fetchall()
    return [ProductionRow.model_validate_json(fila["datos_json"]) for fila in filas]


def get_batch_messages(conn: sqlite3.Connection, lote_id: int) -> dict[str, str]:
    """Load the raw messages of a batch, if the user consented to storing them."""
    filas = conn.execute(
        "SELECT id_mensaje, texto FROM mensajes_originales WHERE lote_id = ?", (lote_id,)
    ).fetchall()
    return {fila["id_mensaje"]: fila["texto"] for fila in filas}


def delete_batch(conn: sqlite3.Connection, lote_id: int) -> None:
    """Delete one batch and all its lines/messages."""
    conn.execute("DELETE FROM lotes WHERE id = ?", (lote_id,))
    conn.commit()


def delete_all_history(conn: sqlite3.Connection) -> None:
    """Delete every saved batch (the "Borrar historial" button)."""
    conn.execute("DELETE FROM lotes")
    conn.commit()
