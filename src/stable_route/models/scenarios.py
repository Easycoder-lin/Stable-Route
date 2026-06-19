"""Scenario value models for low/base/high route assumptions."""

from __future__ import annotations

from decimal import Decimal

from pydantic import field_validator, model_validator

from stable_route.models.common import StableRouteModel


SCENARIOS = ("low", "base", "high")


class ScenarioValue(StableRouteModel):
    """Low/base/high value with source metadata."""

    low: Decimal | None = None
    base: Decimal | None = None
    high: Decimal | None = None
    unit: str
    status: str
    source_type: str
    source_url: str | None = None
    reviewed_at: str | None = None
    notes: str | None = None

    @field_validator("low", "base", "high", mode="before")
    @classmethod
    def decimal_or_none(cls, value):
        """Normalize numeric YAML values to Decimal."""
        if value is None:
            return None
        return Decimal(str(value))

    @model_validator(mode="after")
    def validate_ordering(self) -> "ScenarioValue":
        """Validate non-negative low/base/high ordering when all values exist."""
        values = [self.low, self.base, self.high]
        if any(value is not None and value < 0 for value in values):
            raise ValueError("negative fees are not supported")
        if all(value is not None for value in values) and not (self.low <= self.base <= self.high):
            raise ValueError("scenario values must satisfy low <= base <= high")
        if not self.unit:
            raise ValueError("scenario value unit is required")
        return self

    def value_for(self, scenario: str) -> Decimal | None:
        """Return the value for a named scenario."""
        return getattr(self, scenario)
