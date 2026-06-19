"""Claim validation for public demand evidence."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


CLAIMS = {
    "target_segment_exists": ["sme_market"],
    "corridor_is_material": ["trade_corridor", "foreign_exchange_flow"],
    "existing_process_has_cost_uncertainty": ["bank_fee"],
    "route_costs_differ": ["route_cost_comparison"],
    "customers_will_pay": ["actual_purchase_or_survey"],
}


def validate_claims(evidence_items: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate claims from available evidence categories."""
    categories = defaultdict(int)
    for item in evidence_items:
        categories[item["source_type"]] += 1
    out = {}
    for claim, required in CLAIMS.items():
        if claim == "customers_will_pay":
            status = "supported" if categories["actual_purchase_or_survey"] else "proxy_only"
            wording = "The public-data proxy estimates that a base-case SME may rationally pay approximately NT$X per month."
        elif all(categories[category] for category in required):
            status = "supported"
            wording = "Supported by available public-data evidence."
        elif any(categories[category] for category in required):
            status = "partially_supported"
            wording = "Partially supported by available public-data evidence."
        else:
            status = "unsupported"
            wording = "Unsupported by current public-data evidence."
        out[claim] = {"status": status, "required_evidence": required, "allowed_wording": wording}
    return out
