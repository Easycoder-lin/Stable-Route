"""BitoPro order-book collection and parsing."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from stable_route.ingestion.base import BaseCollector
from stable_route.models.common import CollectionResult, CollectionStatus, utc_now
from stable_route.models.market import OrderBookLevel, OrderBookSnapshot, build_orderbook_snapshot


class BitoProCollector(BaseCollector):
    """Collect BitoPro USDC/TWD order-book data."""

    source_name = "bitopro"
    display_name = "BitoPro USDC/TWD"
    fixture = "bitopro_orderbook.json"

    async def collect(self) -> CollectionResult:
        """Collect raw BitoPro order-book JSON."""
        if self.offline:
            return self.fixture_result(self.fixture)
        url = self.build_url()
        try:
            response = await self.request("GET", url, params={"limit": 50})
            return CollectionResult(
                source=self.source_name,
                status=CollectionStatus.SUCCESS,
                collected_at=utc_now(),
                request_metadata={"url": url, "method": "GET", "parameters": {"limit": 50}},
                raw_payload=response.json(),
                data_freshness="live",
            )
        except Exception as exc:
            return CollectionResult(source=self.source_name, status=CollectionStatus.FAILED, error=str(exc))


def _levels(raw_levels: list[Any]) -> list[OrderBookLevel]:
    levels: list[OrderBookLevel] = []
    for item in raw_levels:
        if isinstance(item, dict):
            price = item["price"]
            amount = item.get("amount", item.get("quantity"))
        else:
            price, amount = item[0], item[1]
        levels.append(OrderBookLevel(price=Decimal(str(price)), quantity=Decimal(str(amount))))
    return levels


def parse_bitopro_orderbook(payload: dict[str, Any], collected_at: datetime) -> OrderBookSnapshot:
    """Parse BitoPro order-book JSON into the common schema."""
    bids = _levels(payload["bids"])
    asks = _levels(payload["asks"])
    timestamp = payload.get("timestamp") or payload.get("datetime")
    quoted_at = None
    if timestamp:
        value = int(timestamp)
        if value > 10_000_000_000:
            value = value // 1000
        quoted_at = datetime.fromtimestamp(value, tz=timezone.utc)
    return build_orderbook_snapshot(
        source="bitopro",
        market="USDC/TWD",
        base_asset="USDC",
        quote_asset="TWD",
        bids=bids,
        asks=asks,
        quoted_at=quoted_at,
        collected_at=collected_at,
    )
