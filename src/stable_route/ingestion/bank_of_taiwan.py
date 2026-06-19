"""Bank of Taiwan FX collection and parsing."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from io import StringIO

from stable_route.ingestion.base import BaseCollector
from stable_route.models.common import CollectionResult, CollectionStatus, utc_now
from stable_route.models.fx import FXQuote, build_fx_quote


class BankOfTaiwanCollector(BaseCollector):
    """Collect Bank of Taiwan USD/TWD spot rates."""

    source_name = "bank_of_taiwan"
    display_name = "Bank of Taiwan FX"
    fixture = "bank_of_taiwan_fx.csv"

    async def collect(self) -> CollectionResult:
        """Collect raw CSV data."""
        if self.offline:
            return self.fixture_result(self.fixture)
        url = self.build_url()
        try:
            response = await self.request("GET", url)
            return CollectionResult(
                source=self.source_name,
                status=CollectionStatus.SUCCESS,
                collected_at=utc_now(),
                request_metadata={"url": url, "method": "GET", "parameters": {}},
                raw_payload=response.text,
                data_freshness="live",
            )
        except Exception as exc:
            return CollectionResult(source=self.source_name, status=CollectionStatus.FAILED, error=str(exc))


def parse_bank_of_taiwan_fx(raw_csv: str, collected_at: datetime, source_url: str | None = None) -> FXQuote:
    """Parse Bank of Taiwan CSV and return the USD/TWD quote."""
    reader = csv.reader(StringIO(raw_csv))
    for row in reader:
        if not row:
            continue
        code = row[0].strip().upper()
        if code != "USD":
            continue
        try:
            buy_rate = Decimal(row[3].strip())
            sell_rate = Decimal(row[4].strip())
        except (IndexError, InvalidOperation) as exc:
            raise ValueError("unable to parse Bank of Taiwan USD spot rates") from exc
        quoted_at = None
        if len(row) > 5 and row[-1].strip():
            for fmt in ("%Y/%m/%d %H:%M", "%Y-%m-%d %H:%M:%S"):
                try:
                    quoted_at = datetime.strptime(row[-1].strip(), fmt).replace(tzinfo=timezone.utc)
                    break
                except ValueError:
                    continue
        return build_fx_quote(
            source="bank_of_taiwan",
            currency_pair="USD/TWD",
            buy_rate=buy_rate,
            sell_rate=sell_rate,
            quoted_at=quoted_at,
            collected_at=collected_at,
            source_url=source_url,
        )
    raise ValueError("USD row not found in Bank of Taiwan data")
