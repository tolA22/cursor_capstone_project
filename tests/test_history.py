"""Tests for automatic split history persistence."""

from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

_FD, _DB_PATH = tempfile.mkstemp(suffix=".db")
os.close(_FD)
os.environ["BILLSPLITA_DB_PATH"] = _DB_PATH

from fastapi.testclient import TestClient  # noqa: E402

from app import config  # noqa: E402
from app.db import init_db, insert_history, list_history  # noqa: E402
from app.main import app  # noqa: E402

config.DB_PATH = Path(_DB_PATH)

_HISTORY_KWARGS = {
    "number_of_people": 4,
    "total_bill": 100.0,
    "tip_percentage": 20.0,
    "pay_with_card": False,
    "fee_percentage": 0.0,
    "amount_per_person_usd": 30.0,
    "amount_per_person_ngn": 45000.0,
    "conversion_status": "success",
}


class TestHistory(unittest.TestCase):
    """History is written on split and listed newest-first."""

    def setUp(self) -> None:
        config.DB_PATH = Path(_DB_PATH)
        Path(_DB_PATH).unlink(missing_ok=True)
        init_db()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        Path(_DB_PATH).unlink(missing_ok=True)

    @patch("app.routes.convert_currency")
    def test_successful_split_persists_and_appears_in_history(
        self, mock_convert
    ) -> None:
        mock_convert.return_value = {"amount": 45000.0, "status": "success"}
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 100,
                "number_of_people": 4,
                "tip_percentage": 20,
            },
        )
        self.assertEqual(response.status_code, 200)
        history_id = response.json()["history_id"]

        history = self.client.get("/history")
        self.assertEqual(history.status_code, 200)
        items = history.json()["items"]
        self.assertEqual(len(items), 1)
        row = items[0]
        self.assertEqual(row["id"], history_id)
        self.assertEqual(row["number_of_people"], 4)
        self.assertEqual(row["total_bill"], 100.0)
        self.assertEqual(row["tip_percentage"], 20.0)
        self.assertFalse(row["pay_with_card"])
        self.assertEqual(row["fee_percentage"], 0.0)
        self.assertEqual(row["amount_per_person_usd"], 30.0)
        self.assertEqual(row["amount_per_person_ngn"], 45000.0)
        self.assertEqual(row["conversion_status"], "success")
        self.assertIn("created_at", row)

    @patch("app.routes.convert_currency")
    def test_conversion_failure_still_saves_history(self, mock_convert) -> None:
        mock_convert.return_value = {"amount": 30.0, "status": "failed"}
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 100,
                "number_of_people": 4,
                "tip_percentage": 20,
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["conversion_status"], "failed")
        self.assertEqual(body["amount_per_person_ngn"], 30.0)

        items = list_history(limit=5, db_path=Path(_DB_PATH))
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["conversion_status"], "failed")
        self.assertEqual(items[0]["amount_per_person_ngn"], 30.0)

    @patch("app.routes.convert_currency")
    def test_history_newest_first_and_limit(self, mock_convert) -> None:
        mock_convert.return_value = {"amount": 1000.0, "status": "success"}
        for people in (2, 3, 4):
            self.client.post(
                "/split-bill",
                json={
                    "total_bill": 100,
                    "number_of_people": people,
                    "tip_percentage": 0,
                },
            )

        response = self.client.get("/history", params={"limit": 2})
        self.assertEqual(response.status_code, 200)
        items = response.json()["items"]
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["number_of_people"], 4)
        self.assertEqual(items[1]["number_of_people"], 3)

    @patch("app.routes.convert_currency")
    def test_omitted_tip_saved_as_zero_in_history(self, mock_convert) -> None:
        mock_convert.return_value = {"amount": 50000.0, "status": "success"}
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 100,
                "number_of_people": 2,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["amount_per_person"], 50.0)

        row = self.client.get("/history").json()["items"][0]
        self.assertEqual(row["tip_percentage"], 0.0)
        self.assertEqual(row["amount_per_person_usd"], 50.0)

    @patch("app.routes.convert_currency")
    def test_card_fee_stored_when_paying_with_card(self, mock_convert) -> None:
        mock_convert.return_value = {"amount": 46305.0, "status": "success"}
        self.client.post(
            "/split-bill",
            json={
                "total_bill": 100,
                "number_of_people": 4,
                "tip_percentage": 20,
                "fee_percentage": 2.9,
                "pay_with_card": True,
            },
        )
        row = self.client.get("/history").json()["items"][0]
        self.assertTrue(row["pay_with_card"])
        self.assertEqual(row["fee_percentage"], 2.9)
        self.assertEqual(row["amount_per_person_usd"], 30.87)

    def test_insert_history_rolls_back_when_execute_fails(self) -> None:
        """Execute failure triggers rollback; existing rows stay intact."""
        insert_history(db_path=Path(_DB_PATH), **_HISTORY_KWARGS)
        self.assertEqual(len(list_history(db_path=Path(_DB_PATH))), 1)

        mock_conn = MagicMock()
        mock_conn.execute.side_effect = sqlite3.OperationalError("disk I/O error")

        with patch("app.db.get_connection", return_value=mock_conn):
            with self.assertRaises(sqlite3.OperationalError):
                insert_history(db_path=Path(_DB_PATH), **_HISTORY_KWARGS)

        mock_conn.rollback.assert_called_once()
        mock_conn.close.assert_called_once()
        mock_conn.commit.assert_not_called()
        self.assertEqual(len(list_history(db_path=Path(_DB_PATH))), 1)

    def test_insert_history_rolls_back_when_commit_fails(self) -> None:
        """Commit failure triggers rollback so the insert is not kept."""
        insert_history(db_path=Path(_DB_PATH), **_HISTORY_KWARGS)
        self.assertEqual(len(list_history(db_path=Path(_DB_PATH))), 1)

        mock_cursor = MagicMock()
        mock_cursor.lastrowid = 99
        mock_conn = MagicMock()
        mock_conn.execute.return_value = mock_cursor
        mock_conn.commit.side_effect = sqlite3.OperationalError("commit failed")

        with patch("app.db.get_connection", return_value=mock_conn):
            with self.assertRaises(sqlite3.OperationalError):
                insert_history(db_path=Path(_DB_PATH), **_HISTORY_KWARGS)

        mock_conn.rollback.assert_called_once()
        mock_conn.close.assert_called_once()
        self.assertEqual(len(list_history(db_path=Path(_DB_PATH))), 1)

    @patch("app.routes.convert_currency")
    @patch("app.routes.insert_history")
    def test_split_bill_db_exception_leaves_history_unchanged(
        self, mock_insert, mock_convert
    ) -> None:
        """When persistence raises, the API errors and no new history appears."""
        mock_convert.return_value = {"amount": 45000.0, "status": "success"}
        insert_history(db_path=Path(_DB_PATH), **_HISTORY_KWARGS)
        self.assertEqual(len(list_history(db_path=Path(_DB_PATH))), 1)

        mock_insert.side_effect = sqlite3.OperationalError("database is locked")
        with self.assertRaises(sqlite3.OperationalError):
            self.client.post(
                "/split-bill",
                json={
                    "total_bill": 80,
                    "number_of_people": 2,
                    "tip_percentage": 10,
                },
            )

        items = list_history(db_path=Path(_DB_PATH))
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["total_bill"], 100.0)


if __name__ == "__main__":
    unittest.main()
