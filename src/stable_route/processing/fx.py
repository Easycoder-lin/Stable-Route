"""FX normalization helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from stable_route.models.fx import build_fx_quote


def calculate_fx_metrics(buy_rate: Decimal, sell_rate: Decimal) -> tuple[Decimal, Decimal, Decimal]:
    """Return midpoint, full spread, and full spread in bps."""
    quote = build_fx_quote(
        source="test",
        currency_pair="USD/TWD",
        buy_rate=buy_rate,
        sell_rate=sell_rate,
        quoted_at=None,
        collected_at=datetime.now(timezone.utc),
        source_url=None,
    )
    return quote.mid_rate, quote.spread, quote.spread_bps
