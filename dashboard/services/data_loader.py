"""Processed-data loader for the dashboard."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from dashboard.utils.constants import DEFAULT_DEPLOYMENT_MODE, DEMAND_LATEST, DEMO_ROOT, MODE_ENV, MODES, PROCESSED_LATEST, ROOT


class DashboardDataError(Exception):
    """User-friendly dashboard data error."""


@dataclass(frozen=True)
class DashboardPaths:
    """Resolved dashboard data paths."""

    mode: str
    route_dir: Path
    demand_dir: Path
    sample_data: bool
    fallback_message: str | None = None


def resolve_mode(mode: str | None = None) -> str:
    """Resolve requested dashboard mode."""
    value = mode or os.environ.get(MODE_ENV) or DEFAULT_DEPLOYMENT_MODE
    if value not in MODES:
        raise DashboardDataError(f"Unsupported StableRoute mode: {value}")
    return value


def resolve_paths(mode: str | None = None) -> DashboardPaths:
    """Resolve file roots for live, cached, or demo mode."""
    resolved = resolve_mode(mode)
    if resolved == "demo":
        return DashboardPaths("demo", DEMO_ROOT / "processed" / "latest", DEMO_ROOT / "processed" / "demand" / "latest", True, "Demo Data: sample outputs derived from offline fixtures.")
    if resolved in {"live", "cached"}:
        return DashboardPaths(resolved, PROCESSED_LATEST, DEMAND_LATEST, False, None)
    raise DashboardDataError(f"Unsupported mode {resolved}")


def _json(path: Path, optional: bool = False) -> Any:
    if not path.exists():
        if optional:
            return [] if path.suffix == ".json" else None
        raise DashboardDataError(f"Missing required file: {path.name}. Run the offline pipeline and route calculator.")
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _csv(path: Path, required_columns: set[str] | None = None, optional: bool = False) -> pd.DataFrame:
    if not path.exists():
        if optional:
            return pd.DataFrame(columns=sorted(required_columns or []))
        raise DashboardDataError(f"Missing required file: {path.name}")
    frame = pd.read_csv(path)
    missing = (required_columns or set()) - set(frame.columns)
    if missing:
        raise DashboardDataError(f"Schema mismatch in {path.name}; missing columns: {sorted(missing)}")
    return frame


def load_market_snapshot(mode: str | None = None) -> dict[str, Any]:
    """Read the stored market data independently of route outputs."""
    route_dir = resolve_paths(mode).route_dir
    return {
        "fx_quotes": _json(route_dir / "fx_quotes.json", optional=True) or [],
        "orderbooks": _json(route_dir / "cex_orderbooks.json", optional=True) or [],
        "stablecoin_market": _json(route_dir / "stablecoin_market.json", optional=True) or [],
    }


def load_saved_network_fees(mode: str | None = None) -> list[dict]:
    """Read stored gas estimates separately from frequently refreshed quotes."""
    return _json(resolve_paths(mode).route_dir / "network_fees.json", optional=True) or []


def load_dashboard_data(mode: str | None = None) -> dict[str, Any]:
    """Load all dashboard data from processed or demo outputs."""
    paths = resolve_paths(mode)
    route_csv_columns = {"route_id", "route_name", "payment_amount_usd", "data_status", "is_rankable"}
    return {
        "paths": paths,
        "routes": _json(paths.route_dir / "route_cost_comparison.json"),
        "routes_csv": _csv(paths.route_dir / "route_cost_comparison.csv", route_csv_columns),
        "rankings": _json(paths.route_dir / "route_rankings.json", optional=True) or {},
        "route_summary": _json(paths.route_dir / "route_calculation_summary.json", optional=True) or {},
        **load_market_snapshot(paths.mode),
        "network_fees": load_saved_network_fees(paths.mode),
        "collection_summary": _json(paths.route_dir / "collection_summary.json", optional=True) or {},
        "demand_summary": _json(paths.demand_dir / "demand_evidence_summary.json", optional=True) or {},
        "evidence_items": _json(paths.demand_dir / "evidence_items.json", optional=True) or [],
        "claim_validation": _json(paths.demand_dir / "claim_validation.json", optional=True) or {},
        "wtp_proxy": _csv(paths.demand_dir / "wtp_proxy.csv", optional=True),
        "wtp_sensitivity": _csv(paths.demand_dir / "wtp_sensitivity.csv", optional=True),
        "market_size": _csv(paths.demand_dir / "market_size_scenarios.csv", optional=True),
        "unit_economics": _csv(paths.demand_dir / "unit_economics.csv", optional=True),
        "fee_transparency": _csv(paths.demand_dir / "fee_transparency.csv", optional=True),
        "competitor_pricing": _csv(paths.demand_dir / "competitor_pricing.csv", optional=True),
        "source_registry": pd.DataFrame((yaml.safe_load((ROOT / "config" / "demand_sources.yaml").read_text(encoding="utf-8")) or {}).get("sources", [])),
        "demand_report": (paths.demand_dir / "demand_evidence_report.md").read_text(encoding="utf-8") if (paths.demand_dir / "demand_evidence_report.md").exists() else "",
    }


def demo_mode_uses_sample_data() -> bool:
    """Return whether demo mode resolves exclusively to sample data."""
    paths = resolve_paths("demo")
    return DEMO_ROOT in paths.route_dir.parents and DEMO_ROOT in paths.demand_dir.parents
