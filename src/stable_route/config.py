"""Configuration loading for StableRoute."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, field_validator

from stable_route.exceptions import ConfigError


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class SourceConfig(BaseModel):
    """Configuration for a public-data source."""

    enabled: bool = True
    category: str
    base_url: str | None = None
    path: str | None = None
    market: str | None = None
    coin_id: str | None = None
    rpc_url_env: str | None = None
    ethereum_chain_id: int | None = None
    base_chain_id: int | None = None
    estimated_usdc_transfer_gas_units: int | None = None
    timeout_seconds: int = 15
    max_retries: int = 3

    @field_validator("timeout_seconds", "max_retries")
    @classmethod
    def non_negative(cls, value: int) -> int:
        """Validate retry and timeout values."""
        if value < 0:
            raise ValueError("value must be non-negative")
        return value


class SourcesConfig(BaseModel):
    """Top-level source configuration."""

    sources: dict[str, SourceConfig] = Field(default_factory=dict)


class ScenariosConfig(BaseModel):
    """Payment scenario configuration."""

    payment_amounts_usd: list[int]
    notes: dict[str, str] = Field(default_factory=dict)


@dataclass(frozen=True)
class AppConfig:
    """Resolved application configuration."""

    root: Path
    sources: SourcesConfig
    scenarios: ScenariosConfig
    manual_fees: dict[str, Any]


def load_yaml(path: Path) -> dict[str, Any]:
    """Load a YAML mapping from disk."""
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}
    except FileNotFoundError as exc:
        raise ConfigError(f"missing config file: {path}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"config must be a mapping: {path}")
    return data


def load_config(root: Path | None = None) -> AppConfig:
    """Load all pipeline configuration files."""
    root = root or PROJECT_ROOT
    sources = SourcesConfig.model_validate(load_yaml(root / "config" / "sources.yaml"))
    scenarios = ScenariosConfig.model_validate(load_yaml(root / "config" / "scenarios.yaml"))
    manual_fees = load_yaml(root / "config" / "manual_fees.yaml")
    return AppConfig(root=root, sources=sources, scenarios=scenarios, manual_fees=manual_fees)
