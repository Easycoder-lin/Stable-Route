"""Common models and serialization helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


SCHEMA_VERSION = "1.0"


class CollectionStatus(StrEnum):
    """Collector lifecycle status."""

    SUCCESS = "success"
    PARTIAL = "partial"
    CACHED = "cached"
    SKIPPED = "skipped"
    FAILED = "failed"


DataFreshness = Literal["live", "cached", "fixture", "manual", "missing"]


def utc_now() -> datetime:
    """Return the current UTC time."""
    return datetime.now(timezone.utc)


def iso_z(value: datetime) -> str:
    """Serialize a datetime with a UTC Z suffix."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class StableRouteModel(BaseModel):
    """Base model with JSON-friendly Decimal and datetime serialization."""

    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        json_encoders={Decimal: str, datetime: iso_z},
        validate_assignment=True,
    )


class CollectionResult(StableRouteModel):
    """Unnormalized result returned by a collector."""

    source: str
    status: CollectionStatus
    collected_at: datetime = Field(default_factory=utc_now)
    request_metadata: dict[str, Any] = Field(default_factory=dict)
    raw_payload: Any = None
    error: str | None = None
    used_cache: bool = False
    data_freshness: DataFreshness = "missing"
    schema_version: str = SCHEMA_VERSION


def json_ready(value: Any) -> Any:
    """Convert Pydantic, datetime, and Decimal values into JSON-safe values."""
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, datetime):
        return iso_z(value)
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {key: json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_ready(item) for item in value]
    return value
