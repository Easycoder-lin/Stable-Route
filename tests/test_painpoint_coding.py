import pytest

from stable_route.demand.painpoint_coding import normalize_painpoints


def test_painpoint_duplicates_removed():
    rows, summary = normalize_painpoints(
        [
            {"record_id": "1", "platform": "forum", "painpoint_labels": "high_cost;payment_delay"},
            {"record_id": "1", "platform": "forum", "painpoint_labels": "high_cost"},
        ]
    )
    assert len(rows) == 1
    assert any(item.get("label") == "high_cost" for item in summary)


def test_unsupported_painpoint_label_rejected():
    with pytest.raises(ValueError):
        normalize_painpoints([{"record_id": "1", "platform": "forum", "painpoint_labels": "made_up"}])


def test_empty_painpoint_input_valid():
    rows, summary = normalize_painpoints([])
    assert rows == []
    assert summary == []
