"""Dashboard constants."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROCESSED_LATEST = ROOT / "data" / "processed" / "latest"
DEMAND_LATEST = ROOT / "data" / "processed" / "demand" / "latest"
DEMO_ROOT = ROOT / "data" / "sample" / "dashboard"

MODE_ENV = "STABLEROUTE_MODE"
MODES = ("live", "cached", "demo")
DEFAULT_DEPLOYMENT_MODE = "demo"

PAYMENT_AMOUNTS = [1000, 5000, 10000, 50000]
RECEIVER_LABELS = {
    "all": "All compatible outcomes",
    "supplier_accepts_usdc": "Supplier accepts USDC",
    "supplier_requires_usd": "Supplier requires fiat USD",
}
QUANTITY_MODE_LABELS = {
    "nominal": "Nominal USDC",
    "market_value_adjusted": "Market-value adjusted USDC",
}
SCENARIOS = ("low", "base", "high")
