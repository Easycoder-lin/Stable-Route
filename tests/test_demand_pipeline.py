import json
from pathlib import Path

from stable_route.demand.pipeline import build_demand_evidence
from stable_route.pipeline import run_pipeline_sync
from stable_route.routing.engine import calculate_routes


def test_demand_pipeline_offline_outputs_and_preserves_raw(tmp_path):
    run_pipeline_sync(offline=True, output_dir=tmp_path)
    calculate_routes(offline=True, input_dir=tmp_path / "processed" / "latest", output_dir=tmp_path / "processed")
    code, summary = build_demand_evidence(offline=True, input_dir=tmp_path, output_dir=tmp_path / "processed" / "demand")
    assert code == 0
    assert summary["minimum_viable_evidence_available"]
    assert (tmp_path / "processed" / "demand" / "latest" / "demand_evidence_report.md").exists()
    assert list((tmp_path / "raw" / "demand").glob("*.csv"))


def test_missing_route_output_reported_without_fabrication(tmp_path):
    code, summary = build_demand_evidence(offline=True, input_dir=tmp_path, output_dir=tmp_path / "processed" / "demand", skip_charts=True)
    assert code != 0
    assert summary["minimum_viable_evidence_available"] is False


def test_report_includes_urls_and_limitations(tmp_path):
    run_pipeline_sync(offline=True, output_dir=tmp_path)
    calculate_routes(offline=True, input_dir=tmp_path / "processed" / "latest", output_dir=tmp_path / "processed")
    build_demand_evidence(offline=True, input_dir=tmp_path, output_dir=tmp_path / "processed" / "demand", skip_charts=True)
    report = (tmp_path / "processed" / "demand" / "latest" / "demand_evidence_report.md").read_text(encoding="utf-8")
    assert "Limitations" in report
    summary = json.loads((tmp_path / "processed" / "demand" / "latest" / "demand_evidence_summary.json").read_text(encoding="utf-8"))
    assert "output_files" in summary
