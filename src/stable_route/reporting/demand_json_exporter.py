"""Demand JSON exporter."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from stable_route.models.common import json_ready, utc_now


def write_demand_json(output_dir: Path, outputs: dict[str, Any]) -> dict[str, str]:
    """Write demand JSON outputs to latest and history."""
    latest = output_dir / "latest"
    stamp = utc_now()
    history = output_dir / "history" / stamp.date().isoformat() / stamp.strftime("%Y%m%dT%H%M%S%fZ")
    latest.mkdir(parents=True, exist_ok=True)
    history.mkdir(parents=True, exist_ok=True)
    locations = {}
    for filename, payload in outputs.items():
        path = latest / filename
        with path.open("w", encoding="utf-8") as handle:
            json.dump(json_ready(payload), handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        shutil.copy2(path, history / filename)
        locations[filename] = str(path)
    return locations
