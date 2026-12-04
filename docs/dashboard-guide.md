# Dashboard Guide

StableRoute's dashboard is an informational demo for public-data route intelligence. It reads processed route-cost and demand-evidence files; it does not execute payments, connect wallets, custody funds, or guarantee outcomes.

## Pages

- Landing page: operating mode, route counts, data refresh guidance.
- Route Comparison: filters, recommendation cards, table, CSV download, cost chart.
- Cost Breakdown: selected route components, warnings, JSON download.
- Market and Risk: FX, USDC, liquidity, network-fee inputs, freshness.
- Demand Evidence: evidence cards, claim status, WTP proxy, market size, unit economics.
- Methodology: route and demand methodology documents.
- Data Sources and Limitations: source registry and public-data limitations.

## Local Installation

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
```

## Demo Mode

```bash
STABLEROUTE_MODE=demo streamlit run dashboard/app.py
```

Demo mode uses `data/sample/dashboard/` and requires no API keys. It is labeled as sample data.

## Cached Mode

```bash
STABLEROUTE_MODE=cached streamlit run dashboard/app.py
```

Cached mode reads `data/processed/latest/` and `data/processed/demand/latest/`.

## Live Mode

Live mode polls public market sources every 30 seconds while the Home or Market and Risk page is open. It displays the Bank of Taiwan USD/TWD quote, CoinGecko USDC/USD, and MAX and BitoPro USDC/TWD order books. If the Bank of Taiwan feed is unavailable, the dashboard tries the Land Bank of Taiwan public spot quote and labels the bank that supplied the rate. The dashboard shows the fetch time and the source timestamp when available. Failed sources are marked unavailable. If both bank feeds fail and the exchange and USDC feeds are available, a separately labeled USDC-implied USD/TWD reference is shown.

```bash
STABLEROUTE_MODE=live streamlit run dashboard/app.py
```

Market and Risk shows quote times in Taipei time and summarizes the estimated buy price range, average slippage, and unfilled quantity for each exchange. Enter a USDC quantity to update the estimates. Expand **Slippage and order book details** to see the final price level reached, the simulated fill, and the underlying order-book timestamps. Estimates use the displayed snapshot and exclude fees. Prices and liquidity can change before execution.

The route comparison and demand report use saved results. To update route calculations with a fresh set of inputs, run `python scripts/run_pipeline.py --calculate-routes` separately.

## Required Processed Files

The route pages expect saved route comparison JSON and CSV. The live market view is available before any route calculation. Demand files are optional.

## Refresh Process

To regenerate offline route outputs, demand evidence, and demo files:

```bash
python scripts/run_pipeline.py --offline --calculate-routes
python scripts/build_demand_evidence.py --offline
python scripts/build_dashboard_demo_data.py
```

## Deployment

Use demo mode for public deployments. Do not set private API keys unless running a trusted local/live environment.

## Screenshot Evidence

No dashboard screenshots are committed in this build. To capture reproducible screenshots, start demo mode and save the Route Comparison and Demand Evidence pages from the running app:

```bash
STABLEROUTE_MODE=demo streamlit run dashboard/app.py
```

Use only screenshots captured from the running app; do not use mockups for final evidence.

## Troubleshooting

- Missing route output: run `python scripts/run_pipeline.py --offline --calculate-routes`.
- Missing demand output: run `python scripts/build_demand_evidence.py --offline`.
- Missing demo data: run `python scripts/build_dashboard_demo_data.py`.
