from decimal import Decimal

from dashboard.services.data_loader import load_dashboard_data
from dashboard.services.route_view_model import compatible_routes, filter_routes, recommendation_cards, route_csv_download, route_table


def test_route_filters_compatible_receiver_scenarios():
    routes = load_dashboard_data("demo")["routes"]
    filtered = compatible_routes(routes, "supplier_accepts_usdc")
    assert all(route["route_type"] == "traditional" or route["receiver_scenario"] == "supplier_accepts_usdc" for route in filtered)


def test_partial_routes_excluded_from_recommendations():
    routes = load_dashboard_data("demo")["routes"]
    cards = recommendation_cards(routes)
    assert cards
    assert all(route["data_status"] == "complete" for route in cards.values())
    assert all(route["confidence_level"] != "insufficient" for route in cards.values())


def test_route_table_and_download_only_visible_rows():
    routes = filter_routes(load_dashboard_data("demo")["routes"], amount=1000, receiver_scenario="supplier_requires_usd")
    rows = route_table(routes)
    csv_text = route_csv_download(rows)
    assert "bank_wire_1000" in csv_text
    assert "50000" not in csv_text


def test_bank_and_usdc_receiver_not_mixed_in_filtered_usdc_view():
    routes = filter_routes(load_dashboard_data("demo")["routes"], amount=1000, receiver_scenario="supplier_accepts_usdc")
    assert all(route["route_type"] == "traditional" or route["receiver_scenario"] == "supplier_accepts_usdc" for route in routes)
