"""HTTP routes for BillSplita."""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.billing import split_bill
from app.config import FROM_CURRENCY, TO_CURRENCY
from app.currency import convert_currency
from app.db import insert_history, list_history
from app.schemas import (
    ConvertCurrencyRequest,
    ConvertCurrencyResponse,
    HistoryItem,
    HistoryResponse,
    SplitBillRequest,
    SplitBillResponse,
)

router = APIRouter(tags=["bill-splitting"])


@router.post(
    "/split-bill",
    response_model=SplitBillResponse,
    summary="Split a bill",
)
def split_bill_endpoint(payload: SplitBillRequest) -> SplitBillResponse:
    """Split a bill, convert per-person USD to NGN, and auto-save history.

    When ``pay_with_card`` is False, ``fee_percentage`` is ignored.
    """
    amount_usd = split_bill(
        total_bill=payload.total_bill,
        number_of_people=payload.number_of_people,
        tip_percentage=payload.tip_percentage,
        fee_percentage=payload.fee_percentage,
        pay_with_card=payload.pay_with_card,
    )

    if amount_usd > 0:
        conversion = convert_currency(amount_usd)
        amount_ngn = float(conversion["amount"])
        conversion_status = str(conversion["status"])
    else:
        amount_ngn = 0.0
        conversion_status = "success"

    fee_to_store = payload.fee_percentage if payload.pay_with_card else 0.0
    history_id = insert_history(
        number_of_people=payload.number_of_people,
        total_bill=payload.total_bill,
        tip_percentage=payload.tip_percentage,
        pay_with_card=payload.pay_with_card,
        fee_percentage=fee_to_store,
        amount_per_person_usd=amount_usd,
        amount_per_person_ngn=amount_ngn,
        conversion_status=conversion_status,
    )

    return SplitBillResponse(
        amount_per_person=amount_usd,
        amount_per_person_ngn=amount_ngn,
        conversion_status=conversion_status,
        history_id=history_id,
    )


@router.post(
    "/convert-currency",
    response_model=ConvertCurrencyResponse,
    summary="Convert USD to NGN",
    tags=["currency"],
)
def convert_currency_endpoint(
    payload: ConvertCurrencyRequest,
) -> ConvertCurrencyResponse:
    """Convert an amount from USD to NGN via Fast Forex."""
    result = convert_currency(payload.amount)
    return ConvertCurrencyResponse(
        from_currency=FROM_CURRENCY,
        to_currency=TO_CURRENCY,
        amount=payload.amount,
        converted_amount=float(result["amount"]),
        status=str(result["status"]),
    )


@router.get(
    "/history",
    response_model=HistoryResponse,
    summary="List bill-split history",
)
def history_endpoint(
    limit: int = Query(20, ge=1, le=100, description="Max rows to return."),
) -> HistoryResponse:
    """Return newest-first saved bill splits."""
    rows = list_history(limit=limit)
    return HistoryResponse(items=[HistoryItem(**row) for row in rows])
