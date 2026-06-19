from decimal import Decimal

from dashboard.services.data_loader import load_dashboard_data
from dashboard.services.demand_view_model import adjusted_wtp, claim_rows, evidence_cards, wtp_rows


def test_demand_view_model_outputs_and_claim_wording():
    data = load_dashboard_data("demo")
    cards = evidence_cards(data["demand_summary"])
    assert cards
    claims = claim_rows(data["claim_validation"])
    wtp_claim = next(row for row in claims if row["Claim"] == "customers_will_pay")
    assert wtp_claim["Status"] == "proxy_only"
    assert "may rationally pay" in wtp_claim["Allowed Wording"]
    assert "Customers are willing" not in wtp_claim["Allowed Wording"]


def test_wtp_display_and_in_memory_adjustment_does_not_write_config():
    data = load_dashboard_data("demo")
    before = __import__("pathlib").Path("config/wtp_assumptions.yaml").read_text(encoding="utf-8")
    rows = wtp_rows(data["wtp_proxy"])
    assert rows
    adjusted = adjusted_wtp({}, route_saving_bps=10, payments_per_month=10, average_payment_usd=10000, minutes_saved=20, value_capture_rate=0.2)
    assert adjusted["estimated_wtp_twd"] > Decimal("0")
    after = __import__("pathlib").Path("config/wtp_assumptions.yaml").read_text(encoding="utf-8")
    assert before == after
