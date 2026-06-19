"""Route comparison view models."""

from __future__ import annotations

import csv
import io
from decimal import Decimal
from typing import Any

from dashboard.utils.formatting import as_decimal, days, money_twd, money_usd, percent, score, usdc


def _scenario(route: dict[str, Any], key: str, scenario: str) -> Any:
    value = route.get(key)
    if isinstance(value, dict):
        return value.get(scenario)
    return None


def receiver_asset(route: dict[str, Any]) -> str:
    """Return receiver asset label."""
    if route.get("route_type") == "traditional":
        return "USD"
    if route.get("receiver_scenario") == "supplier_accepts_usdc":
        return "USDC"
    return "USD"


def compatible_routes(routes: list[dict[str, Any]], receiver_scenario: str = "all") -> list[dict[str, Any]]:
    """Filter without mixing incompatible receiver scenarios."""
    if receiver_scenario == "all":
        return routes
    return [route for route in routes if route.get("route_type") == "traditional" or route.get("receiver_scenario") == receiver_scenario]


def filter_routes(
    routes: list[dict[str, Any]],
    *,
    amount: int | None = None,
    receiver_scenario: str = "all",
    exchange: str = "all",
    network: str = "all",
    include_partial: bool = True,
    min_confidence: int = 0,
) -> list[dict[str, Any]]:
    """Filter route results for display."""
    filtered = compatible_routes(routes, receiver_scenario)
    out = []
    for route in filtered:
        if amount is not None and int(Decimal(str(route["payment_amount_usd"]))) != amount:
            continue
        if exchange != "all" and route.get("exchange") != exchange:
            continue
        if network != "all" and route.get("network") != network:
            continue
        if not include_partial and route.get("data_status") != "complete":
            continue
        if as_decimal(route.get("confidence_score")) is not None and as_decimal(route.get("confidence_score")) < Decimal(min_confidence):
            continue
        out.append(route)
    return out


def route_table(routes: list[dict[str, Any]], scenario: str = "base") -> list[dict[str, Any]]:
    """Build route comparison rows."""
    rows = []
    rank = 1
    for route in sorted(routes, key=lambda r: (not bool(r.get("is_rankable")), as_decimal(_scenario(r, "total_cost_usd", scenario)) or Decimal("Infinity"))):
        rows.append(
            {
                "Rank": rank if route.get("is_rankable") else None,
                "Route": route["route_name"],
                "Route Type": route["route_type"],
                "Exchange": route.get("exchange"),
                "Network": route.get("network"),
                "Receiver Asset": receiver_asset(route),
                "Sender Required TWD": money_twd(_scenario(route, "sender_required_twd", scenario)),
                "Estimated Total Cost USD": money_usd(_scenario(route, "total_cost_usd", scenario)),
                "Effective Cost Rate": percent(_scenario(route, "effective_cost_rate", scenario)),
                "Estimated Receiver Amount": usdc(_scenario(route, "receiver_amount_usdc", scenario)) if receiver_asset(route) == "USDC" else money_usd(_scenario(route, "receiver_amount_usd", scenario)),
                "Estimated Settlement Time": days(_scenario(route, "settlement_time", scenario)),
                "Confidence": score(route.get("confidence_score")),
                "Confidence Level": route.get("confidence_level"),
                "Data Status": route.get("data_status"),
                "route_id": route["route_id"],
            }
        )
        if route.get("is_rankable"):
            rank += 1
    return rows


def recommendation_cards(routes: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Build recommendation candidates, excluding partial/non-rankable routes."""
    eligible = [r for r in routes if r.get("is_rankable") and r.get("confidence_level") != "insufficient" and _scenario(r, "total_cost_usd", "base") is not None]
    if not eligible:
        return {}
    cards = {
        "Lowest Base Cost": min(eligible, key=lambda r: as_decimal(_scenario(r, "total_cost_usd", "base"))),
        "Lowest High-Case Cost": min(eligible, key=lambda r: as_decimal(_scenario(r, "total_cost_usd", "high")) or Decimal("Infinity")),
        "Fastest Estimated Settlement": min(eligible, key=lambda r: as_decimal(_scenario(r, "settlement_time", "base")) or Decimal("Infinity")),
        "Highest Confidence": max(eligible, key=lambda r: as_decimal(r.get("confidence_score")) or Decimal("0")),
        "Balanced Recommendation": min(eligible, key=lambda r: as_decimal(_scenario(r, "total_cost_usd", "base"))),
    }
    return cards


def route_csv_download(rows: list[dict[str, Any]]) -> str:
    """Return visible table rows as CSV text."""
    if not rows:
        return ""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def reconcile(route: dict[str, Any], scenario: str = "base") -> dict[str, str]:
    """Return display reconciliation without recalculating route costs."""
    return {
        "Payment principal": money_usd(route.get("payment_amount_usd")),
        "Total economic cost": money_usd(_scenario(route, "total_cost_usd", scenario)),
        "Sender-required amount": money_twd(_scenario(route, "sender_required_twd", scenario)),
    }
