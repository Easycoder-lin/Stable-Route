from decimal import Decimal

import pytest

from dashboard.components.market_data import slippage_rows
from dashboard.services import live_market as market_service
from dashboard.services.live_market import collect_live_market
from stable_route.ingestion.bank_of_taiwan import BankOfTaiwanCollector
from stable_route.ingestion.bitopro import BitoProCollector
from stable_route.ingestion.coingecko import CoinGeckoCollector
from stable_route.ingestion.landbank import parse_landbank_fx
from stable_route.ingestion.max_exchange import MaxExchangeCollector
from stable_route.models.common import CollectionResult, CollectionStatus, utc_now


@pytest.mark.asyncio
async def test_live_market_keeps_quotes_when_another_source_fails(monkeypatch):
    async def collect(collector):
        if collector.source_name == "bank_of_taiwan":
            return CollectionResult(source=collector.source_name, status=CollectionStatus.SUCCESS, raw_payload="<html>Unavailable</html>")
        payload = {"bids": [["30", "5"]], "asks": [["31", "5"]]}
        if collector.source_name == "coingecko":
            payload = [{"current_price": "0.9995"}]
        return CollectionResult(source=collector.source_name, status=CollectionStatus.SUCCESS, raw_payload=payload)

    for collector in (BankOfTaiwanCollector, BitoProCollector, CoinGeckoCollector, MaxExchangeCollector):
        monkeypatch.setattr(collector, "collect", collect)

    async def collect_backup():
        return parse_landbank_fx("\ufeffUSD,32.926,33.076,32.588,33.298\n", utc_now())

    monkeypatch.setattr(market_service, "collect_landbank_fx", collect_backup)
    data, unavailable = await collect_live_market()

    assert data["fx_quotes"][0]["source"] == "landbank"
    assert data["fx_quotes"][0]["buy_rate"] == "32.926"
    assert data["fx_quotes"][0]["sell_rate"] == "33.076"
    assert data["stablecoin_market"][0]["price_usd"] == "0.9995"
    assert [book["source"] for book in data["orderbooks"]] == ["max_exchange", "bitopro"]
    assert unavailable == ["Bank of Taiwan FX"]


def test_slippage_uses_only_consumed_asks_and_discloses_partial_fills():
    book = {
        "source": "max_exchange",
        "asks": [{"price": "33", "quantity": "6"}, {"price": "30", "quantity": "4"}],
    }
    first_level = slippage_rows([book], Decimal("3"))[0]
    assert first_level["Price range used (TWD/USDC)"] == "30 – 30"
    assert first_level["Last level slippage"] == "0.00 bps"

    partial = slippage_rows([book], Decimal("15"))[0]
    assert partial["Price range used (TWD/USDC)"] == "30 – 33"
    assert partial["Average price (TWD/USDC)"] == "31.800000"
    assert partial["Average slippage"] == "600.00 bps"
    assert partial["Last level slippage"] == "1,000.00 bps"
    assert partial["Unfilled (USDC)"] == "5.000000"
    assert partial["Coverage"] == "Insufficient visible depth"
