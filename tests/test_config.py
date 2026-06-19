from stable_route.config import load_config
from stable_route.ingestion.etherscan import EtherscanCollector
from stable_route.models.common import CollectionStatus


def test_config_loads():
    config = load_config()
    assert "bank_of_taiwan" in config.sources.sources
    assert config.scenarios.payment_amounts_usd == [1000, 5000, 10000, 50000]
    assert config.manual_fees["metadata"]["schema_version"] == "1.0"


def test_missing_etherscan_key_skips(monkeypatch):
    monkeypatch.delenv("ETHERSCAN_API_KEY", raising=False)
    config = load_config()
    collector = EtherscanCollector(config.sources.sources["etherscan"], config.root)
    import asyncio

    result = asyncio.run(collector.collect())
    assert result.status == CollectionStatus.SKIPPED
    assert "missing ETHERSCAN_API_KEY" in result.error
