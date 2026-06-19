"""Competitor and analogous pricing normalization."""

from __future__ import annotations

from typing import Any


def normalize_competitor_pricing(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Normalize analogous pricing rows without overclaiming comparability."""
    return [
        {
            **row,
            "is_direct_competitor": row.get("comparability_level") == "direct",
            "notes": "Payment execution providers are adjacent unless they provide equivalent data-only route intelligence.",
        }
        for row in rows
    ]
