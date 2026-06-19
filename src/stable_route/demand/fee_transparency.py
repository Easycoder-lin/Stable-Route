"""Fee transparency scoring."""

from __future__ import annotations

from decimal import Decimal
from typing import Any


DEFAULT_WEIGHTS = {
    "known": Decimal("1.0"),
    "estimated": Decimal("0.6"),
    "variable": Decimal("0.3"),
    "missing": Decimal("0.0"),
    "not_applicable": None,
}


def fee_transparency_score(components: list[dict[str, Any]], weights: dict[str, Decimal | None] | None = None) -> dict[str, Any]:
    """Calculate StableRoute analytical fee-transparency score."""
    weights = weights or DEFAULT_WEIGHTS
    applicable = []
    explanations = []
    for component in components:
        status = component["status"]
        weight = weights[status]
        explanations.append({"name": component["name"], "status": status, "weight": weight})
        if weight is not None:
            applicable.append(weight)
    score = (sum(applicable) / Decimal(len(applicable)) * Decimal("100")) if applicable else None
    return {"fee_transparency_score": score, "component_explanation": explanations, "metric_label": "StableRoute analytical metric"}


def route_fee_transparency(route_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Calculate transparency for route cost components."""
    out = []
    for route in route_rows:
        result = fee_transparency_score(route.get("cost_components", []))
        out.append(
            {
                "route_id": route["route_id"],
                "route_name": route["route_name"],
                "route_type": route["route_type"],
                "payment_amount_usd": route["payment_amount_usd"],
                "fee_transparency_score": result["fee_transparency_score"],
                "component_explanation": result["component_explanation"],
            }
        )
    return out
