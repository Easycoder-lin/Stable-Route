"""Taiwan-US trade corridor analysis."""

from __future__ import annotations

from decimal import Decimal
from typing import Any


def analyze_trade_corridor(rows: list[dict[str, str]], collected_at: str) -> list[dict[str, Any]]:
    """Calculate annual value, monthly average, and YoY growth by direction."""
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        grouped.setdefault(row["trade_direction"], []).append(row)
    out: list[dict[str, Any]] = []
    for direction, items in grouped.items():
        items = sorted(items, key=lambda item: item["period"])
        previous = None
        for item in items:
            value = Decimal(str(item["value_usd"]))
            yoy = ((value - previous) / previous * Decimal("100")) if previous else None
            out.append(
                {
                    **item,
                    "annual_trade_value_usd": value,
                    "monthly_average_usd": value / Decimal("12"),
                    "yoy_growth_percent": yoy,
                    "trend_direction": "up" if yoy is not None and yoy > 0 else ("down" if yoy is not None and yoy < 0 else "not_available"),
                    "data_completeness": "sample_annual",
                    "is_payment_volume": False,
                    "limitation": "Trade value is aggregate corridor context, not SME payment volume.",
                    "collected_at": collected_at,
                }
            )
            previous = value
    return out
