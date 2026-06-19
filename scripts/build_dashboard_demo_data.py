#!/usr/bin/env python
"""Build compact dashboard demo data from latest processed outputs."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.services.demo_data import build_demo_data


def main() -> int:
    copied = build_demo_data()
    print("Dashboard demo data generated:")
    for name, path in sorted(copied.items()):
        print(f"- {name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
