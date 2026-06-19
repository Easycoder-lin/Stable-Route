from decimal import Decimal

import pytest

from stable_route.ingestion.bitopro import parse_bitopro_orderbook
from stable_route.ingestion.coingecko import parse_coingecko_usdc
from stable_route.ingestion.max_exchange import parse_max_orderbook
from stable_route.models.market import OrderBookLevel
from stable_route.processing.orderbook import estimate_buy_cost
from stable_route.models.common import utc_now


def test_max_fixture_parses():
    payload = {
        "bids": [["31.20", "10"], ["31.19", "10"]],
        "asks": [["31.24", "10"], ["31.25", "10"]],
    }
    snapshot = parse_max_orderbook(payload, utc_now())
    assert snapshot.market == "USDC/TWD"
    assert snapshot.best_ask == Decimal("31.24")


def test_bitopro_fixture_parses():
    payload = {
        "bids": [{"price": "31.20", "amount": "10"}],
        "asks": [{"price": "31.24", "amount": "10"}],
    }
    snapshot = parse_bitopro_orderbook(payload, utc_now())
    assert snapshot.source == "bitopro"
    assert snapshot.best_bid == Decimal("31.20")


def test_coingecko_peg_deviation():
    snapshot = parse_coingecko_usdc([{"current_price": 0.9997, "market_cap": 1, "total_volume": 2}], utc_now())
    assert snapshot.deviation_from_peg == Decimal("0.0003")
    assert snapshot.deviation_bps == Decimal("3.0000")


def test_vwap_exact_fill():
    result = estimate_buy_cost(
        Decimal("10"),
        [OrderBookLevel(price=Decimal("31"), quantity=Decimal("10"))],
    )
    assert result.is_fully_filled
    assert result.total_quote_cost == Decimal("310")
    assert result.volume_weighted_average_price == Decimal("31")


def test_vwap_partial_final_level():
    result = estimate_buy_cost(
        Decimal("15"),
        [
            OrderBookLevel(price=Decimal("31"), quantity=Decimal("10")),
            OrderBookLevel(price=Decimal("32"), quantity=Decimal("10")),
        ],
    )
    assert result.is_fully_filled
    assert result.total_quote_cost == Decimal("470")
    assert result.volume_weighted_average_price == Decimal("470") / Decimal("15")


def test_insufficient_liquidity_and_empty_book():
    result = estimate_buy_cost(Decimal("25"), [OrderBookLevel(price=Decimal("31"), quantity=Decimal("10"))])
    assert not result.is_fully_filled
    assert result.unfilled_quantity == Decimal("15")
    empty = estimate_buy_cost(Decimal("5"), [])
    assert not empty.is_fully_filled
    assert empty.total_quote_cost == Decimal("0")


def test_negative_target_rejected():
    with pytest.raises(ValueError):
        estimate_buy_cost(Decimal("-1"), [])
