from datetime import datetime, timedelta, timezone
from decimal import Decimal

from stable_route.models.fees import ComponentStatus, CostComponent, SourceType
from stable_route.routing.comparison import build_rankings
from stable_route.routing.confidence import score_route


def test_confidence_decreases_with_stale_or_missing_data():
    component = CostComponent(
        name="fee",
        category="test",
        amount=None,
        currency="USD",
        status=ComponentStatus.MISSING,
        source_type=SourceType.MISSING,
    )
    fresh = score_route(components=[], observed_times=[datetime.now(timezone.utc)])
    stale = score_route(
        components=[component],
        observed_times=[datetime.now(timezone.utc) - timedelta(days=2)],
        critical_missing=1,
        assumptions=["missing exchange fee"],
    )
    assert stale.confidence_score < fresh.confidence_score


def test_route_rankings_exclude_incomplete_routes():
    from datetime import datetime
    from stable_route.models.routes import RouteResult, ScenarioAmounts

    complete = RouteResult(
        route_id="a",
        route_name="A",
        route_type="traditional",
        payment_amount_usd=Decimal("1000"),
        sender_required_twd=ScenarioAmounts(base=Decimal("1")),
        total_cost_usd=ScenarioAmounts(base=Decimal("10"), high=Decimal("12")),
        effective_cost_rate=ScenarioAmounts(base=Decimal("0.01")),
        receiver_amount_usd=ScenarioAmounts(base=Decimal("990")),
        receiver_amount_usdc=ScenarioAmounts(),
        settlement_time=ScenarioAmounts(base=Decimal("1")),
        cost_components=[],
        confidence_score=Decimal("80"),
        confidence_level="high",
        confidence_breakdown={},
        confidence_warnings=[],
        data_status="complete",
        is_rankable=True,
        warnings=[],
        route_steps=[],
        calculated_at=datetime.now(timezone.utc),
    )
    incomplete = complete.model_copy(update={"route_id": "b", "is_rankable": False, "data_status": "partial"})
    rankings = build_rankings([complete, incomplete])
    assert [entry["route_id"] for entry in rankings["lowest_base_cost"]] == ["a"]
