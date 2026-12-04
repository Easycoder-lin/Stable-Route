"""Streamlit sidebar filters."""

from __future__ import annotations

from dashboard.services.data_loader import resolve_mode
from dashboard.utils.constants import MODES, PAYMENT_AMOUNTS, RECEIVER_LABELS


def sidebar_operating_mode(st):
    """Keep the selected mode when navigating between pages."""
    st.session_state["_operating_mode"] = st.session_state.get("operating_mode", resolve_mode())

    def save_mode():
        st.session_state["operating_mode"] = st.session_state["_operating_mode"]

    return st.sidebar.selectbox("Operating mode", tuple(reversed(MODES)), key="_operating_mode", on_change=save_mode)


def sidebar_filters(st):
    """Render standard route filters."""
    st.sidebar.header("Filters")
    amount = st.sidebar.selectbox("Payment amount", PAYMENT_AMOUNTS, format_func=lambda value: f"USD {value:,.0f}")
    st.sidebar.caption("Custom amounts are disabled in this MVP because the dashboard reads precomputed route scenarios.")
    receiver = st.sidebar.selectbox("Receiver outcome", list(RECEIVER_LABELS), format_func=lambda key: RECEIVER_LABELS[key])
    quantity = st.sidebar.selectbox("USDC quantity mode", ["nominal", "market_value_adjusted"], format_func=lambda key: "Nominal USDC" if key == "nominal" else "Market-value adjusted USDC")
    st.sidebar.caption("Nominal uses 1 USDC per invoice USD. Market-value adjusted uses observed USDC market price when calculated.")
    exchange = st.sidebar.selectbox("Preferred exchange", ["all", "max", "bitopro"], format_func=lambda key: "All" if key == "all" else key.upper())
    network = st.sidebar.selectbox("Preferred network", ["all", "ethereum", "base"], format_func=lambda key: "All" if key == "all" else key.title())
    objective = st.sidebar.selectbox("Ranking objective", ["Lowest cost", "Fastest", "Highest confidence", "Balanced"])
    min_confidence = st.sidebar.slider("Confidence threshold", 0, 100, 0, 5)
    include_partial = st.sidebar.checkbox("Include partial routes", value=True)
    scenario = st.sidebar.selectbox("Scenario view", ["base", "low", "high", "all"], format_func=str.title)
    return {
        "amount": amount,
        "receiver_scenario": receiver,
        "quantity_mode": quantity,
        "exchange": exchange,
        "network": network,
        "objective": objective,
        "min_confidence": min_confidence,
        "include_partial": include_partial,
        "scenario": scenario,
    }
