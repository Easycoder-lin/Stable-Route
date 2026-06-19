"""Demand Markdown exporter."""

from __future__ import annotations

import shutil
from pathlib import Path

from stable_route.models.common import utc_now


def write_markdown(output_dir: Path, filename: str, text: str) -> str:
    """Write Markdown output to latest and history."""
    latest = output_dir / "latest"
    stamp = utc_now()
    history = output_dir / "history" / stamp.date().isoformat() / stamp.strftime("%Y%m%dT%H%M%S%fZ")
    latest.mkdir(parents=True, exist_ok=True)
    history.mkdir(parents=True, exist_ok=True)
    path = latest / filename
    path.write_text(text, encoding="utf-8")
    shutil.copy2(path, history / filename)
    return str(path)
