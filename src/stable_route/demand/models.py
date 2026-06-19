"""Demand evidence models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import field_validator, model_validator

from stable_route.models.common import StableRouteModel


class ReliabilityLevel(StrEnum):
    PRIMARY_OFFICIAL = "primary_official"
    PRIMARY_COMMERCIAL = "primary_commercial"
    ESTABLISHED_AGGREGATOR = "established_aggregator"
    PUBLIC_USER_GENERATED = "public_user_generated"
    MANUAL_PROXY = "manual_proxy"


class DirectnessLevel(StrEnum):
    DIRECT = "direct"
    STRONG_PROXY = "strong_proxy"
    WEAK_PROXY = "weak_proxy"
    CONTEXT_ONLY = "context_only"


class EvidenceItem(StableRouteModel):
    """A normalized evidence item tied to a research question and claim."""

    evidence_id: str
    research_question: str
    claim: str
    metric: str
    value: Decimal | str | None
    unit: str
    period: str | None
    geography: str
    target_customer_relevance: str
    source_id: str
    source_url: str | None
    source_type: str
    reliability_level: ReliabilityLevel
    directness: DirectnessLevel
    freshness: str
    limitations: str
    collected_at: datetime

    @field_validator("value", mode="before")
    @classmethod
    def decimal_when_numeric(cls, value: Any) -> Any:
        """Convert numeric values to Decimal while allowing text values."""
        if value is None or isinstance(value, str) and not value.replace(".", "", 1).isdigit():
            return value
        return Decimal(str(value))


class EvidenceStrength(StableRouteModel):
    """Explainable evidence-strength score."""

    evidence_id: str
    evidence_strength_score: Decimal
    evidence_strength_level: str
    score_breakdown: dict[str, Decimal]
    limitations: str


class DemandSource(StableRouteModel):
    """Source registry entry."""

    source_id: str
    name: str
    owner: str
    category: str
    source_url: str | None
    access_method: str
    format: str
    update_frequency: str
    collection_frequency: str
    official_status: str
    reliability_level: ReliabilityLevel
    terms_review_status: str
    robots_review_status: str
    requires_manual_import: bool
    enabled: bool
    notes: str

    @model_validator(mode="after")
    def validate_scraping_policy(self) -> "DemandSource":
        """Reject enabled automatic scraping when terms are not approved."""
        if self.enabled and self.terms_review_status == "review_required" and self.access_method not in {"manual_import", "manual_fixture", "none"}:
            raise ValueError(f"{self.source_id} cannot be automatically collected before terms review")
        return self
