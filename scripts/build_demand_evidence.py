#!/usr/bin/env python
"""Build StableRoute public demand evidence outputs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from stable_route.demand.pipeline import build_demand_evidence
from stable_route.logging_config import configure_logging


def parse_args() -> argparse.Namespace:
    """Parse demand evidence arguments."""
    parser = argparse.ArgumentParser(description="Build public demand evidence for StableRoute.")
    parser.add_argument("--offline", action="store_true", help="Use local/manual inputs only; no network access.")
    parser.add_argument("--section", choices=["trade", "fees", "painpoints", "wtp"], help="Accepted for workflow compatibility; current MVP still builds all sections.")
    parser.add_argument("--input-dir", default="data")
    parser.add_argument("--output-dir", default="data/processed/demand")
    parser.add_argument("--skip-charts", action="store_true")
    return parser.parse_args()


def main() -> int:
    """CLI entrypoint."""
    configure_logging()
    args = parse_args()
    exit_code, _summary = build_demand_evidence(
        offline=args.offline,
        section=args.section,
        input_dir=Path(args.input_dir),
        output_dir=Path(args.output_dir),
        skip_charts=args.skip_charts,
    )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
