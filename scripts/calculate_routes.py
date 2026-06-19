#!/usr/bin/env python
"""Calculate StableRoute route-cost comparisons."""

from __future__ import annotations

import argparse
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from stable_route.logging_config import configure_logging
from stable_route.routing.engine import calculate_routes


def parse_args() -> argparse.Namespace:
    """Parse route calculation arguments."""
    parser = argparse.ArgumentParser(description="Calculate StableRoute route costs.")
    parser.add_argument("--amount", action="append", type=Decimal, dest="amounts", help="USD payment amount; may be repeated.")
    parser.add_argument("--exchange", choices=["max", "bitopro"], help="Limit stablecoin routes to one exchange.")
    parser.add_argument("--network", choices=["ethereum", "base"], help="Limit stablecoin routes to one network.")
    parser.add_argument("--receiver-scenario", choices=["supplier_accepts_usdc", "supplier_requires_usd"])
    parser.add_argument("--quantity-mode", choices=["nominal", "market_value_adjusted"], default="nominal")
    parser.add_argument("--offline", action="store_true", help="Use existing processed snapshots only; no network access.")
    parser.add_argument("--input-dir", default="data/processed/latest")
    parser.add_argument("--output-dir", default="data/processed")
    return parser.parse_args()


def main() -> int:
    """CLI entrypoint."""
    configure_logging()
    args = parse_args()
    exit_code, _summary = calculate_routes(
        amounts=args.amounts,
        exchange=args.exchange,
        network=args.network,
        receiver_scenario=args.receiver_scenario,
        quantity_mode=args.quantity_mode,
        offline=args.offline,
        input_dir=Path(args.input_dir),
        output_dir=Path(args.output_dir),
    )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
