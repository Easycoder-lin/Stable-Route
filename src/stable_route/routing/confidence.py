"""Explainable route confidence scoring."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from stable_route.models.fees import ComponentStatus, CostComponent, SourceType
from stable_route.models.routes import ConfidenceResult


def _level(score: Decimal) -> str:
    if score >= 80:
        return "high"
    if score >= 60:
        return "medium"
    if score >= 40:
        return "low"
    return "insufficient"


def score_route(
    *,
    components: list[CostComponent],
    observed_times: list[datetime | None],
    critical_missing: int = 0,
    noncritical_missing: int = 0,
    insufficient_liquidity: bool = False,
    assumptions: list[str] | None = None,
) -> ConfidenceResult:
    """Score confidence from completeness, freshness, reliability, and assumptions."""
    assumptions = assumptions or []
    warnings: list[str] = []
    if insufficient_liquidity:
        return ConfidenceResult(
            confidence_score=Decimal("0"),
            confidence_level="insufficient",
            confidence_breakdown={
                "data_completeness": Decimal("0"),
                "data_freshness": Decimal("0"),
                "source_reliability": Decimal("0"),
                "assumption_burden": Decimal("0"),
            },
            confidence_warnings=["insufficient order-book liquidity"],
        )

    completeness = Decimal("40") - Decimal(critical_missing * 20) - Decimal(noncritical_missing * 5)
    completeness = max(Decimal("0"), completeness)
    if critical_missing:
        warnings.append("critical route component is missing")
    if noncritical_missing:
        warnings.append("non-critical route component is missing")

    now = datetime.now(timezone.utc)
    freshness = Decimal("25")
    for observed in observed_times:
        if observed is None:
            freshness -= Decimal("3")
            continue
        age_seconds = (now - observed.astimezone(timezone.utc)).total_seconds()
        if age_seconds > 24 * 3600:
            freshness -= Decimal("8")
            warnings.append("input snapshot is stale")
        elif age_seconds > 15 * 60:
            freshness -= Decimal("2")
    freshness = max(Decimal("0"), freshness)

    reliability = Decimal("20")
    for component in components:
        if component.source_type in {SourceType.PUBLIC_PROXY, SourceType.CONFIGURED_ASSUMPTION}:
            reliability -= Decimal("1")
        if component.source_type == SourceType.MISSING:
            reliability -= Decimal("3")
    reliability = max(Decimal("0"), reliability)

    burden = Decimal("15") - Decimal(len(assumptions) * 2)
    for component in components:
        if component.status in {ComponentStatus.ESTIMATED, ComponentStatus.VARIABLE}:
            burden -= Decimal("1")
    burden = max(Decimal("0"), burden)
    warnings.extend(assumptions)
    score = max(Decimal("0"), min(Decimal("100"), completeness + freshness + reliability + burden))
    return ConfidenceResult(
        confidence_score=score.quantize(Decimal("0.01")),
        confidence_level=_level(score),
        confidence_breakdown={
            "data_completeness": completeness,
            "data_freshness": freshness,
            "source_reliability": reliability,
            "assumption_burden": burden,
        },
        confidence_warnings=warnings,
    )
