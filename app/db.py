import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from flask import current_app

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE = BASE_DIR / "data" / "estacion_pedidos.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_database_path() -> Path:
    configured = None
    try:
        configured = current_app.config.get("DATABASE")
    except RuntimeError:
        configured = os.getenv("DATABASE_URL")
    if not configured:
        return DEFAULT_DATABASE
    path = Path(configured)
    if not path.is_absolute():
        path = BASE_DIR / path
    return path


def get_connection() -> sqlite3.Connection:
    db_path = get_database_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.commit()


def reset_db() -> None:
    db_path = get_database_path()
    if db_path.exists():
        db_path.unlink()
    init_db()


@contextmanager
def transaction():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def fetch_one(sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    with get_connection() as conn:
        return row_to_dict(conn.execute(sql, params).fetchone())


def fetch_all(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with get_connection() as conn:
        return rows_to_dicts(conn.execute(sql, params).fetchall())
