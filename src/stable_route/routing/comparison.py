"""Route ranking helpers."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from stable_route.models.routes import RouteResult


def _eligible(routes: list[RouteResult]) -> list[RouteResult]:
    return [route for route in routes if route.is_rankable and route.confidence_level != "insufficient" and route.total_cost_usd.base is not None]


def _rank_entry(route: RouteResult, rank: int, reason: list[str]) -> dict[str, Any]:
    return {"rank": rank, "route_id": route.route_id, "route_name": route.route_name, "reason": reason}


def build_rankings(routes: list[RouteResult]) -> dict[str, list[dict[str, Any]]]:
    """Build transparent rankings for complete, rankable routes."""
    eligible = _eligible(routes)
    rankings: dict[str, list[dict[str, Any]]] = {
        "lowest_base_cost": [],
        "lowest_high_case_cost": [],
        "highest_receiver_amount": [],
        "fastest_estimated_settlement": [],
        "highest_confidence": [],
        "balanced": [],
    }
    if not eligible:
        return rankings

    by_base = sorted(eligible, key=lambda route: route.total_cost_usd.base)
    rankings["lowest_base_cost"] = [
        _rank_entry(route, idx + 1, ["Lowest base-case cost among complete rankable routes."])
        for idx, route in enumerate(by_base)
    ]
    by_high = sorted(eligible, key=lambda route: route.total_cost_usd.high if route.total_cost_usd.high is not None else Decimal("Infinity"))
    rankings["lowest_high_case_cost"] = [
        _rank_entry(route, idx + 1, ["Lowest high-case cost among complete rankable routes."])
        for idx, route in enumerate(by_high)
    ]
    by_receiver = sorted(
        eligible,
        key=lambda route: route.receiver_amount_usd.base or route.receiver_amount_usdc.base or Decimal("0"),
        reverse=True,
    )
    rankings["highest_receiver_amount"] = [
        _rank_entry(route, idx + 1, ["Highest base-case receiver amount among rankable routes."])
        for idx, route in enumerate(by_receiver)
    ]
    by_time = sorted(eligible, key=lambda route: route.settlement_time.base if route.settlement_time.base is not None else Decimal("Infinity"))
    rankings["fastest_estimated_settlement"] = [
        _rank_entry(route, idx + 1, ["Fastest base-case end-to-end settlement estimate among rankable routes."])
        for idx, route in enumerate(by_time)
    ]
    by_confidence = sorted(eligible, key=lambda route: route.confidence_score, reverse=True)
    rankings["highest_confidence"] = [
        _rank_entry(route, idx + 1, ["Highest confidence score among rankable routes."])
        for idx, route in enumerate(by_confidence)
    ]

    max_cost = max(route.total_cost_usd.base for route in eligible)
    min_cost = min(route.total_cost_usd.base for route in eligible)
    max_receiver = max((route.receiver_amount_usd.base or route.receiver_amount_usdc.base or Decimal("0")) for route in eligible)
    min_time = min(route.settlement_time.base or Decimal("Infinity") for route in eligible)

    def balanced_score(route: RouteResult) -> Decimal:
        cost_span = max(max_cost - min_cost, Decimal("0.000001"))
        cost_score = Decimal("1") - ((route.total_cost_usd.base - min_cost) / cost_span)
        receiver_value = route.receiver_amount_usd.base or route.receiver_amount_usdc.base or Decimal("0")
        receiver_score = receiver_value / max_receiver if max_receiver else Decimal("0")
        time_score = min_time / route.settlement_time.base if route.settlement_time.base else Decimal("0")
        confidence_score = route.confidence_score / Decimal("100")
        return cost_score * Decimal("0.40") + receiver_score * Decimal("0.20") + time_score * Decimal("0.15") + confidence_score * Decimal("0.25")

    by_balanced = sorted(eligible, key=balanced_score, reverse=True)
    rankings["balanced"] = [
        _rank_entry(
            route,
            idx + 1,
            ["Balanced score = 40% cost, 20% receiver amount, 15% settlement time, 25% confidence."],
        )
        for idx, route in enumerate(by_balanced)
    ]
    return rankings
