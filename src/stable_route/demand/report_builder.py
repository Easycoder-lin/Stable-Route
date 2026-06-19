"""Markdown demand-evidence report builder."""

from __future__ import annotations

from typing import Any


def build_report(summary: dict[str, Any]) -> str:
    """Build a Markdown report for final-project use."""
    return f"""# StableRoute Public Demand Evidence Report

## 1. Target Customer

Taiwanese SME finance and operations staff who make recurring overseas supplier or service payments.

## 2. Research Questions

RQ1-RQ6 are addressed using public-data context, route-cost outputs, public pricing benchmarks, and configurable proxy assumptions.

## 3. Public Data Acquisition Process

Sources are listed in the registry. Manual-download-only and review-required sources are not scraped automatically.

## 4. Source Registry

Processed sources: {summary['source_count']}. Source URLs, periods, collection dates, and limitations are preserved in output files.

## 5. SME Market Context

Observed fact: SME counts provide broad market-size context. Limitation: SME counts are not StableRoute customer counts.

## 6. Taiwan-United States Trade-Corridor Evidence

Observed fact: trade-corridor rows were processed. Limitation: aggregate trade values are not SME supplier-payment volume.

## 7. Existing Cross-Border Payment Costs

Public fee benchmarks were normalized as structured facts. Missing or variable fees remain explicit.

## 8. Fee Transparency Analysis

Calculated result: StableRoute fee-transparency scores use configurable component weights and are not an industry standard.

## 9. Public Pain-Point Signals

Optional manual public-comment input produced {summary['painpoint_count']} validated records. Public comments are self-selected and not representative.

## 10. Route-Cost Comparison Evidence

Existing route-cost outputs were loaded. Route savings are scenario calculations, not observed customer savings.

## 11. Competitor and Analogous Pricing

Pricing benchmarks support proxy analysis only. Payment execution products are adjacent unless they provide comparable data-only intelligence.

## 12. Estimated Willingness to Pay

Configured assumption and calculated result: WTP proxy scenarios estimate value capture from route savings, time savings, and avoided hidden fees.

## 13. Market-Size Scenarios

TAM is context, SAM is a proxy assumption, and SOM/ARR are calculated scenarios.

## 14. Unit Economics

Unit economics are a planning model and not production invoice evidence.

## 15. Claim Validation

Unsupported claim: actual customer willingness to pay is not validated without interviews, surveys, purchases, or paid pilots.

## 16. Limitations

{summary['limitations']}

## 17. Data Ethics and Terms of Service

No uncontrolled scraping is performed. Private, deleted, or access-restricted content is not collected.

## 18. Conclusion

StableRoute uses public-data proxies to estimate demand and willingness to pay. The project does not contain customer interviews, survey responses, paid pilots, or observed purchase decisions unless such data is explicitly added later.
"""
