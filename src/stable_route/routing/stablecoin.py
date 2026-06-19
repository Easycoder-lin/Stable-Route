"""Stablecoin route calculator."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from stable_route.fees.bank_fee_normalizer import scenario_decimal_map
from stable_route.models.fees import ComponentStatus, CostComponent, SourceType
from stable_route.models.market import OrderBookLevel
from stable_route.models.routes import RouteResult, ScenarioAmounts
from stable_route.models.scenarios import SCENARIOS
from stable_route.processing.orderbook import estimate_buy_cost
from stable_route.routing.confidence import score_route
from stable_route.routing.settlement_time import stablecoin_settlement_time


def _levels(orderbook: dict[str, Any]) -> list[OrderBookLevel]:
    return [OrderBookLevel(price=Decimal(str(item["price"])), quantity=Decimal(str(item["quantity"]))) for item in orderbook["asks"]]


def _cfg_component(name: str, category: str, amount: Decimal | None, currency: str, cfg: dict[str, Any], notes: str | None = None) -> CostComponent:
    return CostComponent(
        name=name,
        category=category,
        amount=amount,
        currency=currency,
        status=ComponentStatus(cfg.get("status", "missing")),
        source_type=SourceType(cfg.get("source_type", "missing")),
        source_name="manual_fees",
        source_url=cfg.get("source_url"),
        effective_date=cfg.get("reviewed_at"),
        freshness_status="reviewed",
        notes=notes or cfg.get("notes"),
    )


def calculate_stablecoin_route(
    *,
    payment_amount_usd: Decimal,
    exchange_key: str,
    orderbook: dict[str, Any],
    network: str,
    receiver_scenario: str,
    quantity_mode: str,
    fx_quote: dict[str, Any],
    usdc_market: dict[str, Any] | None,
    manual_fees: dict[str, Any],
    calculated_at: datetime,
) -> RouteResult:
    """Calculate a stablecoin route for one exchange/network/receiver scenario."""
    reference_mid = Decimal(str(fx_quote["mid_rate"]))
    reference_twd = payment_amount_usd * reference_mid
    usdc_price = Decimal(str(usdc_market["price_usd"])) if usdc_market else None
    warnings: list[str] = [
        "Exchange account availability, withdrawal eligibility, and receiver acceptance are assumed.",
    ]
    assumptions = ["estimated stablecoin settlement timing"]
    if quantity_mode == "market_value_adjusted":
        if usdc_price is None:
            raise ValueError("market_value_adjusted mode requires USDC price")
        target_usdc = payment_amount_usd / usdc_price
        quantity_adjustment_usdc = target_usdc - payment_amount_usd
    else:
        target_usdc = payment_amount_usd
        quantity_adjustment_usdc = Decimal("0")

    fill = estimate_buy_cost(target_usdc, _levels(orderbook))
    components: list[CostComponent] = []
    observed_orderbook_at = datetime.fromisoformat(orderbook["collected_at"].replace("Z", "+00:00"))
    observed_times = [observed_orderbook_at, datetime.fromisoformat(fx_quote["collected_at"].replace("Z", "+00:00"))]
    if usdc_market and usdc_market.get("collected_at"):
        observed_times.append(datetime.fromisoformat(usdc_market["collected_at"].replace("Z", "+00:00")))

    cex_market_cost_usd = (fill.total_quote_cost - reference_twd) / reference_mid if fill.is_fully_filled else None
    components.append(
        CostComponent(
            name="cex_spread_and_slippage",
            category="stablecoin_onramp",
            amount=cex_market_cost_usd,
            currency="USD",
            status=ComponentStatus.KNOWN if fill.is_fully_filled else ComponentStatus.MISSING,
            source_type=SourceType.LIVE_API,
            source_name=orderbook.get("source"),
            observed_at=observed_orderbook_at,
            freshness_status="observed",
            notes="Order-book VWAP cost versus USD/TWD midpoint reference.",
        )
    )
    if quantity_mode == "market_value_adjusted":
        components.append(
            CostComponent(
                name="stablecoin_quantity_adjustment",
                category="stablecoin_market",
                amount=quantity_adjustment_usdc,
                currency="USDC",
                status=ComponentStatus.KNOWN,
                source_type=SourceType.LIVE_API,
                source_name=usdc_market.get("source") if usdc_market else None,
                observed_at=observed_times[-1],
                freshness_status="observed",
                notes="Additional USDC quantity used to preserve observed market USD value; peg deviation is not double-counted as a separate fee.",
            )
        )

    ex_cfg = manual_fees["exchange_fees"][exchange_key]
    fee_cfg = ex_cfg["trading_fee_rate"]
    fee_rate = Decimal(str(fee_cfg["value"])) if fee_cfg.get("value") is not None else None
    trading_fee_twd = trading_fee_usdc = trading_fee_usd = None
    if fee_rate is not None and fill.is_fully_filled:
        if fee_cfg.get("fee_application") == "fee_on_base":
            trading_fee_usdc = target_usdc * fee_rate
            trading_fee_usd = trading_fee_usdc * (usdc_price or Decimal("1"))
            trading_fee_twd = trading_fee_usd * reference_mid
        else:
            trading_fee_twd = fill.total_quote_cost * fee_rate
            trading_fee_usd = trading_fee_twd / reference_mid
    components.append(
        _cfg_component("cex_trading_fee", "stablecoin_onramp", trading_fee_usd, "USD", fee_cfg, f"fee_application={fee_cfg.get('fee_application')}")
    )

    withdrawal_cfg = ex_cfg["withdrawal_fees"][network]
    withdrawal_usdc = Decimal(str(withdrawal_cfg["value_usdc"])) if withdrawal_cfg.get("value_usdc") is not None else None
    withdrawal_usd = withdrawal_usdc * (usdc_price or Decimal("1")) if withdrawal_usdc is not None else None
    components.append(_cfg_component("cex_withdrawal_fee", "stablecoin_withdrawal", withdrawal_usd, "USD", withdrawal_cfg))
    components.append(
        CostComponent(
            name="blockchain_network_fee",
            category="network",
            amount=Decimal("0"),
            currency="USD",
            status=ComponentStatus.NOT_APPLICABLE,
            source_type=SourceType.CONFIGURED_ASSUMPTION,
            source_name="manual_fees",
            freshness_status="not_applicable",
            notes="Default CEX withdrawal route charges exchange withdrawal fee only; no extra wallet-originated transfer is modeled.",
        )
    )

    off_cfg = manual_fees["stablecoin_offramp"][receiver_scenario]["fee_usd"]
    off_ramp = scenario_decimal_map(off_cfg)
    components.append(_cfg_component("receiver_offramp_fee", "receiver", off_ramp["base"], "USD", off_cfg))

    sender_required: dict[str, Decimal | None] = {}
    total_cost: dict[str, Decimal | None] = {}
    receiver_usd: dict[str, Decimal | None] = {}
    receiver_usdc: dict[str, Decimal | None] = {}
    effective: dict[str, Decimal | None] = {}
    critical_missing = 0
    if not fill.is_fully_filled:
        critical_missing += 1
        warnings.append(f"Insufficient order-book liquidity; unfilled USDC {fill.unfilled_quantity}.")
    if fee_rate is None:
        critical_missing += 1
        warnings.append("Exchange trading fee is missing; route is partial and non-rankable.")
    if withdrawal_usdc is None:
        critical_missing += 1
        warnings.append("Exchange withdrawal fee is missing; route is partial and non-rankable.")

    for scenario in SCENARIOS:
        if not fill.is_fully_filled or trading_fee_twd is None or withdrawal_usd is None:
            sender_required[scenario] = None
            total_cost[scenario] = None
            effective[scenario] = None
        else:
            sender_required[scenario] = fill.total_quote_cost + trading_fee_twd
            converted_fees_twd = withdrawal_usd * reference_mid + off_ramp[scenario] * reference_mid
            total_cost_twd = sender_required[scenario] + converted_fees_twd - reference_twd
            total_cost[scenario] = total_cost_twd / reference_mid
            effective[scenario] = total_cost[scenario] / payment_amount_usd
        if withdrawal_usdc is None:
            receiver_usdc[scenario] = None
            receiver_usd[scenario] = None
        else:
            received_usdc = target_usdc - withdrawal_usdc
            receiver_usdc[scenario] = received_usdc if receiver_scenario == "supplier_accepts_usdc" else None
            market_value = received_usdc * (usdc_price or Decimal("1"))
            receiver_usd[scenario] = market_value - off_ramp[scenario] if receiver_scenario == "supplier_requires_usd" else None

    blockchain_time, end_to_end = stablecoin_settlement_time(manual_fees, network, receiver_scenario)
    confidence = score_route(
        components=components,
        observed_times=observed_times,
        critical_missing=critical_missing,
        insufficient_liquidity=not fill.is_fully_filled,
        assumptions=assumptions,
    )
    is_rankable = critical_missing == 0 and confidence.confidence_level != "insufficient" and total_cost["base"] is not None
    display_name = ex_cfg.get("display_name", exchange_key.upper())
    network_name = "Ethereum" if network == "ethereum" else "Base"
    receiver_label = "USDC" if receiver_scenario == "supplier_accepts_usdc" else "USD"
    return RouteResult(
        route_id=f"{exchange_key}_{network}_{receiver_scenario}_{quantity_mode}_{int(payment_amount_usd)}",
        route_name=f"{display_name} -> USDC -> {network_name} -> {receiver_label}",
        route_type="stablecoin",
        exchange=exchange_key,
        network=network,
        receiver_scenario=receiver_scenario,
        quantity_mode=quantity_mode,
        payment_amount_usd=payment_amount_usd,
        sender_required_twd=ScenarioAmounts(**sender_required),
        total_cost_usd=ScenarioAmounts(**total_cost),
        effective_cost_rate=ScenarioAmounts(**effective),
        receiver_amount_usd=ScenarioAmounts(**receiver_usd),
        receiver_amount_usdc=ScenarioAmounts(**receiver_usdc),
        settlement_time=end_to_end,
        blockchain_confirmation_estimate=blockchain_time,
        end_to_end_settlement_estimate=end_to_end,
        cost_components=components,
        confidence_score=confidence.confidence_score,
        confidence_level=confidence.confidence_level,
        confidence_breakdown=confidence.confidence_breakdown,
        confidence_warnings=confidence.confidence_warnings,
        data_status="complete" if critical_missing == 0 else "partial",
        is_rankable=is_rankable,
        warnings=warnings + confidence.confidence_warnings,
        route_steps=["TWD funding", "USDC purchase", "Exchange withdrawal", "Blockchain settlement"]
        + (["Optional receiver off-ramp"] if receiver_scenario == "supplier_requires_usd" else []),
        calculated_at=calculated_at,
        details={
            "target_usdc": target_usdc,
            "quantity_mode": quantity_mode,
            "best_ask": fill.best_ask,
            "filled_quantity": fill.filled_quantity,
            "unfilled_quantity": fill.unfilled_quantity,
            "vwap": fill.volume_weighted_average_price,
            "slippage_bps": fill.slippage_bps,
            "trading_fee_twd": trading_fee_twd,
            "trading_fee_usd": trading_fee_usd,
            "trading_fee_usdc": trading_fee_usdc,
            "receiver_market_value_is_estimate": True,
        },
    )
