"""Display market quotes and buy-side order-book impact."""

from __future__ import annotations

from datetime import timedelta, timezone
from decimal import Decimal
from html import escape

import pandas as pd
import streamlit as st

from dashboard.components.freshness import freshness_status, parse_time
from dashboard.components.metrics import render_metric_row
from dashboard.services.live_market import REFRESH_SECONDS, live_market
from dashboard.utils.formatting import bps
from stable_route.models.market import OrderBookLevel
from stable_route.processing.orderbook import estimate_buy_cost


EXCHANGE_LABELS = {"max_exchange": "MAX", "bitopro": "BitoPro"}
BANK_LABELS = {"bank_of_taiwan": "Bank of Taiwan", "landbank": "Land Bank of Taiwan"}
TAIPEI_TIME = timezone(timedelta(hours=8))


def slippage_rows(orderbooks: list[dict], quantity: Decimal) -> list[dict]:
    """Describe the prices and quantities reached in each visible ask book."""
    rows = []
    for book in orderbooks:
        fill = estimate_buy_cost(quantity, [OrderBookLevel.model_validate(level) for level in book["asks"]])
        price_range = "—"
        last_level_slippage = None
        if fill.last_filled_price is not None:
            price_range = f"{fill.best_ask:f} – {fill.last_filled_price:f}"
            last_level_slippage = (fill.last_filled_price / fill.best_ask - 1) * Decimal("10000")
        rows.append({
            "Exchange": EXCHANGE_LABELS.get(book["source"], book["source"]),
            "Price range used (TWD/USDC)": price_range,
            "Average price (TWD/USDC)": f"{fill.volume_weighted_average_price:.6f}" if fill.volume_weighted_average_price is not None else "—",
            "Average slippage": bps(fill.slippage_bps),
            "Last level slippage": bps(last_level_slippage),
            "Simulated fill (USDC)": f"{fill.filled_quantity:,.6f}",
            "Unfilled (USDC)": f"{fill.unfilled_quantity:,.6f}",
            "Coverage": "Full" if fill.is_fully_filled else "Insufficient visible depth",
            "Order book time (UTC)": book.get("quoted_at"),
            "Fetched (UTC)": book.get("collected_at"),
        })
    return rows


def render_market_quotes(data: dict, *, compact: bool = False) -> None:
    fx = next(iter(data["fx_quotes"]), {})
    usdc = next(iter(data["stablecoin_market"]), {})
    bank_label = BANK_LABELS.get(fx.get("source"), "Bank FX")
    if compact:
        render_metric_row(st, [
            (f"USD/TWD midpoint · {bank_label}", fx.get("mid_rate") or "Unavailable"),
            ("USDC/USD (CoinGecko)", usdc.get("price_usd") or "Unavailable"),
        ])
        for source, quote in ((bank_label, fx), ("CoinGecko", usdc)):
            if quote:
                st.caption(f"{source} · Fetched {_market_time(quote.get('collected_at'))} (Taipei)")
    else:
        st.subheader("Market Quotes")
        cards = (
            _quote_card("USD/TWD", f"Midpoint · {bank_label}", fx.get("mid_rate"), fx, "quoted_at"),
            _quote_card("USDC/USD", "CoinGecko", usdc.get("price_usd"), usdc, "provider_updated_at"),
        )
        st.html(f'<div class="sr-market-cards sr-market-quotes">{"".join(cards)}</div>')

    usdc_price = Decimal(str(usdc.get("price_usd") or "0"))
    if not fx and usdc_price > 0 and data["orderbooks"]:
        rows = [{
            "Exchange": EXCHANGE_LABELS.get(book["source"], book["source"]),
            "USDC-implied USD/TWD": f"{Decimal(book['mid_price']) / usdc_price:.4f}",
            "Book fetched (UTC)": book["collected_at"],
        } for book in data["orderbooks"]]
        st.caption("The bank quote is unavailable. The reference below divides each exchange’s USDC/TWD midpoint by the CoinGecko USDC/USD price. It reflects stablecoin market prices and can differ from bank FX.")
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def _market_time(value: str | None) -> str:
    timestamp = parse_time(value)
    return timestamp.astimezone(TAIPEI_TIME).strftime("%Y-%m-%d %H:%M:%S") if timestamp else "—"


def _quote_card(pair: str, source: str, price: str | None, quote: dict, source_time_key: str) -> str:
    return f'''
        <article class="sr-market-card">
          <header><h4>{pair}</h4></header>
          <p class="sr-market-source">{escape(source)}</p>
          <p class="sr-market-value">{escape(str(price or "Unavailable"))}</p>
          <p class="sr-market-time">Source · {_market_time(quote.get(source_time_key))}<br>
          Fetched · {_market_time(quote.get("collected_at"))}</p>
        </article>
    '''


def _slippage_card(row: dict) -> str:
    partial = row["Coverage"] != "Full"
    status = "Insufficient depth" if partial else "Fully fillable"
    card_class = "sr-market-book sr-market-book-partial" if partial else "sr-market-book"
    return f'''
        <article class="sr-market-card {card_class}">
          <header><h4>{escape(row["Exchange"])}</h4><span class="sr-market-status">{status}</span></header>
          <p class="sr-market-label">Estimated fill range · TWD/USDC</p>
          <p class="sr-market-value">{escape(row["Price range used (TWD/USDC)"])}</p>
          <dl class="sr-market-stats">
            <div><dt>Average slippage</dt><dd>{escape(row["Average slippage"])}</dd></div>
            <div><dt>Unfilled · USDC</dt><dd>{escape(row["Unfilled (USDC)"])}</dd></div>
          </dl>
          <p class="sr-market-time">Book fetched · {_market_time(row.get("Fetched (UTC)"))}</p>
        </article>
    '''


def render_slippage(orderbooks: list[dict]) -> None:
    st.subheader("Buy Slippage Estimate")
    if not orderbooks:
        st.info("Order-book depth is unavailable.")
        return
    quantity = st.number_input("Buy quantity (USDC)", min_value=1.0, value=1000.0, step=100.0)
    estimates = slippage_rows(orderbooks, Decimal(str(quantity)))
    cards = "".join(_slippage_card(row) for row in estimates)
    st.html(f'<div class="sr-market-cards">{cards}</div>')
    st.caption("Prices may change before execution. The range and average slippage apply only to the simulated fill and exclude fees.")
    with st.expander("Slippage and order book details"):
        st.caption("Each exchange is simulated separately. Slippage is relative to its best ask. The last level is the highest price used in the fill.")
        st.dataframe(pd.DataFrame(estimates), use_container_width=True, hide_index=True)
        rows = [{key: value for key, value in book.items() if key not in {"bids", "asks"}} for book in orderbooks]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def render_quote_details(data: dict) -> None:
    if data["fx_quotes"] or data["stablecoin_market"]:
        with st.expander("Quote details"):
            for key, category, timestamp in (
                ("fx_quotes", "fx_daily", "quoted_at"), ("stablecoin_market", "market", "provider_updated_at"),
            ):
                quotes = [{**quote, "freshness": freshness_status(quote.get(timestamp), category)} for quote in data[key]]
                if quotes:
                    st.dataframe(pd.DataFrame(quotes), use_container_width=True, hide_index=True)


@st.fragment(run_every=REFRESH_SECONDS)
def render_live_market(*, compact: bool = False) -> None:
    if compact:
        st.subheader("Live Market Quotes")
    st.caption(f"Live · Refreshes every {REFRESH_SECONDS} seconds while open · Taipei time (UTC+8)")
    data, unavailable = live_market()
    if unavailable:
        st.warning(f"Unavailable this refresh: {', '.join(unavailable)}.")
    render_market_quotes(data, compact=compact)
    if not compact:
        render_slippage(data["orderbooks"])
        render_quote_details(data)
