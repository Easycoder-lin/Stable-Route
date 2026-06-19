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

Live mode also reads latest processed outputs, but expects those outputs to have been refreshed from live collectors before dashboard startup.

```bash
python scripts/run_pipeline.py --calculate-routes
python scripts/build_demand_evidence.py
STABLEROUTE_MODE=live streamlit run dashboard/app.py
```

## Required Processed Files

At minimum, the dashboard expects route comparison JSON/CSV and route summary files. Demand files are optional but recommended for full page coverage.

## Refresh Process

The dashboard does not automatically run collectors. Refresh with:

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
