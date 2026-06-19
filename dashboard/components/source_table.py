"""Source-table view helpers."""

from __future__ import annotations

import pandas as pd


def source_table(registry: pd.DataFrame) -> pd.DataFrame:
    """Return public source table columns."""
    if registry.empty:
        return registry
    columns = {
        "source_id": "Source ID",
        "name": "Source",
        "owner": "Owner",
        "category": "Category",
        "access_method": "Access Method",
        "reliability_level": "Reliability",
        "terms_review_status": "Terms Review",
        "source_url": "URL",
        "enabled": "Active",
    }
    return registry[list(columns)].rename(columns=columns)
