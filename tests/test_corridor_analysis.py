from stable_route.demand.corridor_analysis import analyze_trade_corridor


def test_trade_values_are_not_payment_volume():
    rows = analyze_trade_corridor(
        [
            {"period": "2023", "origin_country": "Taiwan", "destination_country": "United States", "trade_direction": "exports", "value_usd": "100", "product_category": "All", "source": "s"},
            {"period": "2024", "origin_country": "Taiwan", "destination_country": "United States", "trade_direction": "exports", "value_usd": "120", "product_category": "All", "source": "s"},
        ],
        "2026-06-19T00:00:00Z",
    )
    assert rows[0]["is_payment_volume"] is False
    assert rows[1]["yoy_growth_percent"] == 20
