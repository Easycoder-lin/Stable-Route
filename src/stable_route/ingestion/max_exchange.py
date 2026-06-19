"""MAX Exchange order-book collection and parsing."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from stable_route.ingestion.base import BaseCollector
from stable_route.models.common import CollectionResult, CollectionStatus, utc_now
from stable_route.models.market import OrderBookLevel, OrderBookSnapshot, build_orderbook_snapshot


class MaxExchangeCollector(BaseCollector):
    """Collect MAX USDC/TWD order-book data."""

    source_name = "max_exchange"
    display_name = "MAX USDC/TWD"
    fixture = "max_exchange_orderbook.json"

    async def collect(self) -> CollectionResult:
        """Collect raw MAX order-book JSON."""
        if self.offline:
            return self.fixture_result(self.fixture)
        url = self.build_url()
        params = {"market": self.config.market}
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


def parse_max_orderbook(payload: dict[str, Any], collected_at: datetime) -> OrderBookSnapshot:
    """Parse MAX order-book JSON into the common schema."""
    bids = [OrderBookLevel(price=Decimal(str(price)), quantity=Decimal(str(qty))) for price, qty in payload["bids"]]
    asks = [OrderBookLevel(price=Decimal(str(price)), quantity=Decimal(str(qty))) for price, qty in payload["asks"]]
    timestamp = payload.get("timestamp") or payload.get("ts")
    quoted_at = datetime.fromtimestamp(int(timestamp), tz=timezone.utc) if timestamp else None
    return build_orderbook_snapshot(
        source="max_exchange",
        market="USDC/TWD",
        base_asset="USDC",
        quote_asset="TWD",
        bids=bids,
        asks=asks,
        quoted_at=quoted_at,
        collected_at=collected_at,
    )
