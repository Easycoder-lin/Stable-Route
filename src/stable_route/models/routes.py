"""Route result models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from stable_route.models.common import StableRouteModel
from stable_route.models.fees import CostComponent


class ScenarioAmounts(StableRouteModel):
    """Low/base/high route values."""

    low: Decimal | None = None
    base: Decimal | None = None
    high: Decimal | None = None


class ConfidenceResult(StableRouteModel):
    """Explainable route confidence score."""

    confidence_score: Decimal
    confidence_level: str
    confidence_breakdown: dict[str, Decimal]
    confidence_warnings: list[str]


class RouteResult(StableRouteModel):
    """A calculated route comparison result."""

    route_id: str
    route_name: str
    route_type: str
    exchange: str | None = None
    network: str | None = None
    receiver_scenario: str | None = None
    quantity_mode: str | None = None
    payment_amount_usd: Decimal
    sender_required_twd: ScenarioAmounts
    total_cost_usd: ScenarioAmounts
    effective_cost_rate: ScenarioAmounts
    receiver_amount_usd: ScenarioAmounts
    receiver_amount_usdc: ScenarioAmounts
    settlement_time: ScenarioAmounts
    blockchain_confirmation_estimate: ScenarioAmounts | None = None
    end_to_end_settlement_estimate: ScenarioAmounts | None = None
    cost_components: list[CostComponent]
    confidence_score: Decimal
    confidence_level: str
    confidence_breakdown: dict[str, Decimal]
    confidence_warnings: list[str]
    data_status: str
    is_rankable: bool
    warnings: list[str]
    route_steps: list[str]
    skipped_reason: str | None = None
    calculated_at: datetime
    details: dict[str, Any] | None = None

    def csv_row(self) -> dict[str, Any]:
        """Return the required flat CSV row."""
        return {
            "route_id": self.route_id,
            "route_name": self.route_name,
            "route_type": self.route_type,
            "exchange": self.exchange,
            "network": self.network,
            "receiver_scenario": self.receiver_scenario,
            "quantity_mode": self.quantity_mode,
            "payment_amount_usd": self.payment_amount_usd,
            "sender_required_twd_low": self.sender_required_twd.low,
            "sender_required_twd_base": self.sender_required_twd.base,
            "sender_required_twd_high": self.sender_required_twd.high,
            "total_cost_usd_low": self.total_cost_usd.low,
            "total_cost_usd_base": self.total_cost_usd.base,
            "total_cost_usd_high": self.total_cost_usd.high,
            "effective_cost_rate_low": self.effective_cost_rate.low,
            "effective_cost_rate_base": self.effective_cost_rate.base,
            "effective_cost_rate_high": self.effective_cost_rate.high,
            "receiver_amount_usd_low": self.receiver_amount_usd.low,
            "receiver_amount_usd_base": self.receiver_amount_usd.base,
            "receiver_amount_usd_high": self.receiver_amount_usd.high,
            "receiver_amount_usdc_low": self.receiver_amount_usdc.low,
            "receiver_amount_usdc_base": self.receiver_amount_usdc.base,
            "receiver_amount_usdc_high": self.receiver_amount_usdc.high,
            "settlement_time_low": self.settlement_time.low,
            "settlement_time_base": self.settlement_time.base,
            "settlement_time_high": self.settlement_time.high,
            "confidence_score": self.confidence_score,
            "confidence_level": self.confidence_level,
            "data_status": self.data_status,
            "is_rankable": self.is_rankable,
            "warnings": self.warnings,
            "calculated_at": self.calculated_at,
        }
