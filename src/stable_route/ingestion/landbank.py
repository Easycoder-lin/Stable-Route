"""Land Bank of Taiwan public spot FX quote for the live dashboard."""

from __future__ import annotations

import csv
from datetime import datetime
from decimal import Decimal
from io import StringIO

import httpx

from stable_route.ingestion.base import USER_AGENT
from stable_route.models.common import utc_now
from stable_route.models.fx import FXQuote, build_fx_quote


LANDBANK_FX_URL = "https://rate.landbank.com.tw/zh-TW/Foreign/Export?type=csv"


def parse_landbank_fx(raw_csv: str, collected_at: datetime) -> FXQuote:
    """Read USD spot buy/sell from the published code, spot, cash layout."""
    for row in csv.reader(StringIO(raw_csv.lstrip("\ufeff"))):
        if len(row) == 5 and row[0].strip().upper() == "USD":
            return build_fx_quote(
                source="landbank",
                currency_pair="USD/TWD",
                buy_rate=Decimal(row[1]),
                sell_rate=Decimal(row[2]),
                quoted_at=None,
                collected_at=collected_at,
                source_url=LANDBANK_FX_URL,
            )
    raise ValueError("USD row not found in Land Bank FX export")


async def collect_landbank_fx() -> FXQuote:
    async with httpx.AsyncClient(timeout=5, headers={"User-Agent": USER_AGENT}) as client:
        response = await client.get(LANDBANK_FX_URL)
        response.raise_for_status()
        return parse_landbank_fx(response.text, utc_now())
