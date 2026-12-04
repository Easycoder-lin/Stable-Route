"""Demand evidence page."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components.filters import sidebar_operating_mode
from dashboard.components.metrics import render_metric_row
from dashboard.services.data_loader import DashboardDataError, load_dashboard_data
from dashboard.services.demand_view_model import adjusted_wtp, claim_rows, evidence_cards, wtp_rows
from dashboard.utils.formatting import money_twd

st.set_page_config(page_title="Demand Evidence", layout="wide")
st.title("Demand Evidence")
st.write("Taiwanese SME finance and operations staff with recurring overseas supplier payments who are evaluating alternative cross-border payment solutions.")
try:
    data = load_dashboard_data(sidebar_operating_mode(st))
except DashboardDataError as exc:
    st.info(str(exc))
    st.stop()
render_metric_row(st, [(card["label"], card["value"]) for card in evidence_cards(data["demand_summary"])])
st.subheader("Claim Validation")
claims = pd.DataFrame(claim_rows(data["claim_validation"]))
st.dataframe(claims, use_container_width=True, hide_index=True)
st.info("Allowed wording: The public-data proxy estimates that a base-case SME may rationally pay approximately NT$X per month.")
st.subheader("WTP Proxy")
wtp_display = pd.DataFrame(wtp_rows(data["wtp_proxy"]))
st.dataframe(wtp_display, use_container_width=True, hide_index=True)
if not data["wtp_proxy"].empty:
    fig = px.bar(data["wtp_proxy"], x="scenario", y="estimated_wtp_twd", title="Estimated WTP Proxy by Scenario", labels={"estimated_wtp_twd": "TWD/month"})
    st.plotly_chart(fig, use_container_width=True)
    st.subheader("In-memory Sensitivity")
    bps = st.slider("Route saving bps", 0, 50, 10)
    payments = st.slider("Payments per month", 1, 50, 10)
    avg = st.slider("Average payment USD", 1000, 50000, 10000, 1000)
    mins = st.slider("Minutes saved", 0, 60, 20)
    capture = st.slider("Value capture rate", 0.0, 0.5, 0.2, 0.05)
    adjusted = adjusted_wtp({}, route_saving_bps=bps, payments_per_month=payments, average_payment_usd=avg, minutes_saved=mins, value_capture_rate=capture)
    st.metric("Adjusted WTP proxy", money_twd(adjusted["estimated_wtp_twd"]))
st.subheader("Market Size and Unit Economics")
st.dataframe(data["market_size"], use_container_width=True, hide_index=True)
st.warning("These are planning scenarios, not audited production economics.")
st.dataframe(data["unit_economics"], use_container_width=True, hide_index=True)
