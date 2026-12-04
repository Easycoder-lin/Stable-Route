"""Read public market data for the dashboard without publishing a route run."""

from __future__ import annotations

import asyncio
from decimal import InvalidOperation

import httpx
import streamlit as st

from stable_route.config import load_config
from stable_route.ingestion.landbank import collect_landbank_fx
from stable_route.models.common import CollectionStatus, StableRouteModel
from stable_route.pipeline import COLLECTORS, CollectorSpec


REFRESH_SECONDS = 30
MARKET_OUTPUTS = {
    "bank_of_taiwan": "fx_quotes",
    "max_exchange": "orderbooks",
    "bitopro": "orderbooks",
    "coingecko": "stablecoin_market",
}


async def collect_live_market() -> tuple[dict[str, list[dict]], list[str]]:
    """Collect independent market sources concurrently with short deadlines."""
    config = load_config()
    specs = [spec for spec in COLLECTORS if spec.source in MARKET_OUTPUTS]

    async def collect(spec: CollectorSpec) -> dict | None:
        source = config.sources.sources[spec.source]
        if not source.enabled:
            return None
        source = source.model_copy(update={"max_retries": 0, "timeout_seconds": min(source.timeout_seconds, 5)})
        collector = spec.collector_cls(source, config.root)
        result = await asyncio.wait_for(collector.collect(), timeout=6)
        if result.status != CollectionStatus.SUCCESS:
            return None
        snapshot = spec.normalizer(result, source)
        return snapshot.model_dump(mode="json") if isinstance(snapshot, StableRouteModel) else None

    market: dict[str, list[dict]] = {key: [] for key in MARKET_OUTPUTS.values()}
    unavailable = []
    results = await asyncio.gather(*(collect(spec) for spec in specs), return_exceptions=True)
    for spec, result in zip(specs, results):
        if isinstance(result, dict):
            market[MARKET_OUTPUTS[spec.source]].append(result)
        else:
            unavailable.append(spec.collector_cls.display_name)
    if not market["fx_quotes"]:
        try:
            backup = await asyncio.wait_for(collect_landbank_fx(), timeout=6)
            market["fx_quotes"].append(backup.model_dump(mode="json"))
        except (httpx.HTTPError, TimeoutError, ValueError, InvalidOperation):
            unavailable.append("Land Bank FX")
    return market, unavailable


@st.cache_data(ttl=REFRESH_SECONDS - 5)
def live_market() -> tuple[dict[str, list[dict]], list[str]]:
    """Share one short-lived public snapshot across dashboard sessions."""
    return asyncio.run(collect_live_market())
