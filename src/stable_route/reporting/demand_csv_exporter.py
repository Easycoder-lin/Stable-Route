"""Demand CSV exporter."""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path
from typing import Any

from stable_route.models.common import json_ready, utc_now


def write_csv(output_dir: Path, filename: str, rows: list[dict[str, Any]]) -> str:
    """Write demand CSV output to latest and history."""
    latest = output_dir / "latest"
    stamp = utc_now()
    history = output_dir / "history" / stamp.date().isoformat() / stamp.strftime("%Y%m%dT%H%M%S%fZ")
    latest.mkdir(parents=True, exist_ok=True)
    history.mkdir(parents=True, exist_ok=True)
    path = latest / filename
    fieldnames = sorted({key for row in rows for key in row.keys() if isinstance(key, str)}) if rows else ["status"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            ready = json_ready(row)
            writer.writerow({key: json.dumps(ready.get(key), ensure_ascii=False) if isinstance(ready.get(key), (list, dict)) else ready.get(key) for key in fieldnames})
    shutil.copy2(path, history / filename)
    return str(path)
