"""Pipeline orchestration."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from stable_route.config import AppConfig, SourceConfig, load_config
from stable_route.ingestion.bank_of_taiwan import BankOfTaiwanCollector, parse_bank_of_taiwan_fx
from stable_route.ingestion.base import BaseCollector
from stable_route.ingestion.base_rpc import BaseRpcCollector, parse_base_rpc
from stable_route.ingestion.bitopro import BitoProCollector, parse_bitopro_orderbook
from stable_route.ingestion.coingecko import CoinGeckoCollector, parse_coingecko_usdc
from stable_route.ingestion.etherscan import EtherscanCollector, parse_etherscan_gas
from stable_route.ingestion.max_exchange import MaxExchangeCollector, parse_max_orderbook
from stable_route.models.common import CollectionResult, CollectionStatus, iso_z, utc_now
from stable_route.models.fx import FXQuote
from stable_route.models.market import OrderBookSnapshot
from stable_route.models.network import NetworkFeeSnapshot
from stable_route.models.stablecoin import StablecoinMarketSnapshot
from stable_route.storage.processed_store import ProcessedStore
from stable_route.storage.raw_store import RawStore


Normalizer = Callable[[CollectionResult, SourceConfig], object | list[object] | None]


@dataclass(frozen=True)
class CollectorSpec:
    """Pipeline collector registration."""

    source: str
    collector_cls: type[BaseCollector]
    normalizer: Normalizer


def _normalize_bot(result: CollectionResult, config: SourceConfig) -> FXQuote | None:
    if result.status not in {CollectionStatus.SUCCESS, CollectionStatus.CACHED}:
        return None
    source_url = None
    if config.base_url and config.path:
        source_url = f"{config.base_url.rstrip('/')}{config.path}"
    return parse_bank_of_taiwan_fx(str(result.raw_payload), result.collected_at, source_url)


def _normalize_max(result: CollectionResult, config: SourceConfig) -> OrderBookSnapshot | None:
    if result.status not in {CollectionStatus.SUCCESS, CollectionStatus.CACHED}:
        return None
    return parse_max_orderbook(result.raw_payload, result.collected_at)


def _normalize_bitopro(result: CollectionResult, config: SourceConfig) -> OrderBookSnapshot | None:
    if result.status not in {CollectionStatus.SUCCESS, CollectionStatus.CACHED}:
        return None
    return parse_bitopro_orderbook(result.raw_payload, result.collected_at)


def _normalize_coingecko(result: CollectionResult, config: SourceConfig) -> StablecoinMarketSnapshot | None:
    if result.status not in {CollectionStatus.SUCCESS, CollectionStatus.CACHED}:
        return None
    return parse_coingecko_usdc(result.raw_payload, result.collected_at)


def _normalize_etherscan(result: CollectionResult, config: SourceConfig) -> list[NetworkFeeSnapshot]:
    if result.status not in {CollectionStatus.SUCCESS, CollectionStatus.CACHED}:
        return []
    return parse_etherscan_gas(result.raw_payload, result.collected_at, config.estimated_usdc_transfer_gas_units or 65000)


def _normalize_base_rpc(result: CollectionResult, config: SourceConfig) -> list[NetworkFeeSnapshot]:
    if result.status not in {CollectionStatus.SUCCESS, CollectionStatus.CACHED}:
        return []
    return parse_base_rpc(result.raw_payload, result.collected_at, config.estimated_usdc_transfer_gas_units or 65000)


COLLECTORS: list[CollectorSpec] = [
    CollectorSpec("bank_of_taiwan", BankOfTaiwanCollector, _normalize_bot),
    CollectorSpec("max_exchange", MaxExchangeCollector, _normalize_max),
    CollectorSpec("bitopro", BitoProCollector, _normalize_bitopro),
    CollectorSpec("coingecko", CoinGeckoCollector, _normalize_coingecko),
    CollectorSpec("etherscan", EtherscanCollector, _normalize_etherscan),
    CollectorSpec("base_rpc", BaseRpcCollector, _normalize_base_rpc),
]


async def run_pipeline(
    *,
    selected_sources: list[str] | None = None,
    offline: bool = False,
    output_dir: Path | str = "data",
    config: AppConfig | None = None,
) -> tuple[int, dict]:
    """Run collectors, save raw snapshots, normalize data, and export outputs."""
    config = config or load_config()
    output_root = Path(output_dir)
    if not output_root.is_absolute():
        output_root = config.root / output_root
    raw_store = RawStore(output_root / "raw")
    processed_store = ProcessedStore(output_root / "processed")
    selected = set(selected_sources or [spec.source for spec in COLLECTORS])
    start = utc_now()

    fx_quotes: list[FXQuote] = []
    orderbooks: list[OrderBookSnapshot] = []
    stablecoins: list[StablecoinMarketSnapshot] = []
    network_fees: list[NetworkFeeSnapshot] = []
    results: list[CollectionResult] = []
    raw_paths: dict[str, str] = {}
    normalized_errors: list[dict[str, str]] = []

    specs = [spec for spec in COLLECTORS if spec.source in selected]
    for index, spec in enumerate(specs, start=1):
        source_config = config.sources.sources[spec.source]
        if not source_config.enabled:
            result = CollectionResult(source=spec.source, status=CollectionStatus.SKIPPED, error="source disabled")
        else:
            collector = spec.collector_cls(source_config, config.root, offline=offline)
            result = await collector.collect()
        results.append(result)
        raw_paths[result.source] = str(raw_store.save(result))
        try:
            normalized = spec.normalizer(result, source_config)
            if isinstance(normalized, FXQuote):
                fx_quotes.append(normalized)
            elif isinstance(normalized, OrderBookSnapshot):
                orderbooks.append(normalized)
            elif isinstance(normalized, StablecoinMarketSnapshot):
                stablecoins.append(normalized)
            elif isinstance(normalized, list):
                network_fees.extend(item for item in normalized if isinstance(item, NetworkFeeSnapshot))
        except Exception as exc:
            normalized_errors.append({"source": spec.source, "error": str(exc)})
            result.status = CollectionStatus.FAILED
            result.error = f"normalization failed: {exc}"
        print(f"[{index}/{len(specs)}] {spec.collector_cls.display_name:<28} {result.status.upper()}{': ' + result.error if result.error else ''}")

    status_counts = {status.value: sum(1 for result in results if result.status == status) for status in CollectionStatus}
    end = utc_now()
    minimum_viable = bool(fx_quotes) and bool(orderbooks) and bool(stablecoins)
    outputs = {
        "fx_quotes.json": fx_quotes,
        "cex_orderbooks.json": orderbooks,
        "stablecoin_market.json": stablecoins,
        "network_fees.json": network_fees,
    }
    summary = {
        "pipeline_started_at": iso_z(start),
        "pipeline_finished_at": iso_z(end),
        "total_collectors": len(results),
        "successful_collectors": status_counts["success"],
        "cached_collectors": status_counts["cached"],
        "skipped_collectors": status_counts["skipped"],
        "failed_collectors": status_counts["failed"],
        "partial_collectors": status_counts["partial"],
        "minimum_viable_dataset_available": minimum_viable,
        "network_fee_data_available": bool(network_fees),
        "errors": [{"source": r.source, "error": r.error} for r in results if r.error] + normalized_errors,
        "raw_snapshot_locations": raw_paths,
        "output_file_locations": {},
    }
    outputs["collection_summary.json"] = summary
    locations = processed_store.save_all(outputs)
    summary["output_file_locations"] = locations
    processed_store.save_all({"collection_summary.json": summary})

    print("\nPipeline completed:")
    print(f"- Success: {status_counts['success']}")
    print(f"- Cached: {status_counts['cached']}")
    print(f"- Skipped: {status_counts['skipped']}")
    print(f"- Failed: {status_counts['failed']}")
    return (0 if minimum_viable else 2), summary


def run_pipeline_sync(**kwargs) -> tuple[int, dict]:
    """Synchronous wrapper for CLI use."""
    return asyncio.run(run_pipeline(**kwargs))
