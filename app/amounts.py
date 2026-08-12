"""Monetary amount helpers.

All currency amounts are rounded up to two decimal places with ``math.ceil``.
"""

from __future__ import annotations

import math


def format_amount(amount: float) -> float:
    """Round an amount up to two decimal places using ``math.ceil``.

    Args:
        amount: The monetary value to format.

    Returns:
        The amount rounded up to the nearest cent.
    """
    return math.ceil(amount * 100) / 100
