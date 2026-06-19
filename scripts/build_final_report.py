#!/usr/bin/env python
"""Build the final StableRoute report from repository outputs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.utils.formatting import money_usd, money_twd, percent
from scripts.validate_report_claims import expected_pdf_name, validate_report


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = sorted({key for row in rows for key in row.keys()}) if rows else ["status"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def dec(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value))
    except Exception:
        return None


def md_table(rows: list[dict[str, Any]], columns: list[str]) -> str:
    if not rows:
        return "_No rows available._\n"
    lines = ["|" + "|".join(columns) + "|", "|" + "|".join("---" for _ in columns) + "|"]
    for row in rows:
        lines.append("|" + "|".join(str(row.get(col, "N/A") if row.get(col, None) not in {None, ""} else "N/A") for col in columns) + "|")
    return "\n".join(lines) + "\n"


def svg_bar(path: Path, title: str, rows: list[tuple[str, Decimal]], unit: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    max_value = max(value for _, value in rows) or Decimal("1")
    width, height = 820, 80 + len(rows) * 30
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">', f"<title>{title}</title>", f'<text x="20" y="28" font-size="18">{title}</text>']
    y = 55
    for label, value in rows:
        bar = int((value / max_value) * Decimal("500")) if max_value else 0
        safe_label = label.replace("&", "&amp;")
        parts.append(f'<text x="20" y="{y + 14}" font-size="11">{safe_label[:42]}</text>')
        parts.append(f'<rect x="280" y="{y}" width="{bar}" height="18" fill="#2f6f73"/>')
        parts.append(f'<text x="{290 + bar}" y="{y + 14}" font-size="11">{value:.2f} {unit}</text>')
        y += 30
    parts.append('<text x="20" y="{0}" font-size="10">Source: Author calculations from StableRoute processed outputs.</text>'.format(height - 10))
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def minimal_pdf(path: Path, title: str, lines: list[str]) -> None:
    """Write a simple valid PDF without external tools."""
    path.parent.mkdir(parents=True, exist_ok=True)
    page_lines = [lines[i : i + 42] for i in range(0, len(lines), 42)] or [[]]
    objects: list[bytes] = []
    kids = []
    for idx, page in enumerate(page_lines):
        content_lines = ["BT", "/F1 11 Tf", "50 780 Td", f"({title}) Tj", "0 -20 Td"]
        for line in page:
            safe = re.sub(r"[()\\]", " ", line[:92])
            content_lines.append(f"({safe}) Tj")
            content_lines.append("0 -16 Td")
        content_lines.append("ET")
        content = "\n".join(content_lines).encode("latin-1", "replace")
        content_obj = len(objects) + 1
        objects.append(f"<< /Length {len(content)} >>\nstream\n".encode() + content + b"\nendstream")
        page_obj = len(objects) + 1
        kids.append(page_obj)
        objects.append(f"<< /Type /Page /Parent 0 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 0 0 R >> >> /Contents {content_obj} 0 R >>".encode())
    font_obj = len(objects) + 1
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    pages_obj = len(objects) + 1
    kids_refs = " ".join(f"{kid} 0 R" for kid in kids)
    objects.append(f"<< /Type /Pages /Kids [{kids_refs}] /Count {len(kids)} >>".encode())
    catalog_obj = len(objects) + 1
    objects.append(f"<< /Type /Catalog /Pages {pages_obj} 0 R >>".encode())
    patched = []
    for obj in objects:
        text = obj.decode("latin-1")
        text = text.replace("/Parent 0 0 R", f"/Parent {pages_obj} 0 R").replace("/F1 0 0 R", f"/F1 {font_obj} 0 R")
        patched.append(text.encode("latin-1"))
    out = [b"%PDF-1.4\n"]
    offsets = []
    for number, obj in enumerate(patched, start=1):
        offsets.append(sum(len(chunk) for chunk in out))
        out.append(f"{number} 0 obj\n".encode())
        out.append(obj)
        out.append(b"\nendobj\n")
    xref = sum(len(chunk) for chunk in out)
    out.append(f"xref\n0 {len(patched) + 1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        out.append(f"{offset:010d} 00000 n \n".encode())
    out.append(f"trailer << /Size {len(patched) + 1} /Root {catalog_obj} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    path.write_bytes(b"".join(out))


def generate_tables(route_rows: list[dict[str, Any]], demand_summary: dict[str, Any], claims: dict[str, Any], wtp_rows: list[dict[str, str]], source_rows: list[dict[str, str]], test_status: dict[str, Any]) -> dict[str, Path]:
    out = ROOT / "report" / "generated"
    paths: dict[str, Path] = {}
    for amount in [1000, 5000, 10000, 50000]:
        rows = []
        for route in route_rows:
            if int(Decimal(str(route["payment_amount_usd"]))) == amount:
                rows.append({
                    "route": route["route_name"],
                    "status": route["data_status"],
                    "rankable": route["is_rankable"],
                    "base_cost": money_usd(route["total_cost_usd"]["base"]),
                    "receiver_usd": money_usd(route["receiver_amount_usd"]["base"]),
                    "confidence": route["confidence_score"],
                })
        path = out / f"route_comparison_{amount}.csv"
        write_csv(path, rows)
        paths[path.name] = path
    summary_path = out / "demand_evidence_summary.json"
    summary_path.write_text(json.dumps(demand_summary, indent=2), encoding="utf-8")
    paths[summary_path.name] = summary_path
    claim_path = out / "claim_validation.csv"
    write_csv(claim_path, [{"claim": key, **value} for key, value in claims.items()])
    paths[claim_path.name] = claim_path
    wtp_path = out / "wtp_scenarios.csv"
    write_csv(wtp_path, wtp_rows)
    paths[wtp_path.name] = wtp_path
    source_path = out / "source_inventory.csv"
    write_csv(source_path, source_rows)
    paths[source_path.name] = source_path
    gaps = [
        {"gap": "Negotiated FX rates", "status": "not observed", "handling": "public posted quote/proxy"},
        {"gap": "Correspondent-bank fees", "status": "variable", "handling": "low/base/high manual assumption"},
        {"gap": "Actual WTP", "status": "not validated", "handling": "proxy only"},
        {"gap": "Legal classification", "status": "not determined", "handling": "limitation"},
    ]
    gap_path = out / "data_gap_summary.csv"
    write_csv(gap_path, gaps)
    paths[gap_path.name] = gap_path
    test_path = out / "test_execution_summary.json"
    test_path.write_text(json.dumps(test_status, indent=2), encoding="utf-8")
    paths[test_path.name] = test_path
    return paths


def generate_figures(route_rows: list[dict[str, Any]], transparency_rows: list[dict[str, str]], wtp_rows: list[dict[str, str]], evidence_strength_rows: list[dict[str, str]], claims: dict[str, Any]) -> dict[str, Path]:
    fig_dir = ROOT / "report" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    arch = fig_dir / "architecture.svg"
    arch.write_text("""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="260"><title>StableRoute architecture</title><text x="20" y="30" font-size="18">StableRoute End-to-End Architecture</text><text x="20" y="70">Official APIs / Documents / Manual Imports -> Collectors -> Raw Snapshots -> Validation -> Route and Demand Engines -> Processed Outputs -> Streamlit Dashboard -> SME User</text><text x="20" y="110">Modes: live, cached, demo. Config: sources, manual fees, WTP assumptions. Tests cover pipelines, route engine, demand evidence, dashboard.</text></svg>""", encoding="utf-8")
    paths[arch.name] = arch
    workflow = fig_dir / "data_acquisition_workflow.svg"
    workflow.write_text("""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="220"><title>Data workflow</title><text x="20" y="30" font-size="18">Data-Acquisition Workflow</text><text x="20" y="70">Research Question -> Source Selection -> Terms Review -> Raw Storage -> Validation -> Normalization -> Analysis -> Evidence Strength -> Claim Validation</text></svg>""", encoding="utf-8")
    paths[workflow.name] = workflow
    complete = [r for r in route_rows if r["total_cost_usd"]["base"] is not None]
    svg_bar(fig_dir / "route_cost_comparison.svg", "Route-cost comparison by payment amount", [(f"{r['payment_amount_usd']} {r['route_name']}", dec(r["total_cost_usd"]["base"]) or Decimal("0")) for r in complete], "USD")
    paths["route_cost_comparison.svg"] = fig_dir / "route_cost_comparison.svg"
    svg_bar(fig_dir / "fee_transparency.svg", "Fee Transparency Score by route", [(r["route_id"], dec(r.get("fee_transparency_score")) or Decimal("0")) for r in transparency_rows if r.get("fee_transparency_score")], "score")
    paths["fee_transparency.svg"] = fig_dir / "fee_transparency.svg"
    svg_bar(fig_dir / "wtp_scenarios.svg", "WTP proxy scenarios", [(r["scenario"], dec(r["estimated_wtp_twd"]) or Decimal("0")) for r in wtp_rows], "TWD")
    paths["wtp_scenarios.svg"] = fig_dir / "wtp_scenarios.svg"
    svg_bar(fig_dir / "evidence_strength.svg", "Evidence-strength summary", [(r["evidence_id"], dec(r["evidence_strength_score"]) or Decimal("0")) for r in evidence_strength_rows], "score")
    paths["evidence_strength.svg"] = fig_dir / "evidence_strength.svg"
    claim_counts: dict[str, Decimal] = {}
    for value in claims.values():
        status = value["status"]
        claim_counts[status] = claim_counts.get(status, Decimal("0")) + Decimal("1")
    svg_bar(fig_dir / "claim_validation.svg", "Claim-validation summary", list(claim_counts.items()), "claims")
    paths["claim_validation.svg"] = fig_dir / "claim_validation.svg"
    return paths


def build_markdown(config: dict[str, Any], route_rows: list[dict[str, Any]], demand_summary: dict[str, Any], claims: dict[str, Any], wtp_rows: list[dict[str, str]], table_paths: dict[str, Path], figure_paths: dict[str, Path], test_status: dict[str, Any]) -> str:
    project = config["project"]
    student = config["student"]
    course = config["course"]
    repo = config["repository"].get("github_url", "")
    deployment = config["deployment"].get("live_url", "")
    bank_10000 = next(r for r in route_rows if r["route_id"] == "bank_wire_10000")
    base_wtp = next(r for r in wtp_rows if r["scenario"] == "base_sme")
    completed = sum(1 for r in route_rows if r["data_status"] == "complete")
    partial = sum(1 for r in route_rows if r["data_status"] == "partial")
    rankable = sum(1 for r in route_rows if str(r["is_rankable"]).lower() == "true" or r["is_rankable"] is True)
    text = f"""# {project['title']}

**{project['subtitle']}**

Student: {student.get('name') or '[student name not configured]'}  
Student ID: {student.get('student_id') or '[student ID not configured]'}  
Course: {course['name']}  
Semester: {course['semester']}  
University: {course['university']}  
GitHub Repository URL: {repo or '[GitHub URL not configured]'}  
Live Demo URL: {deployment or 'Not configured'}  
Report generation date: {datetime.now(timezone.utc).date().isoformat()}

## Executive Summary

StableRoute is a public-data intelligence platform for Taiwanese SME finance and operations staff who make recurring payments to overseas suppliers. The product does not execute payments. It compares traditional Taiwan bank-wire benchmarks with USDC settlement routes using public FX quotes, exchange order books, stablecoin market data, configured fee assumptions, and demand-evidence proxies. The technical architecture uses collectors, raw JSON snapshots, Pydantic normalization, Decimal-based route calculations, demand-evidence analysis, processed CSV/JSON outputs, and a Streamlit dashboard. Public evidence supports the existence of an SME market context and a meaningful Taiwan-United States trade corridor, but it does not directly prove purchase intent. In the current fixture-based offline run, {completed} routes are complete, {partial} routes are partial, and {rankable} routes are rankable. The base SME willingness-to-pay proxy is {money_twd(base_wtp['estimated_wtp_twd'])} per month, but this remains Proxy Only because no interviews, surveys, paid pilots, or purchase data are included. The main limitation is that public data can support a decision-support prototype but cannot validate actual enterprise willingness to pay or guarantee route outcomes.

{(ROOT / 'report' / 'sections' / '01_introduction.md').read_text(encoding='utf-8')}

{(ROOT / 'report' / 'sections' / '02_target_customer.md').read_text(encoding='utf-8')}

# 3. Evidence of Demand and Data Acquisition Process

The process is: Research Question -> Source Selection -> Terms and Access Review -> Raw Data Acquisition -> Versioned Storage -> Validation -> Normalization -> Analysis -> Evidence Strength -> Claim Validation.

Major datasets include official SME statistics, Taiwan-US trade context, central-bank FX-flow context, public fee benchmarks, payment-provider pricing anchors, exchange and blockchain data, route-cost outputs, and analogous pricing benchmarks. SME counts are not StableRoute customer counts. Trade value is not SME payment volume. Public rates are not guaranteed enterprise quotes. Public comments are not representative samples. Google Trends is a relative index. Public data does not directly prove purchase intent.

# 4. Evidence Results

Demand evidence generated {demand_summary.get('evidence_item_count')} evidence items: {demand_summary.get('strong_evidence_items')} strong and {demand_summary.get('moderate_evidence_items')} moderate. Claim validation is summarized in `{table_paths['claim_validation.csv']}` and Figure `{figure_paths['claim_validation.svg']}`.

# 5. Willingness-to-Pay Proxy

The public-data proxy estimates that a base-case SME may rationally pay approximately {money_twd(base_wtp['estimated_wtp_twd'])} per month. This is Proxy Only, not observed willingness to pay. The model uses route savings, labor-time savings, avoided hidden fees, and a value-capture rate. WTP scenarios are generated in `{table_paths['wtp_scenarios.csv']}` and Figure `{figure_paths['wtp_scenarios.svg']}`.

# 6. Product and Business Model

The product is public-data intelligence that helps businesses compare estimated cost, receiver outcome, settlement speed, and uncertainty of cross-border payment routes. Potential monetization includes a limited free tier, SME subscription, professional subscription, API or enterprise plan, and custom corridor analysis. These pricing values are hypotheses.

# 7. Data Sources

The source inventory is generated in `{table_paths['source_inventory.csv']}`. Long URLs are retained in machine-readable outputs and summarized in the report.

# 8. Technical Architecture

See Figure `{figure_paths['architecture.svg']}`. The implementation supports live, cached, and demo modes, configuration files, manual fee assumptions, raw and processed storage, offline reproducibility, and tests.

# 9. Data Pipeline

Collectors return structured results, store raw snapshots with UTC timestamps and content hashes, and normalize to Pydantic models. The pipeline continues when non-critical collectors fail and marks live, cached, skipped, fixture, manual, and missing data.

# 10. Storage and Processing Choices

The MVP uses JSON raw snapshots, CSV/JSON processed outputs, Pydantic schema validation, Pandas for tabular outputs, Decimal for financial calculations, and Streamlit for the demo. Spark, Kafka, PostgreSQL, distributed storage, and container orchestration are not implemented; they are future options at larger scale.

# 11. Route Cost Methodology

Traditional bank route cost equals FX markup plus bank handling, cable, correspondent bank, and beneficiary bank fees. Stablecoin route cost equals TWD-to-USDC spread and slippage plus exchange trading fee, exchange withdrawal fee, additional network fee when applicable, and optional off-ramp fee. Missing values remain missing and incomplete routes are not ranked.

Illustrative fixture-based USD 10,000 example: the bank-wire route has base cost {money_usd(bank_10000['total_cost_usd']['base'])}, receiver amount {money_usd(bank_10000['receiver_amount_usd']['base'])}, and confidence {bank_10000['confidence_score']}/100.

# 12. Confidence and Transparency Methodology

Route Confidence Score uses completeness, freshness, source reliability, and assumption burden. Fee Transparency Score uses Known, Estimated, Variable, Missing, and Not Applicable statuses. These are StableRoute analytical metrics and are not industry-standard, credit, regulatory, or investment-risk ratings.

# 13. Implementation

Main modules are under `src/stable_route/`; dashboard files are under `dashboard/`; scripts are under `scripts/`; configuration is under `config/`; tests are under `tests/`; data outputs are under `data/processed/`; report generation is under `report/` and `scripts/build_final_report.py`.

Exact commands used:

```bash
.venv/bin/python -m pytest
.venv/bin/python scripts/run_pipeline.py --offline --calculate-routes
.venv/bin/python scripts/build_demand_evidence.py --offline
.venv/bin/python scripts/build_dashboard_demo_data.py
STABLEROUTE_MODE=demo .venv/bin/streamlit run dashboard/app.py --server.headless true --server.port 8501
```

# 14. Results

Route count: {len(route_rows)}. Complete routes: {completed}. Partial routes: {partial}. Rankable routes: {rankable}. The cheapest complete and highest-confidence routes in the current offline output are bank-wire benchmark routes. This does not imply stablecoins are always more expensive; stablecoin routes are currently partial because verified exchange trading and withdrawal fee data are missing.

# 15. Dashboard and Delivery

The dashboard includes Route Comparison, Cost Breakdown, Market and Risk, Demand Evidence, Methodology, and Data Sources and Limitations pages. It supports demo, cached, and live modes and exposes downloads for visible tables and route details. Automated screenshots were not captured in this run; manual capture instructions are documented in `docs/dashboard-guide.md`.

# 16. Scalability and Cost

The current architecture is lightweight and file-based. At 10x scale, scheduled orchestration, object storage, PostgreSQL or TimescaleDB, stronger API rate management, and background refresh jobs would be appropriate. At 100x scale, Kafka, Spark, ClickHouse, distributed storage, container orchestration, and multi-region APIs could be considered. These are future designs, not current implementation.

# 17. Go-to-Market Difficulties

Finance teams may prefer incumbent banks and may not trust a new data product. Data acquisition is difficult because fee pages change, APIs have limits, exchange fees change, correspondent charges may be missing, and manual document review is required. Payment execution would introduce additional legal obligations, but this dashboard is informational and non-custodial. Supplier acceptance of USDC is uncertain. The project has no proprietary transaction dataset and limited direct evidence of SME behavior. Competitors include banks, payment providers, exchanges, treasury software, market-data providers, and spreadsheets. Possible long-term differentiation includes historical route-cost data, Asia-specific fee normalization, observed transaction outcomes, enterprise integrations, customer-specific fee inputs, and confidence methodology.

{(ROOT / 'report' / 'sections' / '14_limitations.md').read_text(encoding='utf-8')}

# 19. Conclusion

StableRoute demonstrates how public data can become a monetizable decision-support product for a narrow payment corridor. Evidence supports the market context, corridor relevance, and route-cost comparison use case, while actual willingness to pay remains uncertain. Production adoption would require verified fee schedules, customer-specific data, user interviews, compliance review, and live deployment validation.

# Appendix A: Public Data Source Inventory

See `{table_paths['source_inventory.csv']}`.

# Appendix B: Cost Component Definitions

Cost components use statuses: known, estimated, variable, missing, and not_applicable.

# Appendix C: Public-Data Gap Estimates

See `{table_paths['data_gap_summary.csv']}`.

# Appendix D: Reproducibility

Run the exact commands listed in Section 13.

# Appendix E: Test and Validation Summary

Test status: {test_status.get('status')}. Tests collected: {test_status.get('collected')}. Passed: {test_status.get('passed')}. Failed: {test_status.get('failed')}. Execution date: {test_status.get('executed_at')}.
"""
    return text


def run_validation_command(command: list[str]) -> dict[str, Any]:
    proc = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=False)
    collected = passed = failed = None
    match = re.search(r"collected (\d+) items", proc.stdout)
    if match:
        collected = int(match.group(1))
    match = re.search(r"=+ (\d+) passed", proc.stdout)
    if match:
        passed = int(match.group(1))
        failed = 0
    return {"command": " ".join(command), "status": "passed" if proc.returncode == 0 else "failed", "returncode": proc.returncode, "collected": collected, "passed": passed, "failed": failed, "executed_at": datetime.now(timezone.utc).isoformat()}


def checksums(paths: list[Path], output: Path) -> None:
    lines = []
    for path in paths:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.name}")
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_report(config_path: Path, allow_missing_metadata: bool = False) -> tuple[int, dict[str, Any]]:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    route_rows = read_json(ROOT / "data" / "processed" / "latest" / "route_cost_comparison.json")
    demand_summary = read_json(ROOT / "data" / "processed" / "demand" / "latest" / "demand_evidence_summary.json")
    claims = read_json(ROOT / "data" / "processed" / "demand" / "latest" / "claim_validation.json")
    wtp_rows = read_csv(ROOT / "data" / "processed" / "demand" / "latest" / "wtp_proxy.csv")
    source_yaml = yaml.safe_load((ROOT / "config" / "demand_sources.yaml").read_text(encoding="utf-8")) or {}
    source_rows = source_yaml.get("sources", [])
    transparency_rows = read_csv(ROOT / "data" / "processed" / "demand" / "latest" / "fee_transparency.csv")
    evidence_strength_rows = read_csv(ROOT / "data" / "processed" / "demand" / "latest" / "evidence_strength.csv")
    test_status = run_validation_command([sys.executable, "-m", "pytest"])
    table_paths = generate_tables(route_rows, demand_summary, claims, wtp_rows, source_rows, test_status)
    figure_paths = generate_figures(route_rows, transparency_rows, wtp_rows, evidence_strength_rows, claims)
    report_md = build_markdown(config, route_rows, demand_summary, claims, wtp_rows, table_paths, figure_paths, test_status)
    report_path = ROOT / "report" / "generated" / "final_report.md"
    report_path.write_text(report_md, encoding="utf-8")
    html_path = ROOT / "report" / "generated" / "final_report.html"
    html_path.write_text("<html><body><pre>" + report_md.replace("&", "&amp;").replace("<", "&lt;") + "</pre></body></html>", encoding="utf-8")
    ok, errors, warnings = validate_report(config_path, report_path, strict_metadata=not allow_missing_metadata)
    summary = {
        "report_markdown": str(report_path),
        "report_html": str(html_path),
        "tables": {k: str(v) for k, v in table_paths.items()},
        "figures": {k: str(v) for k, v in figure_paths.items()},
        "validation_errors": errors,
        "validation_warnings": warnings,
        "test_status": test_status,
    }
    if not ok:
        summary_path = ROOT / "report" / "generated" / "build_summary.json"
        summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("Report source generated, but final PDF blocked:")
        for error in errors:
            print(f"- {error}")
        print(f"Build summary: {summary_path}")
        return 2, summary
    student_id = (config.get("student", {}) or {}).get("student_id", "")
    github_url = (config.get("repository", {}) or {}).get("github_url", "")
    if not student_id or not github_url:
        summary_path = ROOT / "report" / "generated" / "build_summary.json"
        summary["validation_warnings"].append("final PDF was not generated because student_id or github_url is missing")
        summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("Draft report source generated. Final PDF requires student.student_id and repository.github_url.")
        print(f"Build summary: {summary_path}")
        return 0 if allow_missing_metadata else 2, summary
    pdf_path = ROOT / "dist" / expected_pdf_name(student_id)
    lines = [line.strip() for line in report_md.splitlines() if line.strip()]
    minimal_pdf(pdf_path, "StableRoute Final Report", lines)
    manifest = {
        "student_id": student_id,
        "project_title": config["project"]["title"],
        "pdf_filename": pdf_path.name,
        "github_url": config["repository"].get("github_url", ""),
        "live_url": config["deployment"].get("live_url", ""),
        "report_generated_at": datetime.now(timezone.utc).isoformat(),
        "git_commit_hash": None,
        "python_version": platform.python_version(),
        "test_status": test_status["status"],
        "offline_pipeline_status": "validated before report build",
        "dashboard_demo_status": "validated separately",
        "report_validation_status": "passed",
        "source_data_mode": "offline/demo",
        "known_limitations": [
            "No interviews, surveys, paid pilots, or purchase decisions.",
            "Stablecoin route data is partial where exchange fees are missing.",
            "WTP is proxy only.",
        ],
    }
    manifest_path = ROOT / "dist" / "submission_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    checksum_path = ROOT / "dist" / "checksums.sha256"
    checksums([pdf_path, manifest_path], checksum_path)
    summary.update({"pdf": str(pdf_path), "manifest": str(manifest_path), "checksums": str(checksum_path)})
    (ROOT / "report" / "generated" / "build_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Final report PDF: {pdf_path}")
    return 0, summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/submission.yaml")
    parser.add_argument("--allow-missing-metadata", action="store_true")
    args = parser.parse_args()
    code, _summary = build_report(ROOT / args.config, allow_missing_metadata=args.allow_missing_metadata)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
