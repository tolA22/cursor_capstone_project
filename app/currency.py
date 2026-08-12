"""USD → NGN currency conversion via Fast Forex."""

from __future__ import annotations

import httpx

from app.amounts import format_amount
from app.config import (
    FAST_FOREX_API_KEY,
    FAST_FOREX_CONVERT_URL,
    FROM_CURRENCY,
    TO_CURRENCY,
)


def convert_currency(amount: float) -> dict[str, float | str]:
    """Convert an amount from USD to NGN using the Fast Forex API.

    Args:
        amount: The amount in USD to convert.

    Returns:
        A dict containing:
            - amount: Converted NGN amount (or formatted original on failure).
            - status: 'success' or 'failed'.
    """
    if not FAST_FOREX_API_KEY:
        return {
            "amount": format_amount(amount),
            "status": "failed",
        }

    try:
        response = httpx.get(
            FAST_FOREX_CONVERT_URL,
            params={
                "from": FROM_CURRENCY,
                "to": TO_CURRENCY,
                "amount": amount,
            },
            headers={"X-API-Key": FAST_FOREX_API_KEY},
            timeout=15.0,
        )
        response.raise_for_status()
        payload = response.json()
        converted = payload["result"][TO_CURRENCY]
        return {
            "amount": format_amount(float(converted)),
            "status": "success",
        }
    except Exception:
        return {
            "amount": format_amount(amount),
            "status": "failed",
        }
