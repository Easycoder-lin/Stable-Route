"""Base JSON-RPC gas collection."""

from __future__ import annotations

import os
from decimal import Decimal
from typing import Any

from stable_route.ingestion.base import BaseCollector
from stable_route.models.common import CollectionResult, CollectionStatus, utc_now
from stable_route.models.network import NetworkFeeSnapshot
from stable_route.processing.network_fee import wei_to_native


class BaseRpcCollector(BaseCollector):
    """Collect Base network gas data from a configured JSON-RPC endpoint."""

    source_name = "base_rpc"
    display_name = "Base RPC"

    async def collect(self) -> CollectionResult:
        """Collect Base gasPrice and feeHistory, or skip when no RPC URL is configured."""
        rpc_env = self.config.rpc_url_env or "BASE_RPC_URL"
        rpc_url = os.environ.get(rpc_env)
        if not rpc_url:
            return CollectionResult(
                source=self.source_name,
                status=CollectionStatus.SKIPPED,
                error=f"missing {rpc_env}",
                request_metadata={"env": rpc_env},
                data_freshness="missing",
            )
        if self.offline:
            return self.fixture_result("base_rpc.json")
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "eth_gasPrice", "params": []},
            {"jsonrpc": "2.0", "id": 2, "method": "eth_feeHistory", "params": ["0x5", "latest", [25, 50, 75]]},
        ]
        try:
            response = await self.request("POST", rpc_url, json=requests)
            return CollectionResult(
                source=self.source_name,
                status=CollectionStatus.SUCCESS,
                request_metadata={"url": "[BASE_RPC_URL]", "method": "POST", "parameters": {"methods": ["eth_gasPrice", "eth_feeHistory"]}},
                raw_payload=response.json(),
                data_freshness="live",
            )
        except Exception as exc:
            return CollectionResult(source=self.source_name, status=CollectionStatus.FAILED, error=str(exc))


def parse_base_rpc(payload: list[dict[str, Any]], collected_at, estimated_gas_units: int) -> list[NetworkFeeSnapshot]:
    """Parse Base JSON-RPC gas data into a configured-assumption fee snapshot."""
    gas_price_wei = None
    for item in payload:
        if item.get("id") == 1 and item.get("result"):
            gas_price_wei = Decimal(int(item["result"], 16))
    gas_price_native = wei_to_native(gas_price_wei) if gas_price_wei is not None else None
    estimated_fee = gas_price_native * Decimal(estimated_gas_units) if gas_price_native is not None else None
    return [
        NetworkFeeSnapshot(
            source="base_rpc",
            network="Base",
            chain_id=8453,
            native_asset="ETH",
            gas_price=gas_price_wei,
            estimated_gas_units=estimated_gas_units,
            estimated_transfer_fee_native=estimated_fee,
            quoted_at=collected_at,
            collected_at=collected_at,
            estimation_method="configured_assumption",
        )
    ]
