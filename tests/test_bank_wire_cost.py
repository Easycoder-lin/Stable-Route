from datetime import datetime, timezone
from decimal import Decimal

from stable_route.fees.loader import load_manual_fees
from stable_route.routing.bank_wire import calculate_bank_wire_route

from route_test_helpers import sample_fx_quote


def test_bank_fx_markup_from_observed_sell_rate():
    route = calculate_bank_wire_route(Decimal("10000"), sample_fx_quote(), load_manual_fees(), datetime.now(timezone.utc))
    assert route.details["fx_method"] == "observed_sell_rate"
    assert route.total_cost_usd.base == Decimal("183.9344262295081967213114754")


def test_bank_fx_proxy_used_only_without_observed_quote():
    route = calculate_bank_wire_route(Decimal("10000"), None, load_manual_fees(), datetime.now(timezone.utc))
    assert route.details["fx_method"] == "configured_bps_proxy"
    assert route.total_cost_usd.base == Decimal("30")


def test_bank_total_excludes_invoice_principal_and_receiver_deduction():
    route = calculate_bank_wire_route(Decimal("10000"), sample_fx_quote(), load_manual_fees(), datetime.now(timezone.utc))
    assert route.total_cost_usd.base < Decimal("10000")
    assert route.receiver_amount_usd.base == Decimal("9980")
