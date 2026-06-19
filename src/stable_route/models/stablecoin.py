"""Stablecoin market models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from stable_route.models.common import StableRouteModel


class StablecoinMarketSnapshot(StableRouteModel):
    """Normalized stablecoin market snapshot."""

    source: str
    asset: str
    price_usd: Decimal
    deviation_from_peg: Decimal
    deviation_bps: Decimal
    market_cap_usd: Decimal | None = None
    volume_24h_usd: Decimal | None = None
    provider_updated_at: datetime | None = None
    collected_at: datetime


def build_usdc_market_snapshot(
    *,
    source: str,
    price_usd: Decimal,
    market_cap_usd: Decimal | None,
    volume_24h_usd: Decimal | None,
    provider_updated_at: datetime | None,
    collected_at: datetime,
) -> StablecoinMarketSnapshot:
    """Build a USDC market snapshot and calculate peg deviation."""
    deviation = abs(price_usd - Decimal("1"))
    return StablecoinMarketSnapshot(
        source=source,
        asset="USDC",
        price_usd=price_usd,
        deviation_from_peg=deviation,
        deviation_bps=deviation * Decimal("10000"),
        market_cap_usd=market_cap_usd,
        volume_24h_usd=volume_24h_usd,
        provider_updated_at=provider_updated_at,
        collected_at=collected_at,
    )
