"""Fee and cost component models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import model_validator

from stable_route.models.common import StableRouteModel


class ComponentStatus(StrEnum):
    """Cost component status values."""

    KNOWN = "known"
    ESTIMATED = "estimated"
    VARIABLE = "variable"
    MISSING = "missing"
    NOT_APPLICABLE = "not_applicable"


class SourceType(StrEnum):
    """Cost component source-type values."""

    LIVE_API = "live_api"
    OFFICIAL_STATIC = "official_static"
    MANUAL_OFFICIAL = "manual_official"
    PUBLIC_PROXY = "public_proxy"
    CONFIGURED_ASSUMPTION = "configured_assumption"
    FIXTURE = "fixture"
    MISSING = "missing"


class CostComponent(StableRouteModel):
    """A transparent route-cost component."""

    name: str
    category: str
    amount: Decimal | None
    currency: str
    status: ComponentStatus
    source_type: SourceType
    source_name: str | None = None
    source_url: str | None = None
    observed_at: datetime | None = None
    effective_date: str | None = None
    freshness_status: str = "unknown"
    notes: str | None = None

    @model_validator(mode="after")
    def validate_missing_amount(self) -> "CostComponent":
        """Ensure missing values stay missing and zero is explicitly justified."""
        if self.status == ComponentStatus.MISSING and self.amount is not None:
            raise ValueError("missing components must not have an amount")
        if self.amount == 0 and self.status not in {
            ComponentStatus.KNOWN,
            ComponentStatus.NOT_APPLICABLE,
            ComponentStatus.ESTIMATED,
        }:
            raise ValueError("zero amount must be explicitly known, estimated, or not applicable")
        return self
