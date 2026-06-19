"""Evidence strength scoring."""

from __future__ import annotations

from decimal import Decimal

from stable_route.demand.models import DirectnessLevel, EvidenceItem, EvidenceStrength, ReliabilityLevel


RELIABILITY = {
    ReliabilityLevel.PRIMARY_OFFICIAL: Decimal("35"),
    ReliabilityLevel.PRIMARY_COMMERCIAL: Decimal("30"),
    ReliabilityLevel.ESTABLISHED_AGGREGATOR: Decimal("26"),
    ReliabilityLevel.MANUAL_PROXY: Decimal("18"),
    ReliabilityLevel.PUBLIC_USER_GENERATED: Decimal("14"),
}
DIRECTNESS = {
    DirectnessLevel.DIRECT: Decimal("30"),
    DirectnessLevel.STRONG_PROXY: Decimal("23"),
    DirectnessLevel.WEAK_PROXY: Decimal("14"),
    DirectnessLevel.CONTEXT_ONLY: Decimal("8"),
}


def level(score: Decimal) -> str:
    """Return evidence-strength level."""
    if score >= 80:
        return "strong"
    if score >= 60:
        return "moderate"
    if score >= 40:
        return "weak"
    return "contextual_only"


def score_evidence(item: EvidenceItem) -> EvidenceStrength:
    """Score one evidence item deterministically."""
    reliability = RELIABILITY[item.reliability_level]
    directness = DIRECTNESS[item.directness]
    freshness = Decimal("20") if item.freshness in {"current", "recent"} else Decimal("12")
    reproducibility = Decimal("15") if item.source_url else Decimal("8")
    score = reliability + directness + freshness + reproducibility
    return EvidenceStrength(
        evidence_id=item.evidence_id,
        evidence_strength_score=score,
        evidence_strength_level=level(score),
        score_breakdown={
            "source_reliability": reliability,
            "directness_to_target_customer": directness,
            "freshness": freshness,
            "reproducibility": reproducibility,
        },
        limitations=item.limitations,
    )
