"""Bill-splitting helpers (tip and optional card fees)."""

from __future__ import annotations

from app.amounts import format_amount


def calculate_credit_card_fees(
    total_amount: float, fee_percentage: float
) -> float:
    """Calculate credit card fees for an order payment.

    Args:
        total_amount: The order amount before fees.
        fee_percentage: Fee as a percentage of the order total.

    Returns:
        The credit card fee amount, rounded up to two decimal places.
    """
    fee = total_amount * (fee_percentage / 100)
    return format_amount(fee)


def split_bill(
    total_bill: float,
    number_of_people: int,
    tip_percentage: float = 0.0,
    fee_percentage: float = 0.0,
    pay_with_card: bool = False,
) -> float:
    """Split a bill evenly among people, including tip and optional card fees.

    Args:
        total_bill: The bill amount before tip.
        number_of_people: How many people are splitting the bill.
        tip_percentage: Tip as a percentage of the total bill (defaults to 0).
        fee_percentage: Credit card fee as a percentage of the tipped total.
        pay_with_card: If True, apply credit card fees; if False, ignore them.

    Returns:
        The amount each person should pay, rounded up to two decimal places.
    """
    total_with_tip = total_bill * (1 + tip_percentage / 100)
    if pay_with_card:
        fee = calculate_credit_card_fees(total_with_tip, fee_percentage)
        grand_total = format_amount(total_with_tip + fee)
    else:
        grand_total = format_amount(total_with_tip)

    per_person = grand_total / number_of_people
    return format_amount(per_person)
