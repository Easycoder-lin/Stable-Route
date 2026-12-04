import json
from datetime import datetime, timedelta, timezone

from stable_route.models.common import CollectionResult, CollectionStatus, utc_now
from stable_route.storage.raw_store import RawStore


def test_raw_snapshots_unique_and_hashed(tmp_path):
    store = RawStore(tmp_path)
    result1 = CollectionResult(
        source="max_exchange",
        status=CollectionStatus.SUCCESS,
        collected_at=utc_now(),
        request_metadata={"apikey": "secret"},
        raw_payload={"ok": True},
        data_freshness="live",
    )
    result2 = result1.model_copy(update={"raw_payload": {"ok": False}})
    path1 = store.save(result1)
    path2 = store.save(result2)
    assert path1 != path2
    first = json.loads(path1.read_text(encoding="utf-8"))
    second = json.loads(path2.read_text(encoding="utf-8"))
    assert first["collected_at"] == second["collected_at"]
    assert first["raw_payload"] == {"ok": True}
    assert second["raw_payload"] == {"ok": False}
    assert first["content_hash"].startswith("sha256:")
    assert first["content_hash"] != second["content_hash"]
    assert first["request_metadata"]["apikey"] == "[REDACTED]"


def test_latest_raw_snapshot_accepts_legacy_names_and_orders_by_collection_time(tmp_path):
    store = RawStore(tmp_path)
    stamp = datetime(2026, 6, 18, 8, tzinfo=timezone.utc)
    result = CollectionResult(source="max_exchange", status=CollectionStatus.SUCCESS, collected_at=stamp)

    original = store.save(result)
    legacy = original.with_name(f"{stamp:%Y%m%dT%H%M%S%fZ}.json")
    original.rename(legacy)
    assert store.latest_for_source(result.source) == legacy

    newest = store.save(result.model_copy(update={"collected_at": stamp + timedelta(seconds=1)}))
    store.save(result)
    assert store.latest_for_source(result.source) == newest
