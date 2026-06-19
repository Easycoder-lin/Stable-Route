"""CoinGecko USDC market collection and parsing."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from stable_route.ingestion.base import BaseCollector
from stable_route.models.common import CollectionResult, CollectionStatus, utc_now
from stable_route.models.stablecoin import StablecoinMarketSnapshot, build_usdc_market_snapshot


class CoinGeckoCollector(BaseCollector):
    """Collect CoinGecko USDC market data."""

    source_name = "coingecko"
    display_name = "CoinGecko USDC"
    fixture = "coingecko_usdc.json"

    async def collect(self) -> CollectionResult:
        """Collect raw CoinGecko markets JSON."""
        if self.offline:
            return self.fixture_result(self.fixture)
        url = self.build_url()
        params = {
            "vs_currency": "usd",
            "ids": self.config.coin_id,
            "price_change_percentage": "24h",
        }
        try:
            response = await self.request("GET", url, params=params)
            return CollectionResult(
                source=self.source_name,
                status=CollectionStatus.SUCCESS,
                collected_at=utc_now(),
                request_metadata={"url": url, "method": "GET", "parameters": params},
                raw_payload=response.json(),
                data_freshness="live",
            )
        except Exception as exc:
            return CollectionResult(source=self.source_name, status=CollectionStatus.FAILED, error=str(exc))


def parse_coingecko_usdc(payload: list[dict[str, Any]] | dict[str, Any], collected_at: datetime) -> StablecoinMarketSnapshot:
    """Parse CoinGecko USDC market response."""
    item = payload[0] if isinstance(payload, list) else payload
    updated = item.get("last_updated")
    provider_updated_at = None
    if updated:
        provider_updated_at = datetime.fromisoformat(str(updated).replace("Z", "+00:00")).astimezone(timezone.utc)
    return build_usdc_market_snapshot(
        source="coingecko",
        price_usd=Decimal(str(item["current_price"])),
        market_cap_usd=Decimal(str(item["market_cap"])) if item.get("market_cap") is not None else None,
        volume_24h_usd=Decimal(str(item["total_volume"])) if item.get("total_volume") is not None else None,
        provider_updated_at=provider_updated_at,
        collected_at=collected_at,
    )
