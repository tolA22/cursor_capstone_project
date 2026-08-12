"""Pydantic request/response models for BillSplita API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SplitBillRequest(BaseModel):
    """Request body for splitting a bill among people."""

    number_of_people: int = Field(
        ..., gt=0, description="Number of people splitting the bill (must be > 0)."
    )
    total_bill: float = Field(
        ..., ge=0, description="Bill amount before tip (must be >= 0)."
    )
    tip_percentage: float = Field(
        0.0,
        ge=0,
        description="Tip as a percentage of the total bill (optional, defaults to 0).",
    )
    pay_with_card: bool = Field(
        False, description="If True, apply credit card fees to the tipped total."
    )
    fee_percentage: float = Field(
        0.0,
        ge=0,
        description="Credit card fee percentage of the tipped total (must be >= 0).",
    )


class SplitBillResponse(BaseModel):
    """Response containing each person's share and saved history id."""

    amount_per_person: float = Field(
        ..., description="Amount each person should pay in USD, rounded up to 2 decimals."
    )
    amount_per_person_ngn: float = Field(
        ..., description="Per-person amount in NGN (or USD fallback if conversion failed)."
    )
    conversion_status: str = Field(
        ..., description="Conversion status: 'success' or 'failed'."
    )
    history_id: int = Field(
        ..., description="ID of the auto-saved history row."
    )


class ConvertCurrencyRequest(BaseModel):
    """Request body for converting USD to NGN."""

    amount: float = Field(
        ..., gt=0, description="Amount in USD to convert (must be > 0)."
    )


class ConvertCurrencyResponse(BaseModel):
    """Response containing the USD→NGN conversion result."""

    from_currency: str = Field(..., description="Source currency code.")
    to_currency: str = Field(..., description="Target currency code.")
    amount: float = Field(..., description="Original amount in the source currency.")
    converted_amount: float = Field(
        ...,
        description=(
            "Converted NGN amount on success, or the original amount on failure "
            "(rounded up to 2 decimals)."
        ),
    )
    status: str = Field(
        ..., description="Conversion status: 'success' or 'failed'."
    )


class HistoryItem(BaseModel):
    """A single saved bill-split history row."""

    id: int
    created_at: str
    number_of_people: int
    total_bill: float
    tip_percentage: float
    pay_with_card: bool
    fee_percentage: float
    amount_per_person_usd: float
    amount_per_person_ngn: float
    conversion_status: str


class HistoryResponse(BaseModel):
    """List of saved bill splits, newest first."""

    items: list[HistoryItem]
