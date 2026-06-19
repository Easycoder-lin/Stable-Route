"""Manual fee validation."""

from __future__ import annotations

from typing import Any

from stable_route.models.scenarios import ScenarioValue


SCENARIO_KEYS = {"low", "base", "high"}


def _walk_scenarios(value: Any) -> None:
    if isinstance(value, dict):
        if SCENARIO_KEYS.issubset(value.keys()):
            ScenarioValue.model_validate(value)
        for item in value.values():
            _walk_scenarios(item)
    elif isinstance(value, list):
        for item in value:
            _walk_scenarios(item)


def validate_manual_fees(data: dict[str, Any]) -> None:
    """Validate required manual fee sections and scenario ordering."""
    for section in ("metadata", "bank_wire_defaults", "stablecoin_offramp", "exchange_fees"):
        if section not in data:
            raise ValueError(f"missing manual fee section: {section}")
    _walk_scenarios(data)
    for exchange, config in data["exchange_fees"].items():
        networks = config.get("supported_networks", {})
        if not isinstance(networks, dict) or not networks:
            raise ValueError(f"exchange {exchange} must declare supported_networks")
        fee_rate = config.get("trading_fee_rate", {})
        if "status" not in fee_rate or "source_type" not in fee_rate:
            raise ValueError(f"exchange {exchange} trading_fee_rate needs status/source_type")
