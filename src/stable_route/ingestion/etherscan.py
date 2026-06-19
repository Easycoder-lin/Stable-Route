"""Etherscan gas collection."""

from __future__ import annotations

import os
from decimal import Decimal
from typing import Any

from stable_route.ingestion.base import BaseCollector
from stable_route.models.common import CollectionResult, CollectionStatus, utc_now
from stable_route.models.network import NetworkFeeSnapshot


class EtherscanCollector(BaseCollector):
    """Collect Etherscan gas oracle data for Ethereum and Base when available."""

    source_name = "etherscan"
    display_name = "Ethereum/Base gas"

    async def collect(self) -> CollectionResult:
        """Collect raw Etherscan gas oracle data, or skip when no key is configured."""
        api_key = os.environ.get("ETHERSCAN_API_KEY")
        if not api_key:
            return CollectionResult(
                source=self.source_name,
                status=CollectionStatus.SKIPPED,
                error="missing ETHERSCAN_API_KEY",
                request_metadata={"env": "ETHERSCAN_API_KEY"},
                data_freshness="missing",
            )
        if self.offline:
            return self.fixture_result("etherscan_gas.json")
        url = self.build_url()
        chain_ids = [self.config.ethereum_chain_id, self.config.base_chain_id]
        payload: dict[str, Any] = {}
        try:
            for chain_id in chain_ids:
                params = {"chainid": chain_id, "module": "gastracker", "action": "gasoracle", "apikey": api_key}
                response = await self.request("GET", url, params=params)
                payload[str(chain_id)] = response.json()
            return CollectionResult(
                source=self.source_name,
                status=CollectionStatus.SUCCESS,
                request_metadata={"url": url, "method": "GET", "parameters": {"chainid": chain_ids}},
                raw_payload=payload,
                data_freshness="live",
            )
        except Exception as exc:
            return CollectionResult(source=self.source_name, status=CollectionStatus.FAILED, error=str(exc))


def parse_etherscan_gas(payload: dict[str, Any], collected_at, estimated_gas_units: int) -> list[NetworkFeeSnapshot]:
    """Parse Etherscan gas oracle data into assumption-labelled network fee snapshots."""
    outputs: list[NetworkFeeSnapshot] = []
    for chain_id, body in payload.items():
        result = body.get("result", {}) if isinstance(body, dict) else {}
        gas_gwei = result.get("ProposeGasPrice") or result.get("SafeGasPrice")
        network = "Ethereum" if str(chain_id) == "1" else "Base"
        outputs.append(
            NetworkFeeSnapshot(
                source="etherscan",
                network=network,
                chain_id=int(chain_id),
                native_asset="ETH",
                gas_price=Decimal(str(gas_gwei)) if gas_gwei is not None else None,
                estimated_gas_units=estimated_gas_units,
                quoted_at=collected_at,
                collected_at=collected_at,
                estimation_method="gas_oracle_plus_configured_assumption",
            )
        )
    return outputs
