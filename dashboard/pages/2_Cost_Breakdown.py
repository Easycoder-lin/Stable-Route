"""Route cost breakdown page."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components.filters import sidebar_operating_mode
from dashboard.services.data_loader import DashboardDataError, load_dashboard_data
from dashboard.services.route_view_model import reconcile

st.set_page_config(page_title="Cost Breakdown", layout="wide")
st.title("Cost Breakdown")
try:
    data = load_dashboard_data(sidebar_operating_mode(st))
except DashboardDataError as exc:
    st.info(str(exc))
    st.stop()
route = st.selectbox("Route", data["routes"], format_func=lambda item: f"{item['payment_amount_usd']} - {item['route_name']}")
scenario = st.selectbox("Scenario", ["base", "low", "high"], format_func=str.title)
st.subheader(route["route_name"])
st.write(" -> ".join(route.get("route_steps", [])))
st.dataframe(pd.DataFrame([reconcile(route, scenario)]), hide_index=True, use_container_width=True)
components = pd.DataFrame(route.get("cost_components", []))
if components.empty:
    st.info("No cost component details are available.")
else:
    st.dataframe(components[["name", "amount", "currency", "status", "source_type", "source_name", "observed_at", "effective_date", "freshness_status", "notes"]], use_container_width=True, hide_index=True)
st.download_button("Download selected route JSON", json.dumps(route, indent=2), f"{route['route_id']}.json", "application/json")
if route.get("warnings"):
    st.warning("\n".join(f"- {warning}" for warning in route["warnings"]))
