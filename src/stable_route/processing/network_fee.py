"""Network-fee normalization helpers."""

from __future__ import annotations

from decimal import Decimal


WEI_PER_ETH = Decimal("1000000000000000000")
GWEI_PER_ETH = Decimal("1000000000")


def wei_to_native(wei: Decimal) -> Decimal:
    """Convert wei to native ETH units."""
    return wei / WEI_PER_ETH


def gwei_to_native(gwei: Decimal) -> Decimal:
    """Convert gwei to native ETH units."""
    return gwei / GWEI_PER_ETH
