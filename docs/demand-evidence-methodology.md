# Demand Evidence Methodology

StableRoute uses public data because this final-project phase does not include customer interviews, surveys, paid pilots, or observed purchase decisions. Public data can support market context, corridor relevance, fee-transparency problems, route-cost differences, and pricing proxies, but it cannot prove actual willingness to pay.

Sources are registered in `config/demand_sources.yaml`. Official government and central-bank datasets are treated as manual-download sources in this MVP. Public fee, pricing, Google Trends, and pain-point files are imported from `data/manual/demand/`.

The pipeline does not scrape sources marked `review_required`, does not bypass access controls, and does not collect private or deleted content.

Automated steps include source validation, raw snapshot preservation, normalization, evidence-strength scoring, claim validation, and CSV/JSON/Markdown/SVG export. Manual steps include official downloads, Google Trends export, approved public-comment collection, and terms review.

Raw demand inputs are copied to timestamped snapshots under `data/raw/demand/`. Processed outputs are written to `data/processed/demand/latest/` and history folders.

Evidence strength is deterministic:

```text
Source reliability: 35
Directness: 30
Freshness: 20
Reproducibility: 15
```

Pain-point records must be manually approved, deduplicated, and restricted to the configured label vocabulary. Empty input is valid and reported as a limitation.

WTP proxy:

```text
Monthly Payment Volume = payments_per_month * average_payment_usd
Route Cost Saving = volume * route_saving_bps / 10000 * usd_twd_rate
Time Saving Value = payments * minutes_saved / 60 * hourly_labor_value
Avoided Hidden Fee Value = hidden_fee_events * hidden_fee_usd * usd_twd_rate
Estimated WTP Proxy = monthly_economic_value * value_capture_rate
```

The result is not actual customer intent.

Known limitations include sampling bias, public-list-price gaps, negotiated enterprise discounts, copyright restrictions, privacy constraints, and Terms of Service constraints.
