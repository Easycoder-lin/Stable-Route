"""Exchange order-book models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import field_validator, model_validator

from stable_route.models.common import StableRouteModel


class OrderBookLevel(StableRouteModel):
    """Single order-book level."""

    price: Decimal
    quantity: Decimal

    @field_validator("price", "quantity")
    @classmethod
    def positive(cls, value: Decimal) -> Decimal:
        """Require positive level price and quantity."""
        if value <= 0:
            raise ValueError("order-book price and quantity must be positive")
        return value


class OrderBookSnapshot(StableRouteModel):
    """Normalized CEX order-book snapshot."""

    source: str
    market: str
    base_asset: str
    quote_asset: str
    best_bid: Decimal
    best_ask: Decimal
    mid_price: Decimal
    spread: Decimal
    spread_bps: Decimal
    bids: list[OrderBookLevel]
    asks: list[OrderBookLevel]
    quoted_at: datetime | None = None
    collected_at: datetime

    @model_validator(mode="after")
    def validate_book(self) -> "OrderBookSnapshot":
        """Validate quote direction and level ordering."""
        if self.best_ask <= self.best_bid:
            raise ValueError("best_ask must be greater than best_bid")
        bid_prices = [level.price for level in self.bids]
        ask_prices = [level.price for level in self.asks]
        if bid_prices != sorted(bid_prices, reverse=True):
            raise ValueError("bids must be sorted descending")
        if ask_prices != sorted(ask_prices):
            raise ValueError("asks must be sorted ascending")
        return self


def build_orderbook_snapshot(
    *,
    source: str,
    market: str,
    base_asset: str,
    quote_asset: str,
    bids: list[OrderBookLevel],
    asks: list[OrderBookLevel],
    quoted_at: datetime | None,
    collected_at: datetime,
) -> OrderBookSnapshot:
    """Build a normalized order-book snapshot with spread metrics."""
    if not bids or not asks:
        raise ValueError("order book must include at least one bid and ask")
    bids = sorted(bids, key=lambda level: level.price, reverse=True)
    asks = sorted(asks, key=lambda level: level.price)
    best_bid = bids[0].price
    best_ask = asks[0].price
    mid_price = (best_bid + best_ask) / Decimal("2")
    spread = best_ask - best_bid
    spread_bps = spread / mid_price * Decimal("10000")
    return OrderBookSnapshot(
        source=source,
        market=market,
        base_asset=base_asset,
        quote_asset=quote_asset,
        best_bid=best_bid,
        best_ask=best_ask,
        mid_price=mid_price,
        spread=spread,
        spread_bps=spread_bps,
        bids=bids,
        asks=asks,
        quoted_at=quoted_at,
        collected_at=collected_at,
    )
