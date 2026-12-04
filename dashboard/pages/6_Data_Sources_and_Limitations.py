"""Data sources and limitations page."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components.filters import sidebar_operating_mode
from dashboard.components.source_table import source_table
from dashboard.services.data_loader import DashboardDataError, load_dashboard_data

st.set_page_config(page_title="Data Sources and Limitations", layout="wide")
st.title("Data Sources and Limitations")
try:
    data = load_dashboard_data(sidebar_operating_mode(st))
except DashboardDataError as exc:
    st.info(str(exc))
    st.stop()
registry = data["source_registry"]
if not registry.empty:
    category = st.multiselect("Category", sorted(registry["category"].dropna().unique()))
    filtered = registry[registry["category"].isin(category)] if category else registry
    st.dataframe(source_table(filtered), use_container_width=True, hide_index=True)
    st.download_button("Download source registry CSV", source_table(filtered).to_csv(index=False), "source_registry.csv", "text/csv")
st.subheader("Major Limitations")
limitations = ROOT / "docs" / "public-data-limitations.md"
st.markdown(limitations.read_text(encoding="utf-8") if limitations.exists() else "Limitations document missing.")
