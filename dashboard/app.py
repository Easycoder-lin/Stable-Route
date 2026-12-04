"""StableRoute Streamlit dashboard landing page."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components.filters import sidebar_operating_mode
from dashboard.components.market_data import render_live_market
from dashboard.components.metrics import render_metric_row
from dashboard.components.warnings import render_disclaimer
from dashboard.services.data_loader import DashboardDataError, load_dashboard_data
from dashboard.utils.formatting import money_usd


st.set_page_config(page_title="StableRoute", page_icon="SR", layout="wide")

st.title("StableRoute")
st.subheader("Data-Driven Cross-Border Payment Route Intelligence")
st.write("Taiwanese SME finance and operations teams making recurring overseas supplier payments.")
st.write("Compare the estimated cost, settlement time, receiver amount, and data confidence of bank-wire and USDC settlement routes.")
render_disclaimer(st)

mode = sidebar_operating_mode(st)
if st.sidebar.button("Clear dashboard cache"):
    st.cache_data.clear()

if mode == "live":
    render_live_market(compact=True)
    st.caption("See Market and Risk for the order-book slippage estimate.")

try:
    data = load_dashboard_data(mode)
except DashboardDataError as exc:
    if mode == "live":
        st.info("Saved route results are unavailable. Live market quotes are shown above.")
        st.code("python scripts/run_pipeline.py --calculate-routes", language="bash")
    else:
        st.error(str(exc))
    st.stop()

paths = data["paths"]
if paths.sample_data:
    st.info(paths.fallback_message)

routes = data["routes"]
rankable = [route for route in routes if route.get("is_rankable")]
partial = [route for route in routes if route.get("data_status") == "partial"]
metrics = [
    ("Available routes", len(routes)),
    ("Rankable routes", len(rankable)),
    ("Partial routes", len(partial)),
    ("Sources", data["demand_summary"].get("source_count", "-")),
]
if mode == "live":
    st.subheader("Saved Route Results")
    calculated = data["route_summary"].get("calculation_completed_at", "unknown")
    st.caption(f"Last calculation: {calculated}. Refresh route results separately using the commands below.")
else:
    fx = next(iter(data["fx_quotes"]), {})
    usdc = next(iter(data["stablecoin_market"]), {})
    metrics.extend([("USDC price", money_usd(usdc.get("price_usd"))), ("USD/TWD midpoint", fx.get("mid_rate", "-"))])
render_metric_row(st, metrics)

st.divider()
st.markdown("### Data Refresh")
st.write("Run these commands to refresh saved route and demand results:")
offline = "" if mode == "live" else " --offline"
st.code(f"python scripts/run_pipeline.py{offline} --calculate-routes\npython scripts/build_demand_evidence.py{offline}", language="bash")
st.caption("Public deployments should default to STABLEROUTE_MODE=demo and require no API keys.")
