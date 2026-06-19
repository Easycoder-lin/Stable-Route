"""Foreign-exchange quote models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import field_validator, model_validator

from stable_route.models.common import StableRouteModel


class FXQuote(StableRouteModel):
    """USD/TWD quote using the institution buy/sell convention.

    Buy rate means the institution buys USD. Sell rate means the institution
    sells USD. Full spread is sell minus buy.
    """

    source: str
    currency_pair: str
    buy_rate: Decimal
    sell_rate: Decimal
    mid_rate: Decimal
    spread: Decimal
    spread_bps: Decimal
    one_way_ask_markup_bps: Decimal
    quoted_at: datetime | None = None
    collected_at: datetime
    source_url: str | None = None

    @field_validator("buy_rate", "sell_rate", "mid_rate")
    @classmethod
    def positive_rates(cls, value: Decimal) -> Decimal:
        """Reject missing, zero, or negative rates."""
        if value <= 0:
            raise ValueError("FX rates must be positive")
        return value

    @model_validator(mode="after")
    def validate_spread(self) -> "FXQuote":
        """Reject inverted bank quotes."""
        if self.sell_rate <= self.buy_rate:
            raise ValueError("sell_rate must be greater than buy_rate")
        return self


def build_fx_quote(
    *,
    source: str,
    currency_pair: str,
    buy_rate: Decimal,
    sell_rate: Decimal,
    quoted_at: datetime | None,
    collected_at: datetime,
    source_url: str | None,
) -> FXQuote:
    """Build an FX quote and calculate midpoint and spread metrics."""
    mid_rate = (buy_rate + sell_rate) / Decimal("2")
    spread = sell_rate - buy_rate
    spread_bps = spread / mid_rate * Decimal("10000")
    ask_markup_bps = (sell_rate - mid_rate) / mid_rate * Decimal("10000")
    return FXQuote(
        source=source,
        currency_pair=currency_pair,
        buy_rate=buy_rate,
        sell_rate=sell_rate,
        mid_rate=mid_rate,
        spread=spread,
        spread_bps=spread_bps,
        one_way_ask_markup_bps=ask_markup_bps,
        quoted_at=quoted_at,
        collected_at=collected_at,
        source_url=source_url,
    )
