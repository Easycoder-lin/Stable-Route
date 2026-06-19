#!/usr/bin/env python
"""Run the StableRoute public-data pipeline."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from stable_route.logging_config import configure_logging
from stable_route.pipeline import run_pipeline_sync
from stable_route.routing.engine import calculate_routes


def parse_args() -> argparse.Namespace:
    """Parse pipeline command-line arguments."""
    parser = argparse.ArgumentParser(description="Run StableRoute data acquisition pipeline.")
    parser.add_argument("--source", action="append", dest="sources", help="Limit run to one source; may be repeated.")
    parser.add_argument("--offline", action="store_true", help="Use fixtures or cached data and make no network requests.")
    parser.add_argument("--output-dir", default="data", help="Output directory root, default: data")
    parser.add_argument("--calculate-routes", action="store_true", help="Calculate route costs after normalized outputs are written.")
    return parser.parse_args()


def main() -> int:
    """CLI entrypoint."""
    configure_logging()
    args = parse_args()
    exit_code, _summary = run_pipeline_sync(
        selected_sources=args.sources,
        offline=args.offline,
        output_dir=Path(args.output_dir),
    )
    if exit_code == 0 and args.calculate_routes:
        data_root = Path(args.output_dir)
        route_exit_code, _route_summary = calculate_routes(
            offline=args.offline,
            input_dir=data_root / "processed" / "latest",
            output_dir=data_root / "processed",
        )
        exit_code = route_exit_code
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
