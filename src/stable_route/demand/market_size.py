"""SME market context and market-size scenario calculations."""

from __future__ import annotations

from decimal import Decimal
from typing import Any


def sme_market_context(rows: list[dict[str, str]], collected_at: str) -> list[dict[str, Any]]:
    """Normalize SME statistics without treating SME counts as customer counts."""
    out = []
    for row in rows:
        out.append(
            {
                **row,
                "collected_at": collected_at,
                "evidence_role": "market_size_context",
                "is_customer_count": False,
                "limitation": "SME counts are broad context and do not identify StableRoute customers or cross-border-payment behavior.",
            }
        )
    return out


def market_size_scenarios(total_sme_count: Decimal, wtp_rows: list[dict[str, Any]], assumptions: dict[str, Any]) -> list[dict[str, Any]]:
    """Calculate TAM context, SAM proxy, and SOM ARR scenarios."""
    base_price = Decimal(str(next(row["recommended_test_price_twd"] for row in wtp_rows if row["scenario"] == "base_sme")))
    rows: list[dict[str, Any]] = [
        {"scenario_type": "TAM_context", "value": total_sme_count, "unit": "SMEs", "data_type": "observed_public_data", "notes": "Not a customer count."}
    ]
    for name, pct in assumptions["market_size"]["sam_proxy_percentages"].items():
        sam = total_sme_count * Decimal(str(pct)) / Decimal("100")
        rows.append({"scenario_type": "SAM_proxy", "scenario": name, "value": sam, "unit": "SMEs", "data_type": "configured_assumption", "assumption_percent": pct})
    for count in assumptions["market_size"]["som_customer_counts"]:
        arr = Decimal(str(count)) * base_price * Decimal("12")
        rows.append({"scenario_type": "SOM_scenario", "customer_count": count, "monthly_price_twd": base_price, "arr_twd": arr, "data_type": "calculated_scenario"})
    return rows
