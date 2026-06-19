import json
from pathlib import Path

import yaml

from scripts import build_final_report
from scripts.validate_report_claims import expected_pdf_name, validate_github_url, validate_report


def _write_csv(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fixture_root(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    latest = root / "data" / "processed" / "latest"
    demand = root / "data" / "processed" / "demand" / "latest"
    latest.mkdir(parents=True)
    demand.mkdir(parents=True)
    (root / "config").mkdir()
    (root / "report" / "sections").mkdir(parents=True)
    route_rows = [
        {
            "route_id": "bank_wire_10000",
            "route_name": "Bank wire benchmark",
            "payment_amount_usd": 10000,
            "data_status": "complete",
            "is_rankable": True,
            "total_cost_usd": {"base": "42.10"},
            "receiver_amount_usd": {"base": "9960.00"},
            "confidence_score": 85,
        },
        {
            "route_id": "max_base_10000",
            "route_name": "MAX Base USDC",
            "payment_amount_usd": 10000,
            "data_status": "partial",
            "is_rankable": False,
            "total_cost_usd": {"base": None},
            "receiver_amount_usd": {"base": None},
            "confidence_score": 55,
        },
    ]
    (latest / "route_cost_comparison.json").write_text(json.dumps(route_rows), encoding="utf-8")
    (demand / "demand_evidence_summary.json").write_text(
        json.dumps(
            {
                "evidence_item_count": 6,
                "strong_evidence_items": 2,
                "moderate_evidence_items": 4,
                "unsupported_claims": [],
            }
        ),
        encoding="utf-8",
    )
    (demand / "claim_validation.json").write_text(
        json.dumps(
            {
                "target_segment_exists": {"status": "supported", "rationale": "Official SME context."},
                "customers_will_pay": {"status": "proxy_only", "rationale": "Proxy only."},
            }
        ),
        encoding="utf-8",
    )
    _write_csv(
        demand / "wtp_proxy.csv",
        "scenario,estimated_wtp_twd,recommended_test_price_twd\n"
        "base_sme,948,948\n"
        "conservative,113,113\n",
    )
    _write_csv(demand / "fee_transparency.csv", "route_id,fee_transparency_score\nbank_wire,82\n")
    _write_csv(demand / "evidence_strength.csv", "evidence_id,evidence_strength_score\nsme,88\n")
    (root / "config" / "demand_sources.yaml").write_text(
        yaml.safe_dump({"sources": [{"source_id": "sme", "source_type": "official", "url": "https://example.test"}]}),
        encoding="utf-8",
    )
    (root / "report" / "sections" / "01_introduction.md").write_text("# 1. Introduction\nIntro text.\n", encoding="utf-8")
    (root / "report" / "sections" / "02_target_customer.md").write_text("# 2. Target Customer\nCustomer text.\n", encoding="utf-8")
    (root / "report" / "sections" / "14_limitations.md").write_text("# 18. Limitations\n- WTP is a proxy.\n", encoding="utf-8")
    return root


def _config(path: Path, student_id: str = "B12345678", github_url: str = "https://github.com/example/stableroute") -> Path:
    data = {
        "project": {"title": "StableRoute", "subtitle": "Settlement intelligence"},
        "student": {"name": "Test Student", "student_id": student_id},
        "course": {"name": "Big Data Systems", "semester": "Spring 2026", "university": "National Taiwan University"},
        "repository": {"github_url": github_url},
        "deployment": {"live_url": ""},
        "report": {"output_filename": "", "generated_at": ""},
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path


def test_expected_pdf_filename_uses_student_id():
    assert expected_pdf_name("B12345678") == "B12345678.pdf"


def test_github_url_validation_rejects_placeholder():
    assert validate_github_url("https://github.com/example/stableroute")
    assert not validate_github_url("https://github.com/yourname/project/extra")


def test_report_validation_rejects_missing_student_id(tmp_path):
    config = _config(tmp_path / "submission.yaml", student_id="")
    report = tmp_path / "final_report.md"
    report.write_text("This demo report uses a WTP proxy.", encoding="utf-8")
    ok, errors, _warnings = validate_report(config, report)
    assert not ok
    assert any("student.student_id" in error for error in errors)


def test_report_validation_rejects_unsupported_claim_wording(tmp_path):
    config = _config(tmp_path / "submission.yaml")
    report = tmp_path / "final_report.md"
    report.write_text("This demo report says guaranteed savings despite proxy evidence.", encoding="utf-8")
    ok, errors, _warnings = validate_report(config, report)
    assert not ok
    assert any("guaranteed savings" in error for error in errors)


def test_markdown_table_formats_missing_values_as_na():
    table = build_final_report.md_table([{"route": "A", "cost": None}], ["route", "cost"])
    assert "|A|N/A|" in table


def test_generate_tables_creates_amount_and_gap_tables(tmp_path, monkeypatch):
    monkeypatch.setattr(build_final_report, "ROOT", tmp_path)
    paths = build_final_report.generate_tables(
        route_rows=[
            {
                "route_name": "Bank",
                "payment_amount_usd": 10000,
                "data_status": "complete",
                "is_rankable": True,
                "total_cost_usd": {"base": "1.23"},
                "receiver_amount_usd": {"base": "9998.77"},
                "confidence_score": 90,
            }
        ],
        demand_summary={"evidence_item_count": 1},
        claims={"customers_will_pay": {"status": "proxy_only"}},
        wtp_rows=[{"scenario": "base_sme", "estimated_wtp_twd": "948"}],
        source_rows=[{"source_id": "sme"}],
        test_status={"status": "passed"},
    )
    assert paths["route_comparison_10000.csv"].exists()
    assert paths["data_gap_summary.csv"].read_text(encoding="utf-8").count("proxy only") == 1


def test_generate_figures_creates_required_svg_files(tmp_path, monkeypatch):
    monkeypatch.setattr(build_final_report, "ROOT", tmp_path)
    paths = build_final_report.generate_figures(
        route_rows=[
            {
                "payment_amount_usd": 10000,
                "route_name": "Bank",
                "total_cost_usd": {"base": "42"},
            }
        ],
        transparency_rows=[{"route_id": "bank", "fee_transparency_score": "82"}],
        wtp_rows=[{"scenario": "base_sme", "estimated_wtp_twd": "948"}],
        evidence_strength_rows=[{"evidence_id": "sme", "evidence_strength_score": "88"}],
        claims={"customers_will_pay": {"status": "proxy_only"}},
    )
    assert {"architecture.svg", "route_cost_comparison.svg", "wtp_scenarios.svg"} <= set(paths)
    assert paths["architecture.svg"].read_text(encoding="utf-8").startswith("<svg")


def test_build_report_blocks_final_pdf_when_metadata_missing(tmp_path, monkeypatch):
    root = _fixture_root(tmp_path)
    monkeypatch.setattr(build_final_report, "ROOT", root)
    monkeypatch.setattr(
        build_final_report,
        "run_validation_command",
        lambda _cmd: {"status": "passed", "returncode": 0, "collected": 1, "passed": 1, "failed": 0, "executed_at": "2026-06-19T00:00:00+00:00"},
    )
    config = _config(root / "config" / "submission.yaml", student_id="", github_url="")
    code, summary = build_final_report.build_report(config, allow_missing_metadata=True)
    assert code == 0
    assert Path(summary["report_markdown"]).exists()
    assert not (root / "dist" / ".pdf").exists()


def test_build_report_writes_manifest_and_checksum_for_valid_metadata(tmp_path, monkeypatch):
    root = _fixture_root(tmp_path)
    monkeypatch.setattr(build_final_report, "ROOT", root)
    monkeypatch.setattr(
        build_final_report,
        "run_validation_command",
        lambda _cmd: {"status": "passed", "returncode": 0, "collected": 1, "passed": 1, "failed": 0, "executed_at": "2026-06-19T00:00:00+00:00"},
    )
    config = _config(root / "config" / "submission.yaml")
    code, summary = build_final_report.build_report(config)
    assert code == 0
    pdf = root / "dist" / "B12345678.pdf"
    manifest = root / "dist" / "submission_manifest.json"
    checksums = root / "dist" / "checksums.sha256"
    assert pdf.exists()
    assert manifest.exists()
    assert checksums.exists()
    assert json.loads(manifest.read_text(encoding="utf-8"))["pdf_filename"] == "B12345678.pdf"
    assert "B12345678.pdf" in checksums.read_text(encoding="utf-8")
    assert summary["test_status"]["status"] == "passed"


def test_generated_report_contains_required_sections(tmp_path, monkeypatch):
    root = _fixture_root(tmp_path)
    monkeypatch.setattr(build_final_report, "ROOT", root)
    monkeypatch.setattr(
        build_final_report,
        "run_validation_command",
        lambda _cmd: {"status": "passed", "returncode": 0, "collected": 1, "passed": 1, "failed": 0, "executed_at": "2026-06-19T00:00:00+00:00"},
    )
    config = _config(root / "config" / "submission.yaml")
    _code, summary = build_final_report.build_report(config)
    text = Path(summary["report_markdown"]).read_text(encoding="utf-8")
    for heading in ["# 1. Introduction", "# 5. Willingness-to-Pay Proxy", "# 14. Results", "# 19. Conclusion"]:
        assert heading in text
    assert "Proxy Only" in text
    assert "demo" in text.lower()
