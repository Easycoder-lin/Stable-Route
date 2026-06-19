"""JSON exporter for route calculations."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from stable_route.models.common import json_ready, utc_now


def write_route_json_outputs(output_dir: Path, outputs: dict[str, Any]) -> dict[str, str]:
    """Write latest and historical route JSON outputs."""
    latest = output_dir / "latest"
    stamp_time = utc_now()
    history = output_dir / "history" / stamp_time.date().isoformat() / stamp_time.strftime("%Y%m%dT%H%M%S%fZ")
    latest.mkdir(parents=True, exist_ok=True)
    history.mkdir(parents=True, exist_ok=True)
    locations: dict[str, str] = {}
    for filename, payload in outputs.items():
        latest_path = latest / filename
        history_path = history / filename
        with latest_path.open("w", encoding="utf-8") as handle:
            json.dump(json_ready(payload), handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        shutil.copy2(latest_path, history_path)
        locations[filename] = str(latest_path)
    return locations
