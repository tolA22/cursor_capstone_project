"""Tests for POST /convert-currency."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

_FD, _DB_PATH = tempfile.mkstemp(suffix=".db")
os.close(_FD)
os.environ["BILLSPLITA_DB_PATH"] = _DB_PATH

from fastapi.testclient import TestClient  # noqa: E402

from app import config  # noqa: E402
from app.db import init_db  # noqa: E402
from app.main import app  # noqa: E402

config.DB_PATH = Path(_DB_PATH)


class TestConvertCurrencyEndpoint(unittest.TestCase):
    """Happy-path and error tests for POST /convert-currency."""

    def setUp(self) -> None:
        config.DB_PATH = Path(_DB_PATH)
        Path(_DB_PATH).unlink(missing_ok=True)
        init_db()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        Path(_DB_PATH).unlink(missing_ok=True)

    @patch("app.currency.httpx.get")
    @patch("app.currency.FAST_FOREX_API_KEY", "test-api-key")
    def test_convert_currency_success(self, mock_get: MagicMock) -> None:
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {
            "base": "USD",
            "amount": 1.0,
            "result": {"NGN": 1500.123, "rate": 1500.123},
            "ms": 7,
        }
        mock_get.return_value = mock_response

        response = self.client.post("/convert-currency", json={"amount": 1.0})

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["from_currency"], "USD")
        self.assertEqual(body["to_currency"], "NGN")
        self.assertEqual(body["amount"], 1.0)
        self.assertEqual(body["converted_amount"], 1500.13)
        self.assertEqual(body["status"], "success")
        mock_get.assert_called_once()
        _, kwargs = mock_get.call_args
        self.assertEqual(kwargs["headers"]["X-API-Key"], "test-api-key")
        self.assertEqual(kwargs["params"]["from"], "USD")
        self.assertEqual(kwargs["params"]["to"], "NGN")
        self.assertEqual(kwargs["params"]["amount"], 1.0)

    def test_missing_amount_returns_422(self) -> None:
        response = self.client.post("/convert-currency", json={})
        self.assertEqual(response.status_code, 422)

    def test_zero_amount_returns_422(self) -> None:
        response = self.client.post("/convert-currency", json={"amount": 0})
        self.assertEqual(response.status_code, 422)

    def test_negative_amount_returns_422(self) -> None:
        response = self.client.post("/convert-currency", json={"amount": -5})
        self.assertEqual(response.status_code, 422)

    @patch("app.currency.FAST_FOREX_API_KEY", "")
    def test_missing_api_key_returns_failed_status(self) -> None:
        response = self.client.post("/convert-currency", json={"amount": 1.0})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "failed")
        self.assertEqual(body["converted_amount"], 1.0)

    @patch("app.currency.httpx.get")
    @patch("app.currency.FAST_FOREX_API_KEY", "test-api-key")
    def test_upstream_failure_returns_failed_status(
        self, mock_get: MagicMock
    ) -> None:
        mock_get.side_effect = Exception("connection timeout")
        response = self.client.post("/convert-currency", json={"amount": 2.5})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "failed")
        self.assertEqual(body["converted_amount"], 2.5)


if __name__ == "__main__":
    unittest.main()
