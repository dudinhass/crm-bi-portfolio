"""
CRM Database Layer
Handles SQLite schema creation and data persistence with proper modeling.
"""

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

logger = logging.getLogger("crm_database")

DEFAULT_DB_PATH = Path("/app/data/crm_pipeline.db")

DDL_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS dim_vendedores (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        nome        TEXT    NOT NULL UNIQUE,
        created_at  TEXT    DEFAULT (datetime('now'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS dim_produtos (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        nome        TEXT    NOT NULL UNIQUE,
        categoria   TEXT,
        created_at  TEXT    DEFAULT (datetime('now'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS fato_negociacoes (
        id              INTEGER PRIMARY KEY,
        vendedor_id     INTEGER NOT NULL REFERENCES dim_vendedores(id),
        produto_id      INTEGER NOT NULL REFERENCES dim_produtos(id),
        cliente         TEXT    NOT NULL,
        valor           REAL    NOT NULL CHECK (valor >= 0),
        status          TEXT    NOT NULL CHECK (status IN ('Fechado','Em Negociação','Perdido','Desconhecido')),
        comissao_pct    REAL    NOT NULL DEFAULT 0,
        comissao_valor  REAL    NOT NULL DEFAULT 0,
        mes             TEXT,
        trimestre       TEXT,
        ano             INTEGER,
        faixa_valor     TEXT,
        data_negocio    TEXT    NOT NULL,
        extracted_at    TEXT    NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pipeline_runs (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        run_at          TEXT    DEFAULT (datetime('now')),
        records_loaded  INTEGER,
        status          TEXT,
        notes           TEXT
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_neg_vendedor ON fato_negociacoes(vendedor_id)",
    "CREATE INDEX IF NOT EXISTS idx_neg_status   ON fato_negociacoes(status)",
    "CREATE INDEX IF NOT EXISTS idx_neg_mes       ON fato_negociacoes(mes)",
]


@contextmanager
def get_connection(db_path: Path = DEFAULT_DB_PATH):
    """Context manager for SQLite connections with WAL mode."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize_schema(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Create all tables and indexes if they don't exist."""
    with get_connection(db_path) as conn:
        for stmt in DDL_STATEMENTS:
            conn.execute(stmt)
    logger.info(f"Schema initialized at {db_path}")


def _upsert_dimension(conn: sqlite3.Connection, table: str, nome: str) -> int:
    """Insert or ignore a dimension record and return its ID."""
    conn.execute(f"INSERT OR IGNORE INTO {table} (nome) VALUES (?)", (nome,))
    row = conn.execute(f"SELECT id FROM {table} WHERE nome = ?", (nome,)).fetchone()
    return row["id"]


def load_dataframe(df: pd.DataFrame, db_path: Path = DEFAULT_DB_PATH) -> int:
    """
    Persist a transformed DataFrame into the star-schema SQLite database.
    Returns the number of records successfully inserted.
    """
    if df.empty:
        logger.warning("Empty DataFrame — nothing to load.")
        return 0

    loaded = 0

    with get_connection(db_path) as conn:
        for _, row in df.iterrows():
            vendedor_id = _upsert_dimension(conn, "dim_vendedores", row["vendedor"])
            produto_id  = _upsert_dimension(conn, "dim_produtos",   row["produto"])

            conn.execute(
                """
                INSERT OR REPLACE INTO fato_negociacoes (
                    id, vendedor_id, produto_id, cliente,
                    valor, status, comissao_pct, comissao_valor,
                    mes, trimestre, ano, faixa_valor,
                    data_negocio, extracted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(row["id"]),
                    vendedor_id,
                    produto_id,
                    row["cliente"],
                    float(row["valor"]),
                    row["status"],
                    float(row["comissao_pct"]),
                    float(row["comissao_valor"]),
                    row.get("mes"),
                    row.get("trimestre"),
                    row.get("ano"),
                    str(row["faixa_valor"]) if pd.notna(row.get("faixa_valor")) else None,
                    str(row["data"].date()),
                    row["extracted_at"],
                ),
            )
            loaded += 1

        conn.execute(
            "INSERT INTO pipeline_runs (records_loaded, status) VALUES (?, ?)",
            (loaded, "success"),
        )

    logger.info(f"Loaded {loaded} records into {db_path}")
    return loaded
