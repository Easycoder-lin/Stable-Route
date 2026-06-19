import asyncio

import pytest

from stable_route.config import load_config
from stable_route.ingestion.base import BaseCollector
from stable_route.models.common import CollectionResult, CollectionStatus
from stable_route.pipeline import run_pipeline


def test_offline_pipeline_makes_no_network_and_succeeds(tmp_path, monkeypatch):
    async def fail_request(self, method, url, **kwargs):
        raise AssertionError("network request attempted")

    monkeypatch.setattr(BaseCollector, "request", fail_request)
    code, summary = asyncio.run(run_pipeline(offline=True, output_dir=tmp_path, config=load_config()))
    assert code == 0
    assert summary["minimum_viable_dataset_available"] is True
    assert summary["cached_collectors"] >= 4


def test_one_collector_failure_does_not_stop_pipeline(tmp_path, monkeypatch):
    from stable_route.ingestion.max_exchange import MaxExchangeCollector

    async def failed_collect(self):
        return CollectionResult(source="max_exchange", status=CollectionStatus.FAILED, error="boom")

    monkeypatch.setattr(MaxExchangeCollector, "collect", failed_collect)
    code, summary = asyncio.run(run_pipeline(offline=True, output_dir=tmp_path, config=load_config()))
    assert code == 0
    assert summary["failed_collectors"] == 1
    assert summary["minimum_viable_dataset_available"] is True


def test_pipeline_fails_without_minimum_dataset(tmp_path):
    code, summary = asyncio.run(
        run_pipeline(
            selected_sources=["etherscan", "base_rpc"],
            offline=True,
            output_dir=tmp_path,
            config=load_config(),
        )
    )
    assert code != 0
    assert summary["minimum_viable_dataset_available"] is False
