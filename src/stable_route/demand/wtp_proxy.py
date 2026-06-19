"""Willingness-to-pay proxy and unit-economics calculations."""

from __future__ import annotations

from decimal import Decimal
from typing import Any


def _d(value: Any) -> Decimal:
    return Decimal(str(value))


def validate_non_negative(data: dict[str, Any]) -> None:
    """Reject negative numeric WTP assumptions."""
    for key, value in data.items():
        if isinstance(value, dict):
            validate_non_negative(value)
        elif isinstance(value, (int, float, Decimal)):
            if _d(value) < 0:
                raise ValueError(f"negative assumption rejected: {key}")


def calculate_wtp(assumptions: dict[str, Any]) -> list[dict[str, Any]]:
    """Calculate value-based pricing proxy scenarios."""
    validate_non_negative(assumptions)
    shared = assumptions["shared"]
    usd_twd = _d(shared["usd_twd_rate"])
    hourly_labor = _d(shared["monthly_labor_cost_twd"]) / _d(shared["working_hours_per_month"])
    rows = []
    for scenario, cfg in assumptions["scenarios"].items():
        volume = _d(cfg["payments_per_month"]) * _d(cfg["average_payment_usd"])
        route_saving = volume * _d(cfg["route_saving_bps"]) / Decimal("10000") * usd_twd
        time_saving = _d(cfg["payments_per_month"]) * _d(cfg["minutes_saved_per_payment"]) / Decimal("60") * hourly_labor
        hidden_fee = _d(cfg["hidden_fee_events_avoided"]) * _d(cfg["hidden_fee_usd"]) * usd_twd
        economic_value = route_saving + time_saving + hidden_fee
        wtp = economic_value * _d(cfg["value_capture_rate"])
        rows.append(
            {
                "scenario": scenario,
                "monthly_payment_volume_usd": volume,
                "route_saving_twd": route_saving,
                "time_saving_twd": time_saving,
                "avoided_hidden_fee_twd": hidden_fee,
                "monthly_economic_value_twd": economic_value,
                "value_capture_rate": _d(cfg["value_capture_rate"]),
                "estimated_wtp_twd": wtp,
                "recommended_test_price_twd": wtp.quantize(Decimal("1")),
                "status": "public_data_proxy",
                "limitation": "Estimated willingness to pay proxy, not observed customer intent.",
            }
        )
    return rows


def sensitivity_analysis(assumptions: dict[str, Any]) -> list[dict[str, Any]]:
    """Run deterministic sensitivity scenarios."""
    rows = []
    base = assumptions["scenarios"]["base_sme"].copy()
    for route_bps in [5, 10, 15, 25]:
        modified = {**assumptions, "scenarios": {"base_sme": {**base, "route_saving_bps": route_bps}}}
        rows.append({"sensitivity_type": "route_saving_bps", "value": route_bps, **calculate_wtp(modified)[0]})
    for payments in [5, 10, 20, 40]:
        modified = {**assumptions, "scenarios": {"base_sme": {**base, "payments_per_month": payments}}}
        rows.append({"sensitivity_type": "payments_per_month", "value": payments, **calculate_wtp(modified)[0]})
    for amount in [5000, 10000, 20000]:
        modified = {**assumptions, "scenarios": {"base_sme": {**base, "average_payment_usd": amount}}}
        rows.append({"sensitivity_type": "average_payment_usd", "value": amount, **calculate_wtp(modified)[0]})
    for capture in ["0.10", "0.20", "0.30"]:
        modified = {**assumptions, "scenarios": {"base_sme": {**base, "value_capture_rate": capture}}}
        rows.append({"sensitivity_type": "value_capture_rate", "value": capture, **calculate_wtp(modified)[0]})
    return rows


def unit_economics(assumptions: dict[str, Any]) -> list[dict[str, Any]]:
    """Calculate simple planning-unit economics."""
    cfg = assumptions["unit_economics"]
    revenue = _d(cfg["monthly_price_twd"]) * _d(cfg["customer_count"])
    variable = _d(cfg["support_cost_per_customer_twd"]) * _d(cfg["customer_count"]) + _d(cfg["monthly_data_api_cost_twd"])
    fixed = _d(cfg["monthly_hosting_cost_twd"]) + _d(cfg["manual_data_maintenance_hours"]) * _d(cfg["hourly_labor_cost_twd"])
    contribution = revenue - variable - fixed
    gross_margin = contribution / revenue if revenue else Decimal("0")
    per_customer_margin = _d(cfg["monthly_price_twd"]) - _d(cfg["support_cost_per_customer_twd"])
    break_even = (fixed + _d(cfg["monthly_data_api_cost_twd"])) / per_customer_margin if per_customer_margin > 0 else None
    return [
        {
            "monthly_revenue_twd": revenue,
            "monthly_variable_cost_twd": variable,
            "monthly_fixed_cost_twd": fixed,
            "contribution_margin_twd": contribution,
            "gross_margin": gross_margin,
            "break_even_customer_count": break_even,
            "status": "planning_model",
            "limitation": "Planning sketch only; not production cost evidence.",
        }
    ]
