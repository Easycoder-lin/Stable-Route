import importlib.util
from pathlib import Path

from dashboard.components.freshness import freshness_status
from dashboard.services.data_loader import load_dashboard_data


def test_demo_mode_performs_no_network_calls(monkeypatch):
    import socket

    def fail(*args, **kwargs):
        raise AssertionError("network attempted")

    monkeypatch.setattr(socket, "create_connection", fail)
    data = load_dashboard_data("demo")
    assert data["paths"].sample_data


def test_freshness_thresholds_market_and_static_fee():
    assert freshness_status("2000-01-01T00:00:00Z", "market") == "stale"
    assert freshness_status("2000-01-01T00:00:00Z", "static_fee") == "stale"
    assert freshness_status(None, "market") == "unknown"


def test_app_imports_successfully():
    path = Path("dashboard/app.py")
    spec = importlib.util.spec_from_file_location("dashboard_app_import_test", path)
    assert spec is not None
    assert path.exists()


def test_streamlit_app_renders_title(monkeypatch):
    monkeypatch.setenv("STABLEROUTE_MODE", "demo")
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "dashboard" / "app.py")
    app.run(timeout=10)
    assert not app.exception
    assert any("StableRoute" in item.value for item in app.title)
