"""Tests for POST /split-bill (validation, rounding, auto-save side effects mocked FX)."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

# Temp DB must be set before app imports resolve DB_PATH.
_FD, _DB_PATH = tempfile.mkstemp(suffix=".db")
os.close(_FD)
os.environ["BILLSPLITA_DB_PATH"] = _DB_PATH

from fastapi.testclient import TestClient  # noqa: E402

from app import config  # noqa: E402
from app.db import init_db  # noqa: E402
from app.main import app  # noqa: E402

config.DB_PATH = Path(_DB_PATH)


class TestSplitBillEndpoint(unittest.TestCase):
    """Happy-path and validation tests for POST /split-bill."""

    def setUp(self) -> None:
        config.DB_PATH = Path(_DB_PATH)
        Path(_DB_PATH).unlink(missing_ok=True)
        init_db()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        Path(_DB_PATH).unlink(missing_ok=True)

    @patch("app.routes.convert_currency")
    def test_split_with_tip_without_card(self, mock_convert) -> None:
        """Bill + tip only; card fees are not applied."""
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
        body = response.json()
        self.assertEqual(body["amount_per_person"], 30.0)
        self.assertEqual(body["amount_per_person_ngn"], 45000.0)
        self.assertEqual(body["conversion_status"], "success")
        self.assertIsInstance(body["history_id"], int)

    @patch("app.routes.convert_currency")
    def test_fee_percentage_ignored_when_not_paying_with_card(
        self, mock_convert
    ) -> None:
        mock_convert.return_value = {"amount": 45000.0, "status": "success"}
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 100,
                "number_of_people": 4,
                "tip_percentage": 20,
                "fee_percentage": 2.9,
                "pay_with_card": False,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["amount_per_person"], 30.0)

    @patch("app.routes.convert_currency")
    def test_split_with_tip_and_card_fees(self, mock_convert) -> None:
        mock_convert.return_value = {"amount": 46305.0, "status": "success"}
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 100,
                "number_of_people": 4,
                "tip_percentage": 20,
                "fee_percentage": 2.9,
                "pay_with_card": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["amount_per_person"], 30.87)

    @patch("app.routes.convert_currency")
    def test_split_rounds_up_to_cents(self, mock_convert) -> None:
        mock_convert.return_value = {"amount": 57510.0, "status": "success"}
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 100,
                "number_of_people": 3,
                "tip_percentage": 15,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["amount_per_person"], 38.34)

    @patch("app.routes.convert_currency")
    def test_split_with_zero_tip(self, mock_convert) -> None:
        mock_convert.return_value = {"amount": 45000.0, "status": "success"}
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 90,
                "number_of_people": 3,
                "tip_percentage": 0,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["amount_per_person"], 30.0)

    @patch("app.routes.convert_currency")
    def test_omitted_tip_defaults_to_zero(self, mock_convert) -> None:
        """tip_percentage is optional and defaults to 0 when omitted."""
        mock_convert.return_value = {"amount": 45000.0, "status": "success"}
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 90,
                "number_of_people": 3,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["amount_per_person"], 30.0)

    @patch("app.routes.convert_currency")
    def test_single_person_pays_full_total(self, mock_convert) -> None:
        mock_convert.return_value = {"amount": 180000.0, "status": "success"}
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 120,
                "number_of_people": 1,
                "tip_percentage": 0,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["amount_per_person"], 120.0)

        mock_convert.return_value = {"amount": 185220.0, "status": "success"}
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 100,
                "number_of_people": 1,
                "tip_percentage": 20,
                "fee_percentage": 2.9,
                "pay_with_card": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["amount_per_person"], 123.48)

    def test_zero_people_returns_422(self) -> None:
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 100,
                "number_of_people": 0,
                "tip_percentage": 20,
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_negative_people_returns_422(self) -> None:
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 100,
                "number_of_people": -1,
                "tip_percentage": 20,
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_negative_bill_returns_422(self) -> None:
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": -100,
                "number_of_people": 4,
                "tip_percentage": 20,
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_negative_tip_returns_422(self) -> None:
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 100,
                "number_of_people": 4,
                "tip_percentage": -5,
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_negative_fee_returns_422(self) -> None:
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 100,
                "number_of_people": 4,
                "tip_percentage": 20,
                "fee_percentage": -1,
                "pay_with_card": True,
            },
        )
        self.assertEqual(response.status_code, 422)

    @patch("app.routes.convert_currency")
    def test_zero_bill_skips_conversion(self, mock_convert) -> None:
        response = self.client.post(
            "/split-bill",
            json={
                "total_bill": 0,
                "number_of_people": 2,
                "tip_percentage": 0,
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["amount_per_person"], 0.0)
        self.assertEqual(body["amount_per_person_ngn"], 0.0)
        self.assertEqual(body["conversion_status"], "success")
        mock_convert.assert_not_called()


if __name__ == "__main__":
    unittest.main()
