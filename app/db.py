"""SQLite persistence for bill-split history."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app import config
from app.amounts import format_amount


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS split_history (
  id                      INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at              TEXT    NOT NULL,
  number_of_people        INTEGER NOT NULL,
  total_bill              REAL    NOT NULL,
  tip_percentage          REAL    NOT NULL,
  pay_with_card           INTEGER NOT NULL,
  fee_percentage          REAL    NOT NULL DEFAULT 0,
  amount_per_person_usd   REAL    NOT NULL,
  amount_per_person_ngn   REAL    NOT NULL,
  conversion_status       TEXT    NOT NULL
);
"""


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with row factory enabled."""
    path = db_path or config.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path | None = None) -> None:
    """Create the split_history table if it does not exist."""
    with get_connection(db_path) as conn:
        conn.execute(SCHEMA_SQL)
        conn.commit()


def insert_history(
    *,
    number_of_people: int,
    total_bill: float,
    tip_percentage: float,
    pay_with_card: bool,
    fee_percentage: float,
    amount_per_person_usd: float,
    amount_per_person_ngn: float,
    conversion_status: str,
    db_path: Path | None = None,
) -> int:
    """Insert a split history row and return its id.

    On any database error the transaction is rolled back and the exception
    is re-raised so callers (and tests) can observe the failure.
    """
    created_at = datetime.now(timezone.utc).isoformat()
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            """
            INSERT INTO split_history (
                created_at,
                number_of_people,
                total_bill,
                tip_percentage,
                pay_with_card,
                fee_percentage,
                amount_per_person_usd,
                amount_per_person_ngn,
                conversion_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                created_at,
                number_of_people,
                format_amount(total_bill),
                tip_percentage,
                1 if pay_with_card else 0,
                fee_percentage,
                format_amount(amount_per_person_usd),
                format_amount(amount_per_person_ngn),
                conversion_status,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_history(
    limit: int = 20, db_path: Path | None = None
) -> list[dict[str, Any]]:
    """Return newest-first history rows as plain dicts."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                id,
                created_at,
                number_of_people,
                total_bill,
                tip_percentage,
                pay_with_card,
                fee_percentage,
                amount_per_person_usd,
                amount_per_person_ngn,
                conversion_status
            FROM split_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    results: list[dict[str, Any]] = []
    for row in rows:
        results.append(
            {
                "id": row["id"],
                "created_at": row["created_at"],
                "number_of_people": row["number_of_people"],
                "total_bill": row["total_bill"],
                "tip_percentage": row["tip_percentage"],
                "pay_with_card": bool(row["pay_with_card"]),
                "fee_percentage": row["fee_percentage"],
                "amount_per_person_usd": row["amount_per_person_usd"],
                "amount_per_person_ngn": row["amount_per_person_ngn"],
                "conversion_status": row["conversion_status"],
            }
        )
    return results
