"""StableRoute Streamlit dashboard landing page."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components.metrics import render_metric_row
from dashboard.components.warnings import render_disclaimer
from dashboard.services.data_loader import DashboardDataError, load_dashboard_data, resolve_mode
from dashboard.utils.formatting import bps, money_usd


st.set_page_config(page_title="StableRoute", page_icon="SR", layout="wide")

st.title("StableRoute")
st.subheader("Data-Driven Cross-Border Payment Route Intelligence")
st.write("Taiwanese SME finance and operations teams making recurring overseas supplier payments.")
st.write("Compare the estimated cost, settlement time, receiver amount, and data confidence of bank-wire and USDC settlement routes.")
render_disclaimer(st)

mode = st.sidebar.selectbox("Operating mode", ["demo", "cached", "live"], index=["demo", "cached", "live"].index(resolve_mode()))
if st.sidebar.button("Clear dashboard cache"):
    st.cache_data.clear()
st.sidebar.caption("Dashboard reads processed files. Refresh data with CLI jobs, not automatic page refresh.")

try:
    data = load_dashboard_data(mode)
except DashboardDataError as exc:
    st.error(str(exc))
    st.stop()

paths = data["paths"]
if paths.sample_data:
    st.info(paths.fallback_message)

routes = data["routes"]
rankable = [route for route in routes if route.get("is_rankable")]
partial = [route for route in routes if route.get("data_status") == "partial"]
fx = data["fx_quotes"][0] if data["fx_quotes"] else {}
usdc = data["stablecoin_market"][0] if data["stablecoin_market"] else {}

render_metric_row(
    st,
    [
        ("Mode", mode),
        ("Available routes", len(routes)),
        ("Rankable routes", len(rankable)),
        ("Partial routes", len(partial)),
        ("Sources", data["demand_summary"].get("source_count", "-")),
        ("USDC price", money_usd(usdc.get("price_usd"))),
        ("USD/TWD midpoint", fx.get("mid_rate", "-")),
    ],
)

st.divider()
st.markdown("### Data Refresh")
st.write("Run these commands to refresh the processed files used by the dashboard:")
st.code("python scripts/run_pipeline.py --offline --calculate-routes\npython scripts/build_demand_evidence.py --offline", language="bash")
st.caption("Public deployments should default to STABLEROUTE_MODE=demo and require no API keys.")
