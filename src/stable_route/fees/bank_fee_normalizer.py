"""Helpers for bank-fee assumptions."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from stable_route.models.scenarios import SCENARIOS


def scenario_decimal_map(config: dict[str, Any]) -> dict[str, Decimal | None]:
    """Return low/base/high Decimal values from a config mapping."""
    return {
        scenario: (Decimal(str(config[scenario])) if config.get(scenario) is not None else None)
        for scenario in SCENARIOS
    }
