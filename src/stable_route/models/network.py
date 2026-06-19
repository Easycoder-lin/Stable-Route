"""Network fee models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from stable_route.models.common import StableRouteModel


class NetworkFeeSnapshot(StableRouteModel):
    """Normalized network-fee snapshot."""

    source: str
    network: str
    chain_id: int
    native_asset: str
    gas_price: Decimal | None = None
    base_fee: Decimal | None = None
    priority_fee: Decimal | None = None
    estimated_gas_units: int | None = None
    native_asset_price_usd: Decimal | None = None
    estimated_transfer_fee_native: Decimal | None = None
    estimated_transfer_fee_usd: Decimal | None = None
    quoted_at: datetime | None = None
    collected_at: datetime
    estimation_method: str
