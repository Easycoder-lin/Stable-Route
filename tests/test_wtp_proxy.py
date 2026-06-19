from copy import deepcopy
from decimal import Decimal

import pytest

from stable_route.config import load_yaml
from stable_route.demand.wtp_proxy import calculate_wtp, sensitivity_analysis, unit_economics


def test_wtp_formula_and_negative_rejection():
    assumptions = load_yaml(__import__("pathlib").Path("config/wtp_assumptions.yaml"))
    rows = calculate_wtp(assumptions)
    base = next(row for row in rows if row["scenario"] == "base_sme")
    assert base["monthly_payment_volume_usd"] == Decimal("100000")
    assert base["route_saving_twd"] == Decimal("3150.0")
    bad = deepcopy(assumptions)
    bad["scenarios"]["base_sme"]["payments_per_month"] = -1
    with pytest.raises(ValueError):
        calculate_wtp(bad)


def test_sensitivity_monotonic_and_unit_economics():
    assumptions = load_yaml(__import__("pathlib").Path("config/wtp_assumptions.yaml"))
    rows = [row for row in sensitivity_analysis(assumptions) if row["sensitivity_type"] == "route_saving_bps"]
    assert rows[0]["estimated_wtp_twd"] < rows[-1]["estimated_wtp_twd"]
    unit = unit_economics(assumptions)[0]
    assert unit["break_even_customer_count"] > 0
