"""Manual fee configuration loader."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from stable_route.config import PROJECT_ROOT, load_yaml
from stable_route.fees.validator import validate_manual_fees


def load_manual_fees(path: Path | None = None) -> dict[str, Any]:
    """Load and validate manual route-fee configuration."""
    data = load_yaml(path or PROJECT_ROOT / "config" / "manual_fees.yaml")
    validate_manual_fees(data)
    return data
