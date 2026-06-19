"""Route card display helpers."""

from __future__ import annotations

from dashboard.services.route_view_model import _scenario
from dashboard.utils.formatting import days, money_usd, score


def render_recommendation_cards(st, cards: dict):
    """Render recommendation cards."""
    if not cards:
        st.info("No complete, rankable routes are available for recommendations.")
        return
    columns = st.columns(min(5, len(cards)))
    for column, (title, route) in zip(columns, cards.items()):
        with column:
            st.subheader(title)
            st.metric("Route", route["route_name"])
            st.write(f"Base cost: {money_usd(_scenario(route, 'total_cost_usd', 'base'))}")
            st.write(f"High-case cost: {money_usd(_scenario(route, 'total_cost_usd', 'high'))}")
            st.write(f"Settlement: {days(_scenario(route, 'settlement_time', 'base'))}")
            st.write(f"Confidence: {score(route.get('confidence_score'))}")
            if route.get("warnings"):
                with st.expander("Warnings"):
                    for warning in route["warnings"]:
                        st.write(f"- {warning}")
