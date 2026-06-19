"""Warning text helpers."""

from __future__ import annotations


DISCLAIMER = "StableRoute is an informational decision-support prototype. It does not execute payments, custody funds, provide legal advice, or guarantee fees, exchange rates, settlement times, or receiver amounts."


def render_disclaimer(st):
    """Render prominent product disclaimer."""
    st.warning(DISCLAIMER)
