"""Order-book execution-cost calculations."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from stable_route.models.market import OrderBookLevel


class OrderBookFillResult(BaseModel):
    """Estimated result of buying from an order book."""

    model_config = ConfigDict(json_encoders={Decimal: str})

    requested_quantity: Decimal
    filled_quantity: Decimal
    total_quote_cost: Decimal
    volume_weighted_average_price: Decimal | None
    best_ask: Decimal | None
    last_filled_price: Decimal | None = None
    slippage_bps: Decimal | None
    is_fully_filled: bool
    unfilled_quantity: Decimal


def estimate_buy_cost(target_usdc: Decimal, ask_levels: list[OrderBookLevel]) -> OrderBookFillResult:
    """Estimate TWD cost to buy a target USDC amount by consuming asks."""
    if target_usdc <= 0:
        raise ValueError("target_usdc must be positive")
    if not ask_levels:
        return OrderBookFillResult(
            requested_quantity=target_usdc,
            filled_quantity=Decimal("0"),
            total_quote_cost=Decimal("0"),
            volume_weighted_average_price=None,
            best_ask=None,
            slippage_bps=None,
            is_fully_filled=False,
            unfilled_quantity=target_usdc,
        )
    asks = sorted(ask_levels, key=lambda level: level.price)
    remaining = target_usdc
    total_cost = Decimal("0")
    filled = Decimal("0")
    best_ask = asks[0].price
    last_filled_price = None
    for level in asks:
        if remaining <= 0:
            break
        take = min(remaining, level.quantity)
        total_cost += take * level.price
        filled += take
        remaining -= take
        last_filled_price = level.price
    vwap = total_cost / filled if filled > 0 else None
    slippage = ((vwap - best_ask) / best_ask * Decimal("10000")) if vwap is not None else None
    return OrderBookFillResult(
        requested_quantity=target_usdc,
        filled_quantity=filled,
        total_quote_cost=total_cost,
        volume_weighted_average_price=vwap,
        best_ask=best_ask,
        last_filled_price=last_filled_price,
        slippage_bps=slippage,
        is_fully_filled=remaining == 0,
        unfilled_quantity=remaining,
    )
