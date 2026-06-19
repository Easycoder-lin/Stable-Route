"""Processed output storage."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from stable_route.models.common import json_ready, utc_now


class ProcessedStore:
    """Write latest and historical normalized output files."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def save_all(self, outputs: dict[str, Any]) -> dict[str, str]:
        """Write processed outputs and return file locations."""
        timestamp = utc_now()
        latest_dir = self.root / "latest"
        history_dir = self.root / "history" / timestamp.date().isoformat() / timestamp.strftime("%Y%m%dT%H%M%S%fZ")
        latest_dir.mkdir(parents=True, exist_ok=True)
        history_dir.mkdir(parents=True, exist_ok=True)
        locations: dict[str, str] = {}
        for filename, payload in outputs.items():
            latest_path = latest_dir / filename
            history_path = history_dir / filename
            with latest_path.open("w", encoding="utf-8") as handle:
                json.dump(json_ready(payload), handle, ensure_ascii=False, indent=2)
                handle.write("\n")
            shutil.copy2(latest_path, history_path)
            locations[filename] = str(latest_path)
        return locations
