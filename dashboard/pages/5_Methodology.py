"""Methodology page."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]

st.set_page_config(page_title="Methodology", layout="wide")
st.title("Methodology")
for path in [ROOT / "docs" / "route-cost-methodology.md", ROOT / "docs" / "demand-evidence-methodology.md"]:
    if path.exists():
        with st.expander(path.name, expanded=True):
            st.markdown(path.read_text(encoding="utf-8"))
