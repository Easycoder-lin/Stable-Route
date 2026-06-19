import csv
import json

from stable_route.pipeline import run_pipeline_sync
from stable_route.routing.engine import calculate_routes


def test_csv_and_json_exports_contain_required_fields(tmp_path):
    run_pipeline_sync(offline=True, output_dir=tmp_path)
    code, summary = calculate_routes(offline=True, input_dir=tmp_path / "processed" / "latest", output_dir=tmp_path / "processed")
    assert code == 0
    csv_path = tmp_path / "processed" / "latest" / "route_cost_comparison.csv"
    json_path = tmp_path / "processed" / "latest" / "route_cost_comparison.json"
    rankings_path = tmp_path / "processed" / "latest" / "route_rankings.json"
    with csv_path.open("r", encoding="utf-8") as handle:
        row = next(csv.DictReader(handle))
    assert "route_id" in row
    assert "total_cost_usd_base" in row
    with json_path.open("r", encoding="utf-8") as handle:
        routes = json.load(handle)
    assert routes[0]["cost_components"]
    with rankings_path.open("r", encoding="utf-8") as handle:
        rankings = json.load(handle)
    assert "lowest_base_cost" in rankings
