"""Market and risk page."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components.freshness import freshness_status
from dashboard.services.data_loader import load_dashboard_data, resolve_mode

st.set_page_config(page_title="Market and Risk", layout="wide")
st.title("Market and Risk")
data = load_dashboard_data(st.sidebar.selectbox("Operating mode", ["demo", "cached", "live"], index=["demo", "cached", "live"].index(resolve_mode())))
st.warning("Market data can change between estimation and actual payment execution.")
if data["fx_quotes"]:
    fx = data["fx_quotes"][0]
    st.subheader("USD/TWD")
    st.dataframe(pd.DataFrame([{**fx, "freshness": freshness_status(fx.get("collected_at"), "fx_daily")}]), use_container_width=True, hide_index=True)
if data["stablecoin_market"]:
    st.subheader("USDC")
    st.dataframe(pd.DataFrame(data["stablecoin_market"]), use_container_width=True, hide_index=True)
if data["orderbooks"]:
    st.subheader("Exchange Liquidity")
    st.dataframe(pd.DataFrame([{k: v for k, v in item.items() if k not in {"bids", "asks"}} for item in data["orderbooks"]]), use_container_width=True, hide_index=True)
st.subheader("Network Fees")
if data["network_fees"]:
    st.dataframe(pd.DataFrame(data["network_fees"]), use_container_width=True, hide_index=True)
else:
    st.info("Network fee data is missing or skipped. This is surfaced rather than filled with zero.")
