# StableRoute

StableRoute is a university final-project data product for Taiwanese SME finance and operations staff who make recurring payments to overseas suppliers. The first MVP compares traditional Taiwanese bank wire benchmarks with USDC-based settlement-route inputs using public data.

The first corridor is Taiwan to the United States, sender currency TWD, invoice currency USD, stablecoin USDC, networks Ethereum and Base, and Taiwan on-ramp sources MAX Exchange and BitoPro.

StableRoute does not execute, custody, or recommend real payments. It only collects and normalizes benchmark data for analysis.

## MVP Scope

The project now includes the reproducible data-acquisition pipeline and the first explainable Route Cost Engine:

- Collect public FX, order-book, stablecoin-market, and network-fee source data.
- Save every collector response in timestamped raw snapshots.
- Normalize responses into validated internal schemas.
- Export processed JSON files under `data/processed/latest/` and timestamped history.
- Continue when non-critical collectors fail.
- Identify live, fixture/cached, manual, skipped, and missing data.
- Calculate low/base/high bank-wire and USDC route scenarios.
- Export route comparisons, route rankings, and calculation summaries.

No frontend, wallet connection, payment execution, user accounts, machine learning, Kafka, Spark, Kubernetes, or real blockchain transaction execution is implemented.

## Architecture

Collectors fetch public data and return `CollectionResult` objects. Raw storage persists the unmodified payload before source-specific parsers normalize the data into Pydantic models. Processed storage writes latest and historical JSON outputs.

See [docs/architecture.md](docs/architecture.md) for the diagram.

## Supported Sources

- Bank of Taiwan: USD/TWD spot buy and sell FX quote.
- MAX Exchange: USDC/TWD public order book.
- BitoPro: USDC/TWD public order book.
- CoinGecko: USDC market price, market cap, 24-hour volume, and provider timestamp.
- Etherscan API v2: Ethereum and Base gas oracle data when `ETHERSCAN_API_KEY` is configured.
- Base JSON-RPC: `eth_gasPrice` and `eth_feeHistory` when `BASE_RPC_URL` is configured.

Network-fee outputs use a configurable USDC transfer gas-unit assumption and label the estimation method. They are not exact ERC-20 transfer quotes.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Environment

Copy `.env.example` if you want live network-fee collectors:

```bash
cp .env.example .env
```

Set only the variables you need:

```env
ETHERSCAN_API_KEY=
BASE_RPC_URL=
COINGECKO_API_KEY=
```

The current CoinGecko collector uses the public endpoint and does not require the key for the MVP.

## Pipeline Commands

Run all enabled collectors:

```bash
python scripts/run_pipeline.py
```

Run selected sources:

```bash
python scripts/run_pipeline.py --source coingecko
python scripts/run_pipeline.py --source max_exchange --source bitopro
```

Run without network access using committed fixtures:

```bash
python scripts/run_pipeline.py --offline
```

Write to another data root:

```bash
python scripts/run_pipeline.py --output-dir data
```

Collect data and calculate routes in one run:

```bash
python scripts/run_pipeline.py --offline --calculate-routes
```

Run the complete offline project:

```bash
python scripts/run_pipeline.py --offline --calculate-routes
python scripts/build_demand_evidence.py --offline
streamlit run dashboard/app.py
```

Run public demo mode:

```bash
STABLEROUTE_MODE=demo streamlit run dashboard/app.py
```

The dashboard displays estimates produced from public data and configured assumptions. It does not execute transactions or guarantee actual payment outcomes.

Main dashboard pages:

- Route Comparison
- Cost Breakdown
- Market and Risk
- Demand Evidence
- Methodology
- Data Sources and Limitations

## Route Cost Engine

The Route Cost Engine compares:

- `generic_taiwan_bank_wire`
- MAX and BitoPro USDC/TWD on-ramp routes
- Ethereum and Base variants only when the exchange configuration explicitly supports the network
- `supplier_accepts_usdc` and `supplier_requires_usd` receiver scenarios

Standalone route calculation:

```bash
python scripts/calculate_routes.py
python scripts/calculate_routes.py --offline
python scripts/calculate_routes.py --amount 10000
python scripts/calculate_routes.py --exchange max --network ethereum
python scripts/calculate_routes.py --receiver-scenario supplier_accepts_usdc
python scripts/calculate_routes.py --quantity-mode market_value_adjusted
```

Quantity modes:

- `nominal`: target USDC equals invoice USD amount. This is the default MVP mode.
- `market_value_adjusted`: target USDC equals `payment_amount_usd / usdc_price_usd`.

Cost formulas:

- Bank FX markup uses observed sell rate when available: `(payment_amount_usd * sell_rate - payment_amount_usd * mid_rate) / mid_rate`.
- Bank total cost excludes invoice principal and adds FX markup plus configured fee assumptions.
- Stablecoin sender cost uses order-book VWAP, trading fee if configured, withdrawal fee if configured, receiver off-ramp fee if applicable, and the USD/TWD midpoint reference.
- Missing exchange fees remain missing; they are not converted to zero.

Scenario bounds are public-data assumption bounds, not statistical confidence intervals.

Confidence score:

- Data completeness: 40 points
- Data freshness: 25 points
- Source reliability: 20 points
- Assumption burden: 15 points

Rankings exclude routes with critical missing values, insufficient liquidity, or insufficient confidence. Balanced ranking uses 40% cost, 20% receiver amount, 15% settlement time, and 25% confidence.

## Public Demand Evidence

StableRoute uses public-data proxies to estimate demand and willingness to pay. The project does not contain customer interviews, survey responses, paid pilots, or observed purchase decisions unless such data is explicitly added later.

Research questions cover the Taiwanese SME segment, Taiwan-US trade activity, cross-border payment cost and transparency problems, route-cost variation, economic value creation, and value-based willingness-to-pay proxies.

Commands:

```bash
python scripts/build_demand_evidence.py
python scripts/build_demand_evidence.py --offline
python scripts/build_demand_evidence.py --section wtp
python scripts/build_demand_evidence.py --skip-charts
```

Data sources include manual public-data imports for Taiwan SME statistics, Taiwan-US trade statistics, FX-flow context, public fee benchmarks, analogous pricing, Google Trends exports, and optional approved public pain-point samples. Sources marked `review_required` are not scraped automatically.

Demand outputs are written to `data/processed/demand/latest/`:

- `evidence_items.csv` and `evidence_items.json`
- `evidence_strength.csv`
- `claim_validation.json`
- `sme_market_context.csv`
- `trade_corridor_analysis.csv`
- `fee_transparency.csv`
- `public_painpoints.csv`
- `painpoint_summary.csv`
- `competitor_pricing.csv`
- `wtp_proxy.csv`
- `wtp_sensitivity.csv`
- `market_size_scenarios.csv`
- `unit_economics.csv`
- `demand_evidence_summary.json`
- `demand_evidence_report.md`
- `charts/`

Evidence strength uses source reliability, directness, freshness, and reproducibility. Claim statuses are `supported`, `partially_supported`, `proxy_only`, or `unsupported`. The WTP proxy is value-based and uses editable assumptions in `config/wtp_assumptions.yaml`; it is not validated willingness to pay.

## Output Files

Latest processed outputs are written to `data/processed/latest/`:

- `fx_quotes.json`
- `cex_orderbooks.json`
- `stablecoin_market.json`
- `network_fees.json`
- `collection_summary.json`
- `route_cost_comparison.csv`
- `route_cost_comparison.json`
- `route_rankings.json`
- `route_calculation_summary.json`

Historical processed snapshots are written under `data/processed/history/<YYYY-MM-DD>/`. Raw snapshots are written under `data/raw/<source>/<YYYY-MM-DD>/`.

## Testing

Tests do not depend on live APIs:

```bash
pytest
```

## Final Submission Report

The final report build is driven by `config/submission.yaml`. Fill in the real `student.student_id` and `repository.github_url` before generating the submission PDF. The build intentionally refuses to create a final PDF when either value is missing, because the required filename is `<student_id>.pdf`.

Recommended final validation sequence:

```bash
.venv/bin/python -m pytest
.venv/bin/python scripts/run_pipeline.py --offline --calculate-routes
.venv/bin/python scripts/build_demand_evidence.py --offline
.venv/bin/python scripts/build_dashboard_demo_data.py
.venv/bin/python scripts/build_final_report.py
```

Draft report assets can be generated before student metadata is available:

```bash
.venv/bin/python scripts/build_final_report.py --allow-missing-metadata
```

Report outputs:

- `report/generated/final_report.md`
- `report/generated/final_report.html`
- `report/generated/build_summary.json`
- `report/generated/*.csv` and `report/generated/*.json` report tables
- `report/figures/*.svg` report figures
- `dist/<student_id>.pdf`, `dist/submission_manifest.json`, and `dist/checksums.sha256` only after valid metadata is configured

The report validator scans for unsupported wording such as guaranteed savings, unqualified willingness-to-pay claims, placeholder GitHub URLs, and missing demo/proxy labels:

```bash
.venv/bin/python scripts/validate_report_claims.py
```

## Data Limitations

Public rates and fees are benchmarks, not guaranteed customer quotes.
Correspondent-bank fees, negotiated FX rates, off-ramp eligibility,
and legal treatment may vary by customer and transaction.

Known limitations:

- Public exchange order books can change quickly and may be rate-limited.
- Bank FX terminology can be reversed if source layout changes; the parser documents and tests the convention.
- Network gas oracle data plus a gas-unit assumption is only an estimate.
- Manual fee configuration is a reviewed interim input for the current route-cost engine.
- Current exchange trading and withdrawal fees are missing unless configured with verified values, so stablecoin routes are partial and non-rankable by default.

For detailed methodology, see [docs/route-cost-methodology.md](docs/route-cost-methodology.md).

## Ethics and Terms

StableRoute uses public endpoints and records source metadata for reproducibility. Users should review each provider's terms of service before production use, avoid excessive request volume, and never store API secrets in raw snapshots or committed files.
