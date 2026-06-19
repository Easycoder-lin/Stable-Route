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
    result2 = result1.model_copy(update={"collected_at": utc_now()})
    path1 = store.save(result1)
    path2 = store.save(result2)
    assert path1 != path2
    text = path1.read_text(encoding="utf-8")
    assert "sha256:" in text
    assert "secret" not in text
    assert "[REDACTED]" in text
