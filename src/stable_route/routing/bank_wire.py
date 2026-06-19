"""Traditional bank-wire route calculator."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from stable_route.fees.bank_fee_normalizer import scenario_decimal_map
from stable_route.models.fees import ComponentStatus, CostComponent, SourceType
from stable_route.models.routes import RouteResult, ScenarioAmounts
from stable_route.models.scenarios import SCENARIOS
from stable_route.routing.confidence import score_route
from stable_route.routing.settlement_time import bank_settlement_time


def _component(name: str, amount: Decimal | None, currency: str, cfg: dict[str, Any], notes: str | None = None) -> CostComponent:
    return CostComponent(
        name=name,
        category="bank_wire",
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


def calculate_bank_wire_route(payment_amount_usd: Decimal, fx_quote: dict[str, Any] | None, manual_fees: dict[str, Any], calculated_at: datetime) -> RouteResult:
    """Calculate the generic Taiwan bank-wire benchmark."""
    cfg = manual_fees["bank_wire_defaults"]
    warnings: list[str] = ["Generic bank-wire benchmark; bank-specific fees may vary."]
    components: list[CostComponent] = []
    assumptions = ["variable correspondent/beneficiary fee"]
    fx_markup: dict[str, Decimal | None] = {}
    sender_twd: dict[str, Decimal | None] = {}
    reference_mid = None
    sell_rate = None

    if fx_quote:
        reference_mid = Decimal(str(fx_quote["mid_rate"]))
        sell_rate = Decimal(str(fx_quote["sell_rate"]))
        fx_markup_usd = (payment_amount_usd * sell_rate - payment_amount_usd * reference_mid) / reference_mid
        for scenario in SCENARIOS:
            fx_markup[scenario] = fx_markup_usd
            sender_twd[scenario] = payment_amount_usd * sell_rate
        components.append(
            CostComponent(
                name="fx_markup",
                category="bank_wire",
                amount=fx_markup_usd,
                currency="USD",
                status=ComponentStatus.KNOWN,
                source_type=SourceType.LIVE_API,
                source_name=fx_quote.get("source"),
                source_url=fx_quote.get("source_url"),
                observed_at=datetime.fromisoformat(fx_quote["collected_at"].replace("Z", "+00:00")),
                freshness_status="observed",
                notes="Calculated from observed sell rate versus midpoint using observed_sell_rate.",
            )
        )
    else:
        reference_mid = Decimal("1")
        bps = scenario_decimal_map(cfg["fx_markup_bps"])
        for scenario in SCENARIOS:
            fx_markup[scenario] = payment_amount_usd * bps[scenario] / Decimal("10000") if bps[scenario] is not None else None
            sender_twd[scenario] = None
        components.append(_component("fx_markup", fx_markup["base"], "USD", cfg["fx_markup_bps"], "Calculated using configured_bps_proxy."))
        warnings.append("Observed FX quote missing; configured FX markup proxy used.")
        assumptions.append("FX proxy instead of observed sell rate")

    handling = scenario_decimal_map(cfg["bank_handling_fee_usd"])
    cable = scenario_decimal_map(cfg["cable_fee_usd"])
    correspondent = scenario_decimal_map(cfg["correspondent_and_beneficiary_fee_usd"])
    components.extend(
        [
            _component("bank_handling_fee", handling["base"], "USD", cfg["bank_handling_fee_usd"]),
            _component("cable_fee", cable["base"], "USD", cfg["cable_fee_usd"]),
            _component("correspondent_bank_fee", correspondent["base"], "USD", cfg["correspondent_and_beneficiary_fee_usd"]),
            _component("beneficiary_bank_fee", Decimal("0"), "USD", {"status": "not_applicable", "source_type": "configured_assumption", "notes": "Combined with correspondent fee proxy."}),
        ]
    )

    totals: dict[str, Decimal | None] = {}
    receivers: dict[str, Decimal | None] = {}
    effective: dict[str, Decimal | None] = {}
    for scenario in SCENARIOS:
        parts = [fx_markup[scenario], handling[scenario], cable[scenario], correspondent[scenario]]
        totals[scenario] = sum(part for part in parts if part is not None) if all(part is not None for part in parts) else None
        receivers[scenario] = payment_amount_usd - correspondent[scenario] if correspondent[scenario] is not None else None
        effective[scenario] = totals[scenario] / payment_amount_usd if totals[scenario] is not None else None

    missing = sum(1 for component in components if component.status == ComponentStatus.MISSING)
    observed_at = [datetime.fromisoformat(fx_quote["collected_at"].replace("Z", "+00:00"))] if fx_quote else []
    confidence = score_route(components=components, observed_times=observed_at, noncritical_missing=missing, assumptions=assumptions)
    settlement = bank_settlement_time(manual_fees)
    is_rankable = confidence.confidence_level != "insufficient" and totals["base"] is not None
    return RouteResult(
        route_id=f"bank_wire_{int(payment_amount_usd)}",
        route_name="Taiwan Bank Wire",
        route_type="traditional",
        payment_amount_usd=payment_amount_usd,
        sender_required_twd=ScenarioAmounts(**sender_twd),
        total_cost_usd=ScenarioAmounts(**totals),
        effective_cost_rate=ScenarioAmounts(**effective),
        receiver_amount_usd=ScenarioAmounts(**receivers),
        receiver_amount_usdc=ScenarioAmounts(),
        settlement_time=settlement,
        end_to_end_settlement_estimate=settlement,
        cost_components=components,
        confidence_score=confidence.confidence_score,
        confidence_level=confidence.confidence_level,
        confidence_breakdown=confidence.confidence_breakdown,
        confidence_warnings=confidence.confidence_warnings,
        data_status="complete" if missing == 0 else "partial",
        is_rankable=is_rankable,
        warnings=warnings + confidence.confidence_warnings,
        route_steps=["TWD funding", "Bank FX conversion", "International wire", "Correspondent/beneficiary bank processing"],
        calculated_at=calculated_at,
        details={"fx_method": "observed_sell_rate" if fx_quote else "configured_bps_proxy"},
    )
