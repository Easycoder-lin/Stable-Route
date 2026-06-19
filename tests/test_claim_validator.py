from stable_route.demand.claim_validator import validate_claims
from stable_route.demand.evidence_strength import score_evidence
from stable_route.demand.models import EvidenceItem
from stable_route.models.common import utc_now


def _item(evidence_id, source_type, reliability, directness):
    return EvidenceItem(
        evidence_id=evidence_id,
        research_question="RQ",
        claim="claim",
        metric="metric",
        value=1,
        unit="count",
        period="2024",
        geography="Taiwan",
        target_customer_relevance="proxy",
        source_id=evidence_id,
        source_url="https://example.test",
        source_type=source_type,
        reliability_level=reliability,
        directness=directness,
        freshness="recent",
        limitations="limitation",
        collected_at=utc_now(),
    )


def test_strength_deterministic_and_government_scores_higher():
    official = _item("a", "sme_market", "primary_official", "context_only")
    comment = _item("b", "public_user_feedback", "public_user_generated", "weak_proxy")
    assert score_evidence(official).evidence_strength_score > score_evidence(comment).evidence_strength_score
    assert score_evidence(official).evidence_strength_score == score_evidence(official).evidence_strength_score


def test_weak_proxies_cannot_validate_purchase_intent():
    claims = validate_claims([_item("a", "wtp_proxy", "manual_proxy", "weak_proxy").model_dump(mode="json")])
    assert claims["customers_will_pay"]["status"] == "proxy_only"
