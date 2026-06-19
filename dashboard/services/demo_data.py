"""Dashboard demo-data helpers."""

from __future__ import annotations

import shutil
from pathlib import Path

from dashboard.utils.constants import DEMO_ROOT, ROOT


def build_demo_data(source_root: Path | None = None, target_root: Path | None = None) -> dict[str, str]:
    """Copy latest processed outputs into the committed demo-data layout."""
    source_root = source_root or ROOT / "data" / "processed"
    target_root = target_root or DEMO_ROOT / "processed"
    latest_target = target_root / "latest"
    demand_target = target_root / "demand" / "latest"
    latest_target.mkdir(parents=True, exist_ok=True)
    demand_target.mkdir(parents=True, exist_ok=True)
    copied: dict[str, str] = {}
    for path in (source_root / "latest").glob("*"):
        if path.is_file():
            dest = latest_target / path.name
            shutil.copy2(path, dest)
            copied[path.name] = str(dest)
    demand_latest = source_root / "demand" / "latest"
    for path in demand_latest.glob("*"):
        if path.is_file():
            dest = demand_target / path.name
            shutil.copy2(path, dest)
            copied[f"demand/{path.name}"] = str(dest)
        elif path.is_dir() and path.name == "charts":
            shutil.copytree(path, demand_target / "charts", dirs_exist_ok=True)
            copied["demand/charts"] = str(demand_target / "charts")
    (DEMO_ROOT / "README.md").write_text("Demo Data: sample outputs derived from offline fixtures. Values are not live market data.\n", encoding="utf-8")
    return copied
