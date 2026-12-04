"""Market and risk page."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components.filters import sidebar_operating_mode
from dashboard.components.market_data import render_live_market, render_market_quotes, render_quote_details, render_slippage
from dashboard.services.data_loader import load_market_snapshot, load_saved_network_fees

st.set_page_config(page_title="Market and Risk", layout="wide")
st.html(ROOT / "dashboard" / "components" / "market_cards.css")
st.title("Market and Risk")
mode = sidebar_operating_mode(st)
if mode == "live":
    render_live_market()
else:
    data = load_market_snapshot(mode)
    source_note = "Demo · Sample market data" if mode == "demo" else "Cached · Saved market snapshot"
    st.caption(f"{source_note} · Taipei time (UTC+8)")
    render_market_quotes(data)
    render_slippage(data["orderbooks"])
    render_quote_details(data)
with st.expander("Saved network fee estimates"):
    network_fees = load_saved_network_fees(mode)
    if network_fees:
        st.dataframe(pd.DataFrame(network_fees), use_container_width=True, hide_index=True)
    else:
        st.info("No saved network fee estimates are available.")
