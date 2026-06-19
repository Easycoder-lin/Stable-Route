import pandas as pd
import pytest

from dashboard.services.data_loader import DashboardDataError, demo_mode_uses_sample_data, load_dashboard_data, resolve_paths


def test_dashboard_data_loader_reads_route_csv_and_json():
    data = load_dashboard_data("demo")
    assert data["routes"]
    assert not data["routes_csv"].empty
    assert "route_id" in data["routes_csv"].columns


def test_missing_optional_files_produce_empty_states(tmp_path):
    missing = tmp_path / "missing.csv"
    from dashboard.services.data_loader import _csv

    frame = _csv(missing, {"a"}, optional=True)
    assert frame.empty
    assert list(frame.columns) == ["a"]


def test_missing_required_columns_clear_error(tmp_path):
    path = tmp_path / "routes.csv"
    pd.DataFrame([{"route_id": "x"}]).to_csv(path, index=False)
    from dashboard.services.data_loader import _csv

    with pytest.raises(DashboardDataError, match="Schema mismatch"):
        _csv(path, {"route_id", "route_name"})


def test_demo_mode_uses_sample_data_only():
    paths = resolve_paths("demo")
    assert paths.sample_data
    assert demo_mode_uses_sample_data()


def test_live_mode_does_not_silently_use_demo():
    paths = resolve_paths("live")
    assert not paths.sample_data
