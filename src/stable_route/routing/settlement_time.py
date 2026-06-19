"""Settlement-time helpers."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from stable_route.fees.bank_fee_normalizer import scenario_decimal_map
from stable_route.models.routes import ScenarioAmounts
from stable_route.models.scenarios import SCENARIOS


def scenario_amounts(values: dict[str, Decimal | None]) -> ScenarioAmounts:
    """Build ScenarioAmounts from a low/base/high mapping."""
    return ScenarioAmounts(low=values.get("low"), base=values.get("base"), high=values.get("high"))


def bank_settlement_time(manual_fees: dict[str, Any]) -> ScenarioAmounts:
    """Return bank-wire settlement-time proxy."""
    return scenario_amounts(scenario_decimal_map(manual_fees["bank_wire_defaults"]["settlement_time_business_days"]))


def stablecoin_settlement_time(manual_fees: dict[str, Any], network: str, receiver_scenario: str) -> tuple[ScenarioAmounts, ScenarioAmounts]:
    """Return blockchain-only and end-to-end stablecoin settlement estimates."""
    cfg = manual_fees["stablecoin_settlement"]
    blockchain = scenario_decimal_map(cfg["blockchain_confirmation_days"][network])
    end_to_end: dict[str, Decimal | None] = {}
    parts = [
        scenario_decimal_map(cfg["exchange_funding_compliance_days"]),
        scenario_decimal_map(cfg["exchange_withdrawal_processing_days"]),
        blockchain,
    ]
    if receiver_scenario == "supplier_requires_usd":
        parts.append(scenario_decimal_map(cfg["off_ramp_processing_days"]))
    for scenario in SCENARIOS:
        if any(part[scenario] is None for part in parts):
            end_to_end[scenario] = None
        else:
            end_to_end[scenario] = sum(part[scenario] for part in parts if part[scenario] is not None)
    return scenario_amounts(blockchain), scenario_amounts(end_to_end)
