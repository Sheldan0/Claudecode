import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).parent / "receipts.db"


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS receipts (
                id          TEXT PRIMARY KEY,
                gmail_id    TEXT UNIQUE NOT NULL,
                store       TEXT,
                date        TEXT NOT NULL,
                subtotal    REAL,
                tax         REAL,
                total       REAL,
                raw_html    TEXT,
                fetched_at  TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS items (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                receipt_id  TEXT NOT NULL REFERENCES receipts(id),
                name        TEXT NOT NULL,
                quantity    REAL,
                unit_price  REAL,
                total_price REAL NOT NULL,
                category    TEXT DEFAULT 'Other'
            );

            CREATE INDEX IF NOT EXISTS idx_items_receipt ON items(receipt_id);
            CREATE INDEX IF NOT EXISTS idx_receipts_date ON receipts(date);
        """)


def receipt_exists(gmail_id: str) -> bool:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT 1 FROM receipts WHERE gmail_id = ?", (gmail_id,)
        ).fetchone()
        return row is not None


def save_receipt(receipt: dict, items: list[dict]):
    with get_conn() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO receipts
               (id, gmail_id, store, date, subtotal, tax, total, raw_html)
               VALUES (:id, :gmail_id, :store, :date, :subtotal, :tax, :total, :raw_html)""",
            receipt,
        )
        conn.executemany(
            """INSERT INTO items (receipt_id, name, quantity, unit_price, total_price, category)
               VALUES (:receipt_id, :name, :quantity, :unit_price, :total_price, :category)""",
            items,
        )
