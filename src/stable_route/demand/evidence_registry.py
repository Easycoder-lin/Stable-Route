"""Demand evidence source registry."""

from __future__ import annotations

from pathlib import Path

from stable_route.config import PROJECT_ROOT, load_yaml
from stable_route.demand.models import DemandSource


def load_source_registry(path: Path | None = None) -> list[DemandSource]:
    """Load and validate demand source registry."""
    data = load_yaml(path or PROJECT_ROOT / "config" / "demand_sources.yaml")
    return [DemandSource.model_validate(item) for item in data.get("sources", [])]


def collectable_sources(sources: list[DemandSource]) -> list[DemandSource]:
    """Return sources eligible for this pipeline run."""
    return [
        source
        for source in sources
        if source.enabled and source.terms_review_status in {"approved", "manual_download_only", "not_applicable"}
    ]
