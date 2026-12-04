"""Route comparison page."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components.filters import sidebar_filters, sidebar_operating_mode
from dashboard.components.route_cards import render_recommendation_cards
from dashboard.services.data_loader import DashboardDataError, load_dashboard_data
from dashboard.services.route_view_model import filter_routes, recommendation_cards, route_csv_download, route_table
from dashboard.utils.formatting import as_decimal

st.set_page_config(page_title="Route Comparison", layout="wide")
st.title("Route Comparison")
mode = sidebar_operating_mode(st)
try:
    data = load_dashboard_data(mode)
except DashboardDataError as exc:
    st.info(str(exc))
    st.stop()
calculated = data["route_summary"].get("calculation_completed_at", "unknown")
st.caption(f"Saved route calculation: {calculated}. Live market updates do not recalculate these routes.")
st.warning("Order-book prices and available depth may change before execution. See Market and Risk for a USDC buy slippage estimate.")
filters = sidebar_filters(st)
routes = filter_routes(
    data["routes"],
    amount=filters["amount"],
    receiver_scenario=filters["receiver_scenario"],
    exchange=filters["exchange"],
    network=filters["network"],
    include_partial=filters["include_partial"],
    min_confidence=filters["min_confidence"],
)
cards = recommendation_cards(routes)
render_recommendation_cards(st, cards)
scenario = "base" if filters["scenario"] == "all" else filters["scenario"]
rows = route_table(routes, scenario)
st.download_button("Download filtered CSV", route_csv_download(rows), "filtered_routes.csv", "text/csv")
st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

chart_routes = [route for route in routes if as_decimal(route.get("total_cost_usd", {}).get("base")) is not None]
if chart_routes:
    fig = go.Figure()
    fig.add_trace(go.Bar(x=[as_decimal(r["total_cost_usd"]["base"]) for r in chart_routes], y=[r["route_name"] for r in chart_routes], orientation="h", name="Base cost USD"))
    fig.update_layout(title="Route vs Base Cost", xaxis_title="USD cost", yaxis_title="Route")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No complete route costs are available to plot. Missing values are not plotted as zero.")
