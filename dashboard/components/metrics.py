"""Dashboard metric helpers."""

from __future__ import annotations


def render_metric_row(st, metrics: list[tuple[str, str | int | float]]):
    """Render metrics in columns."""
    columns = st.columns(len(metrics))
    for col, (label, value) in zip(columns, metrics):
        col.metric(label, value)
