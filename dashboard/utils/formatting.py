"""Display formatting helpers."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any


def as_decimal(value: Any) -> Decimal | None:
    """Convert a value to Decimal while preserving nulls."""
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def money_usd(value: Any) -> str:
    """Format USD without turning missing values into zero."""
    amount = as_decimal(value)
    return "-" if amount is None else f"US${amount:,.2f}"


def money_twd(value: Any) -> str:
    """Format TWD without turning missing values into zero."""
    amount = as_decimal(value)
    return "-" if amount is None else f"NT${amount:,.0f}"


def percent(value: Any) -> str:
    """Format a rate as a percent."""
    amount = as_decimal(value)
    return "-" if amount is None else f"{(amount * Decimal('100')):,.2f}%"


def bps(value: Any) -> str:
    """Format basis points."""
    amount = as_decimal(value)
    return "-" if amount is None else f"{amount:,.2f} bps"


def usdc(value: Any) -> str:
    """Format USDC quantity."""
    amount = as_decimal(value)
    return "-" if amount is None else f"{amount:,.6f} USDC"


def days(value: Any) -> str:
    """Format business days."""
    amount = as_decimal(value)
    return "-" if amount is None else f"{amount:,.2f} business days"


def score(value: Any) -> str:
    """Format confidence score."""
    amount = as_decimal(value)
    return "-" if amount is None else f"{amount:,.0f} / 100"
