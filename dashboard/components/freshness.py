"""Freshness logic and display helpers."""

from __future__ import annotations

from datetime import datetime, timezone


THRESHOLDS = {
    "market": (15 * 60, 2 * 60 * 60),
    "fx_daily": (24 * 60 * 60, 72 * 60 * 60),
    "static_fee": (30 * 24 * 60 * 60, 90 * 24 * 60 * 60),
}


def parse_time(value: str | None) -> datetime | None:
    """Parse an ISO timestamp."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def freshness_status(value: str | None, category: str = "market", now: datetime | None = None) -> str:
    """Return fresh, aging, stale, or unknown."""
    observed = parse_time(value)
    if observed is None:
        return "unknown"
    now = now or datetime.now(timezone.utc)
    fresh_seconds, aging_seconds = THRESHOLDS[category]
    age = (now - observed).total_seconds()
    if age <= fresh_seconds:
        return "fresh"
    if age <= aging_seconds:
        return "aging"
    return "stale"
