from datetime import datetime, timezone
from decimal import Decimal

import pytest

from stable_route.ingestion.bank_of_taiwan import parse_bank_of_taiwan_fx
from stable_route.models.fx import build_fx_quote


def test_fx_midpoint_and_spread():
    quote = build_fx_quote(
        source="test",
        currency_pair="USD/TWD",
        buy_rate=Decimal("30"),
        sell_rate=Decimal("31"),
        quoted_at=None,
        collected_at=datetime.now(timezone.utc),
        source_url=None,
    )
    assert quote.mid_rate == Decimal("30.5")
    assert quote.spread == Decimal("1")
    assert quote.spread_bps == Decimal("1") / Decimal("30.5") * Decimal("10000")


def test_invalid_or_inverted_fx_rejected():
    with pytest.raises(ValueError):
        build_fx_quote(
            source="test",
            currency_pair="USD/TWD",
            buy_rate=Decimal("31"),
            sell_rate=Decimal("30"),
            quoted_at=None,
            collected_at=datetime.now(timezone.utc),
            source_url=None,
        )


def test_bank_of_taiwan_fixture_parses():
    raw = "USD,美金,30.880,31.230,31.250,2026/06/18 08:00\n"
    quote = parse_bank_of_taiwan_fx(raw, datetime.now(timezone.utc), "https://rate.bot.com.tw/xrt/flcsv/0/day")
    assert quote.currency_pair == "USD/TWD"
    assert quote.buy_rate == Decimal("31.230")
    assert quote.sell_rate == Decimal("31.250")
