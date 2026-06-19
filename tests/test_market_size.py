from decimal import Decimal

from stable_route.demand.market_size import market_size_scenarios, sme_market_context


def test_sme_counts_are_context_not_customer_counts():
    rows = sme_market_context(
        [{"year": "2024", "total_sme_count": "1000", "sme_employment": "1", "industry": "x", "industry_sme_count": "10", "industry_share": "0.01", "source_page_or_table": "t", "source_url": "u"}],
        "2026-06-19T00:00:00Z",
    )
    assert rows[0]["is_customer_count"] is False


def test_market_size_assumptions_and_arr():
    wtp = [{"scenario": "base_sme", "recommended_test_price_twd": Decimal("1000")}]
    assumptions = {"market_size": {"sam_proxy_percentages": {"base": 1}, "som_customer_counts": [10]}}
    rows = market_size_scenarios(Decimal("1000"), wtp, assumptions)
    assert any(row["data_type"] == "configured_assumption" for row in rows)
    assert any(row.get("arr_twd") == Decimal("120000") for row in rows)
