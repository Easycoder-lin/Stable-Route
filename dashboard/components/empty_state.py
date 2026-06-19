"""Reusable empty-state UI."""

from __future__ import annotations


def missing_route_output_message() -> str:
    return "No route comparison output is available. Run: python scripts/run_pipeline.py --offline --calculate-routes"


def missing_demand_output_message() -> str:
    return "Demand-evidence output is unavailable. Run: python scripts/build_demand_evidence.py --offline"


def no_painpoints_message() -> str:
    return "No approved public pain-point dataset has been added. This section is intentionally empty rather than populated with fabricated examples."
