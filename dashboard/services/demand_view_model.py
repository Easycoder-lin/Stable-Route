"""Demand evidence view models."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import pandas as pd

from dashboard.utils.formatting import money_twd


def evidence_cards(summary: dict[str, Any]) -> list[dict[str, Any]]:
    """Return high-level demand evidence cards."""
    return [
        {"label": "Strong evidence", "value": summary.get("strong_evidence_items", 0)},
        {"label": "Moderate evidence", "value": summary.get("moderate_evidence_items", 0)},
        {"label": "Proxy-only claims", "value": len(summary.get("proxy_only_claims", []))},
        {"label": "Pain-point records", "value": summary.get("painpoint_count", 0)},
    ]


def claim_rows(claims: dict[str, Any]) -> list[dict[str, str]]:
    """Build claim validation rows."""
    return [{"Claim": key, "Status": value.get("status"), "Allowed Wording": value.get("allowed_wording")} for key, value in claims.items()]


def wtp_rows(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Build WTP display rows."""
    if frame.empty:
        return []
    rows = []
    for _, row in frame.iterrows():
        rows.append(
            {
                "Scenario": row["scenario"],
                "Monthly Payment Volume": f"US${Decimal(str(row['monthly_payment_volume_usd'])):,.0f}",
                "Route Savings": money_twd(row["route_saving_twd"]),
                "Time Savings": money_twd(row["time_saving_twd"]),
                "Avoided Hidden Fees": money_twd(row["avoided_hidden_fee_twd"]),
                "Economic Value": money_twd(row["monthly_economic_value_twd"]),
                "Value Capture": f"{Decimal(str(row['value_capture_rate'])) * Decimal('100'):.0f}%",
                "Estimated WTP Proxy": money_twd(row["estimated_wtp_twd"]),
                "Recommended Test Price": money_twd(row["recommended_test_price_twd"]),
            }
        )
    return rows


def adjusted_wtp(base_row: dict[str, Any], *, route_saving_bps: float, payments_per_month: int, average_payment_usd: int, minutes_saved: int, value_capture_rate: float, usd_twd_rate: float = 31.5, monthly_labor_cost_twd: float = 50643, working_hours: float = 176) -> dict[str, Decimal]:
    """Calculate in-memory WTP sensitivity without modifying config files."""
    volume = Decimal(payments_per_month) * Decimal(average_payment_usd)
    route_saving = volume * Decimal(str(route_saving_bps)) / Decimal("10000") * Decimal(str(usd_twd_rate))
    hourly = Decimal(str(monthly_labor_cost_twd)) / Decimal(str(working_hours))
    time_saving = Decimal(payments_per_month) * Decimal(minutes_saved) / Decimal("60") * hourly
    hidden = Decimal(str(base_row.get("hidden_fee_events_avoided", 1))) * Decimal("20") * Decimal(str(usd_twd_rate))
    value = route_saving + time_saving + hidden
    return {"monthly_economic_value_twd": value, "estimated_wtp_twd": value * Decimal(str(value_capture_rate))}
