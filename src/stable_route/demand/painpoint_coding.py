"""Manual public pain-point importer and coder."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any


ALLOWED_LABELS = {
    "high_cost",
    "hidden_fee",
    "fx_uncertainty",
    "receiver_amount_uncertainty",
    "payment_delay",
    "manual_work",
    "reconciliation",
    "compliance",
    "supplier_acceptance",
    "stablecoin_risk",
    "exchange_risk",
    "offramp_difficulty",
    "account_eligibility",
    "other",
}


def normalize_painpoints(rows: list[dict[str, str]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Validate, deduplicate, and summarize public pain-point records."""
    seen = set()
    cleaned = []
    label_counts: Counter[str] = Counter()
    platform_counts: Counter[str] = Counter()
    cooccurrence: defaultdict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        if not row.get("record_id"):
            continue
        if row["record_id"] in seen:
            continue
        seen.add(row["record_id"])
        labels = [label.strip() for label in row.get("painpoint_labels", "").split(";") if label.strip()]
        unsupported = [label for label in labels if label not in ALLOWED_LABELS]
        if unsupported:
            raise ValueError(f"unsupported painpoint labels: {unsupported}")
        row = {**row, "painpoint_labels": labels}
        cleaned.append(row)
        platform_counts[row.get("platform", "unknown")] += 1
        for label in labels:
            label_counts[label] += 1
        for left in labels:
            for right in labels:
                if left < right:
                    cooccurrence[left][right] += 1
    summary = [{"metric": "label_frequency", "label": label, "count": count} for label, count in sorted(label_counts.items())]
    summary.extend({"metric": "records_per_platform", "platform": platform, "count": count} for platform, count in sorted(platform_counts.items()))
    summary.extend({"metric": "cooccurrence", "label_pair": f"{left}|{right}", "count": count} for left, rights in cooccurrence.items() for right, count in rights.items())
    return cleaned, summary
