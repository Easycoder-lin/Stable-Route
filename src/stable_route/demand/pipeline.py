"""Public demand evidence pipeline."""

from __future__ import annotations

import csv
import json
import shutil
from decimal import Decimal
from pathlib import Path
from typing import Any

from stable_route.config import PROJECT_ROOT, load_yaml
from stable_route.demand.claim_validator import validate_claims
from stable_route.demand.competitor_pricing import normalize_competitor_pricing
from stable_route.demand.corridor_analysis import analyze_trade_corridor
from stable_route.demand.evidence_registry import collectable_sources, load_source_registry
from stable_route.demand.evidence_strength import score_evidence
from stable_route.demand.fee_transparency import route_fee_transparency
from stable_route.demand.market_size import market_size_scenarios, sme_market_context
from stable_route.demand.models import DirectnessLevel, EvidenceItem, ReliabilityLevel
from stable_route.demand.painpoint_coding import normalize_painpoints
from stable_route.demand.report_builder import build_report
from stable_route.demand.wtp_proxy import calculate_wtp, sensitivity_analysis, unit_economics
from stable_route.models.common import iso_z, utc_now
from stable_route.reporting.demand_csv_exporter import write_csv
from stable_route.reporting.demand_json_exporter import write_demand_json
from stable_route.reporting.demand_markdown_exporter import write_markdown


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _read_json(path: Path) -> Any:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def _preserve_raw(source: Path, raw_dir: Path) -> str | None:
    if not source.exists():
        return None
    raw_dir.mkdir(parents=True, exist_ok=True)
    stamp = utc_now().strftime("%Y%m%dT%H%M%S%fZ")
    target = raw_dir / f"{source.stem}_{stamp}{source.suffix}"
    shutil.copy2(source, target)
    return str(target)


def _evidence(evidence_id: str, rq: str, claim: str, metric: str, value: Any, unit: str, period: str | None, source_id: str, source_url: str | None, source_type: str, reliability: str, directness: str, limitation: str) -> EvidenceItem:
    return EvidenceItem(
        evidence_id=evidence_id,
        research_question=rq,
        claim=claim,
        metric=metric,
        value=value,
        unit=unit,
        period=period,
        geography="Taiwan / United States",
        target_customer_relevance="public proxy",
        source_id=source_id,
        source_url=source_url,
        source_type=source_type,
        reliability_level=ReliabilityLevel(reliability),
        directness=DirectnessLevel(directness),
        freshness="recent",
        limitations=limitation,
        collected_at=utc_now(),
    )


def _simple_svg_chart(path: Path, title: str, rows: list[tuple[str, Decimal]], unit: str) -> None:
    if not rows:
        return
    max_value = max(value for _, value in rows) or Decimal("1")
    width = 760
    height = 80 + 36 * len(rows)
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" role="img">', f"<title>{title}</title>", f'<text x="20" y="30" font-size="18">{title}</text>']
    y = 60
    for label, value in rows:
        bar = int((value / max_value) * Decimal("520"))
        lines.append(f'<text x="20" y="{y + 15}" font-size="12">{label}</text>')
        lines.append(f'<rect x="190" y="{y}" width="{bar}" height="20" fill="#2f6f73" />')
        lines.append(f'<text x="{200 + bar}" y="{y + 15}" font-size="12">{value} {unit}</text>')
        y += 36
    lines.append("</svg>")
    path.write_text("\n".join(lines), encoding="utf-8")


def build_charts(output_dir: Path, trade_rows: list[dict[str, Any]], route_rows: list[dict[str, Any]], transparency_rows: list[dict[str, Any]], painpoint_summary: list[dict[str, Any]], wtp_rows: list[dict[str, Any]], sensitivity_rows: list[dict[str, Any]], unit_rows: list[dict[str, Any]]) -> list[str]:
    """Build reproducible SVG charts from non-empty datasets."""
    charts = output_dir / "latest" / "charts"
    charts.mkdir(parents=True, exist_ok=True)
    outputs = []
    chart_specs = [
        ("trade_value.svg", "Taiwan-US trade value", [(f"{r['period']} {r['trade_direction']}", Decimal(str(r["annual_trade_value_usd"]))) for r in trade_rows], "USD"),
        ("route_cost.svg", "Route base cost by amount", [(r["route_id"], Decimal(str(r["total_cost_usd"]["base"]))) for r in route_rows if r.get("total_cost_usd", {}).get("base") is not None], "USD"),
        ("fee_transparency.svg", "Fee transparency score", [(r["route_id"], Decimal(str(r["fee_transparency_score"]))) for r in transparency_rows if r.get("fee_transparency_score") is not None], "score"),
        ("painpoints.svg", "Pain-point category frequency", [(r.get("label", r.get("platform", "")), Decimal(str(r["count"]))) for r in painpoint_summary if r.get("metric") == "label_frequency"], "records"),
        ("wtp.svg", "Estimated WTP proxy", [(r["scenario"], Decimal(str(r["estimated_wtp_twd"]))) for r in wtp_rows], "TWD"),
        ("wtp_sensitivity.svg", "WTP sensitivity to route-saving bps", [(str(r["value"]), Decimal(str(r["estimated_wtp_twd"]))) for r in sensitivity_rows if r["sensitivity_type"] == "route_saving_bps"], "TWD"),
        ("break_even.svg", "Break-even customer count", [("base", Decimal(str(unit_rows[0]["break_even_customer_count"]))) if unit_rows and unit_rows[0]["break_even_customer_count"] is not None else ("base", Decimal("0"))], "customers"),
    ]
    for filename, title, rows, unit in chart_specs:
        if rows and any(value > 0 for _, value in rows):
            path = charts / filename
            _simple_svg_chart(path, title, rows[:12], unit)
            outputs.append(str(path))
    (charts / "chart_notes.json").write_text(json.dumps({"notes": "Charts are generated from processed public-data proxies and configured assumptions. Axes start at zero."}, indent=2), encoding="utf-8")
    outputs.append(str(charts / "chart_notes.json"))
    return outputs


def build_demand_evidence(*, offline: bool = False, section: str | None = None, input_dir: Path | str = "data", output_dir: Path | str = "data/processed/demand", skip_charts: bool = False) -> tuple[int, dict[str, Any]]:
    """Run the public demand evidence pipeline."""
    root = PROJECT_ROOT
    input_root = Path(input_dir)
    output_root = Path(output_dir)
    if not input_root.is_absolute():
        input_root = root / input_root
    if not output_root.is_absolute():
        output_root = root / output_root
    manual_dir = input_root / "manual" / "demand"
    if not manual_dir.exists():
        manual_dir = root / "data" / "manual" / "demand"
    raw_dir = input_root / "raw" / "demand"
    started = utc_now()
    statuses = []
    sources = load_source_registry()
    collectable = collectable_sources(sources)
    for source in collectable:
        if source.requires_manual_import and source.source_url and source.source_url.startswith("data/manual/"):
            _preserve_raw(root / source.source_url, raw_dir)

    sme_rows = sme_market_context(_read_csv(manual_dir / "sme_statistics.csv"), iso_z(utc_now()))
    statuses.append(("SME market context", "SUCCESS" if sme_rows else "FAILED"))
    trade_rows = analyze_trade_corridor(_read_csv(manual_dir / "trade_corridor.csv"), iso_z(utc_now()))
    statuses.append(("Taiwan-US trade corridor", "SUCCESS" if trade_rows else "FAILED"))
    fx_flow_rows = _read_csv(manual_dir / "fx_flows.csv")
    statuses.append(("FX flow statistics", "SUCCESS" if fx_flow_rows else "SKIPPED"))
    fee_rows = _read_csv(manual_dir / "public_fee_benchmarks.csv")
    statuses.append(("Public fee benchmarks", "SUCCESS" if len(fee_rows) >= 3 else "FAILED"))
    painpoints, painpoint_summary = normalize_painpoints(_read_csv(manual_dir / "public_painpoints.csv"))
    statuses.append(("Public pain-point sample", "SUCCESS" if painpoints else "SKIPPED: no approved input"))
    route_rows = _read_json(input_root / "processed" / "latest" / "route_cost_comparison.json")
    statuses.append(("Route-cost evidence", "SUCCESS" if route_rows else "FAILED"))
    wtp_assumptions = load_yaml(root / "config" / "wtp_assumptions.yaml")
    wtp_rows = calculate_wtp(wtp_assumptions)
    sensitivity_rows = sensitivity_analysis(wtp_assumptions)
    statuses.append(("WTP proxy", "SUCCESS"))
    competitor_rows = normalize_competitor_pricing(_read_csv(manual_dir / "competitor_pricing.csv"))
    transparency_rows = route_fee_transparency(route_rows)
    total_smes = Decimal(str(sme_rows[0]["total_sme_count"])) if sme_rows else Decimal("0")
    market_rows = market_size_scenarios(total_smes, wtp_rows, wtp_assumptions) if total_smes else []
    unit_rows = unit_economics(wtp_assumptions)
    trends_rows = _read_csv(manual_dir / "google_trends.csv")
    trends_rows = [{**row, "is_customer_count": False, "limitation": "Google Trends is a relative index and not purchase intent."} for row in trends_rows]

    evidence_items = [
        _evidence("ev_sme_count", "RQ1", "Target customer segment exists as broad SME context.", "total_sme_count", total_smes, "SMEs", "2024", "tw_moea_sme_statistics", "https://www.moeasmea.gov.tw/", "sme_market", "primary_official", "context_only", "SME counts are not StableRoute customer counts."),
        _evidence("ev_trade", "RQ2", "Taiwan-US trade corridor is economically meaningful.", "annual_trade_value_usd", sum(Decimal(str(r["annual_trade_value_usd"])) for r in trade_rows if r["period"] == "2024"), "USD", "2024", "tw_us_trade_sample", "https://portal.sw.nat.gov.tw/", "trade_corridor", "primary_official", "strong_proxy", "Trade value is not SME payment volume."),
        _evidence("ev_fx_flow", "RQ2", "Macroeconomic FX flows indicate international payment activity.", "disbursements", fx_flow_rows[0]["disbursements"] if fx_flow_rows else None, "USD", "2024", "central_bank_fx_flow_sample", "https://www.cbc.gov.tw/", "foreign_exchange_flow", "primary_official", "context_only", "Macro flows are not addressable revenue."),
        _evidence("ev_fees", "RQ3", "Existing process includes variable and opaque fee components.", "fee_benchmark_count", len(fee_rows), "benchmarks", None, "public_fee_benchmarks", "data/manual/demand/public_fee_benchmarks.csv", "bank_fee", "manual_proxy", "strong_proxy", "Public list prices can omit negotiated customer terms."),
        _evidence("ev_routes", "RQ4", "Payment routes have materially different calculated costs.", "route_rows", len(route_rows), "routes", None, "route_cost_comparison", "data/processed/latest/route_cost_comparison.json", "route_cost_comparison", "manual_proxy", "direct", "Route outputs are scenario calculations."),
        _evidence("ev_wtp", "RQ6", "Estimated WTP proxy can be calculated from value-based assumptions.", "estimated_wtp_twd", next(row["estimated_wtp_twd"] for row in wtp_rows if row["scenario"] == "base_sme"), "TWD/month", None, "wtp_assumptions", "config/wtp_assumptions.yaml", "wtp_proxy", "manual_proxy", "weak_proxy", "WTP is estimated, not validated."),
    ]
    strength_rows = [score_evidence(item) for item in evidence_items]
    claim_validation = validate_claims([item.model_dump(mode="json") for item in evidence_items])
    summary = {
        "calculation_started_at": iso_z(started),
        "calculation_completed_at": iso_z(utc_now()),
        "source_count": len(sources),
        "processed_source_count": len(collectable),
        "evidence_item_count": len(evidence_items),
        "strong_evidence_items": sum(1 for row in strength_rows if row.evidence_strength_level == "strong"),
        "moderate_evidence_items": sum(1 for row in strength_rows if row.evidence_strength_level == "moderate"),
        "weak_or_contextual_items": sum(1 for row in strength_rows if row.evidence_strength_level in {"weak", "contextual_only"}),
        "unsupported_claims": [key for key, value in claim_validation.items() if value["status"] == "unsupported"],
        "proxy_only_claims": [key for key, value in claim_validation.items() if value["status"] == "proxy_only"],
        "painpoint_count": len(painpoints),
        "minimum_viable_evidence_available": bool(sme_rows and trade_rows and len(fee_rows) >= 3 and route_rows and wtp_rows),
        "limitations": "Public-data proxies do not validate actual customer intent, purchase behavior, legal treatment, or negotiated enterprise pricing.",
        "offline": offline,
        "output_files": {},
    }
    report = build_report(summary)

    csv_outputs = {
        "evidence_items.csv": [item.model_dump(mode="json") for item in evidence_items],
        "evidence_strength.csv": [row.model_dump(mode="json") for row in strength_rows],
        "sme_market_context.csv": sme_rows,
        "trade_corridor_analysis.csv": trade_rows,
        "fee_transparency.csv": transparency_rows,
        "public_painpoints.csv": painpoints,
        "painpoint_summary.csv": painpoint_summary,
        "competitor_pricing.csv": competitor_rows,
        "wtp_proxy.csv": wtp_rows,
        "wtp_sensitivity.csv": sensitivity_rows,
        "market_size_scenarios.csv": market_rows,
        "unit_economics.csv": unit_rows,
    }
    for filename, rows in csv_outputs.items():
        summary["output_files"][filename] = write_csv(output_root, filename, rows)
    summary["output_files"].update(write_demand_json(output_root, {"evidence_items.json": evidence_items, "claim_validation.json": claim_validation, "demand_evidence_summary.json": summary}))
    summary["output_files"]["demand_evidence_report.md"] = write_markdown(output_root, "demand_evidence_report.md", report)
    if not skip_charts:
        summary["output_files"]["charts"] = build_charts(output_root, trade_rows, route_rows, transparency_rows, painpoint_summary, wtp_rows, sensitivity_rows, unit_rows)
    write_demand_json(output_root, {"demand_evidence_summary.json": summary})
    for idx, (name, status) in enumerate(statuses + [("Report generation", "SUCCESS")], start=1):
        print(f"[{idx}/{len(statuses) + 1}] {name:<34} {status}")
    print("\nDemand Evidence Summary:")
    print(f"- Strong evidence items: {summary['strong_evidence_items']}")
    print(f"- Moderate evidence items: {summary['moderate_evidence_items']}")
    print(f"- Weak/contextual items: {summary['weak_or_contextual_items']}")
    print(f"- Unsupported claims: {len(summary['unsupported_claims'])}")
    print(f"- Output: {output_root / 'latest' / 'demand_evidence_report.md'}")
    return (0 if summary["minimum_viable_evidence_available"] else 2), summary
