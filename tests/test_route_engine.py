from decimal import Decimal

from stable_route.pipeline import run_pipeline_sync
from stable_route.routing.engine import calculate_routes


def test_route_engine_offline_uses_snapshots(tmp_path):
    run_pipeline_sync(offline=True, output_dir=tmp_path)
    code, summary = calculate_routes(offline=True, input_dir=tmp_path / "processed" / "latest", output_dir=tmp_path / "processed")
    assert code == 0
    assert summary["routes_completed"] == 4
    assert summary["routes_partial"] >= 1
    assert summary["rankable_routes"] == 4


def test_route_engine_filters_amount(tmp_path):
    run_pipeline_sync(offline=True, output_dir=tmp_path)
    code, summary = calculate_routes(
        amounts=[Decimal("10000")],
        offline=True,
        input_dir=tmp_path / "processed" / "latest",
        output_dir=tmp_path / "processed",
    )
    assert code == 0
    assert summary["payment_amounts"] == ["10000"]


def test_main_pipeline_can_calculate_routes_after_collection(tmp_path):
    run_pipeline_sync(offline=True, output_dir=tmp_path)
    code, summary = calculate_routes(offline=True, input_dir=tmp_path / "processed" / "latest", output_dir=tmp_path / "processed")
    assert code == 0
    assert "route_cost_comparison.csv" in summary["output_files"]
