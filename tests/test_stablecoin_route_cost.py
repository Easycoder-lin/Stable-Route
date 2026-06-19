from datetime import datetime, timezone
from decimal import Decimal

from stable_route.fees.loader import load_manual_fees
from stable_route.routing.stablecoin import calculate_stablecoin_route

from route_test_helpers import manual_fees_with_exchange_values, sample_fx_quote, sample_orderbook, sample_usdc_market


def test_stablecoin_nominal_quantity_mode_and_vwap():
    route = calculate_stablecoin_route(
        payment_amount_usd=Decimal("10000"),
        exchange_key="max",
        orderbook=sample_orderbook(),
        network="ethereum",
        receiver_scenario="supplier_accepts_usdc",
        quantity_mode="nominal",
        fx_quote=sample_fx_quote(),
        usdc_market=sample_usdc_market(),
        manual_fees=manual_fees_with_exchange_values(),
        calculated_at=datetime.now(timezone.utc),
    )
    assert route.details["target_usdc"] == Decimal("10000")
    assert route.details["vwap"] == Decimal("31.00")
    assert route.details["trading_fee_twd"] == Decimal("310.00000")
    assert route.is_rankable


def test_market_value_adjusted_mode_does_not_double_count_peg():
    route = calculate_stablecoin_route(
        payment_amount_usd=Decimal("10000"),
        exchange_key="max",
        orderbook=sample_orderbook(),
        network="ethereum",
        receiver_scenario="supplier_accepts_usdc",
        quantity_mode="market_value_adjusted",
        fx_quote=sample_fx_quote(),
        usdc_market=sample_usdc_market(),
        manual_fees=manual_fees_with_exchange_values(),
        calculated_at=datetime.now(timezone.utc),
    )
    assert route.details["target_usdc"] == Decimal("10000") / Decimal("0.9995")
    names = [component.name for component in route.cost_components]
    assert names.count("stablecoin_quantity_adjustment") == 1


def test_missing_trading_or_withdrawal_fee_is_partial_non_rankable():
    route = calculate_stablecoin_route(
        payment_amount_usd=Decimal("1000"),
        exchange_key="max",
        orderbook=sample_orderbook(),
        network="ethereum",
        receiver_scenario="supplier_accepts_usdc",
        quantity_mode="nominal",
        fx_quote=sample_fx_quote(),
        usdc_market=sample_usdc_market(),
        manual_fees=load_manual_fees(),
        calculated_at=datetime.now(timezone.utc),
    )
    assert route.data_status == "partial"
    assert not route.is_rankable
    assert route.total_cost_usd.base is None


def test_offramp_and_insufficient_liquidity_behaviour():
    route = calculate_stablecoin_route(
        payment_amount_usd=Decimal("1000"),
        exchange_key="max",
        orderbook=sample_orderbook(),
        network="ethereum",
        receiver_scenario="supplier_requires_usd",
        quantity_mode="nominal",
        fx_quote=sample_fx_quote(),
        usdc_market=sample_usdc_market(),
        manual_fees=manual_fees_with_exchange_values(),
        calculated_at=datetime.now(timezone.utc),
    )
    assert route.receiver_amount_usd.high == Decimal("983.5005")
    thin = calculate_stablecoin_route(
        payment_amount_usd=Decimal("1000"),
        exchange_key="max",
        orderbook=sample_orderbook("10"),
        network="ethereum",
        receiver_scenario="supplier_accepts_usdc",
        quantity_mode="nominal",
        fx_quote=sample_fx_quote(),
        usdc_market=sample_usdc_market(),
        manual_fees=manual_fees_with_exchange_values(),
        calculated_at=datetime.now(timezone.utc),
    )
    assert thin.confidence_level == "insufficient"
    assert not thin.is_rankable
