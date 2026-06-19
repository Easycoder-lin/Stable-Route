from stable_route.demand.competitor_pricing import normalize_competitor_pricing


def test_adjacent_payment_provider_not_direct_competitor():
    rows = normalize_competitor_pricing([{"provider": "Wise", "comparability_level": "adjacent"}])
    assert rows[0]["is_direct_competitor"] is False
