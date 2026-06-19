from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal

from stable_route.fees.loader import load_manual_fees


def sample_fx_quote() -> dict:
    return {
        "source": "bank_of_taiwan",
        "currency_pair": "USD/TWD",
        "buy_rate": "30",
        "sell_rate": "31",
        "mid_rate": "30.5",
        "collected_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_url": "https://example.test/fx",
    }


def sample_orderbook(quantity: str = "20000") -> dict:
    return {
        "source": "max_exchange",
        "market": "USDC/TWD",
        "bids": [{"price": "30.90", "quantity": quantity}],
        "asks": [{"price": "31.00", "quantity": quantity}],
        "collected_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def sample_usdc_market() -> dict:
    return {
        "source": "coingecko",
        "asset": "USDC",
        "price_usd": "0.9995",
        "collected_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def manual_fees_with_exchange_values() -> dict:
    manual = deepcopy(load_manual_fees())
    fee = manual["exchange_fees"]["max"]["trading_fee_rate"]
    fee["value"] = Decimal("0.001")
    fee["status"] = "estimated"
    fee["source_type"] = "configured_assumption"
    withdrawal = manual["exchange_fees"]["max"]["withdrawal_fees"]["ethereum"]
    withdrawal["value_usdc"] = Decimal("1")
    withdrawal["status"] = "estimated"
    withdrawal["source_type"] = "configured_assumption"
    return manual
