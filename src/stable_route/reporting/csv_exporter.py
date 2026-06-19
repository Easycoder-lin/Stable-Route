"""CSV exporter for route comparisons."""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path
from typing import Any

from stable_route.models.common import json_ready, utc_now
from stable_route.models.routes import RouteResult


CSV_COLUMNS = [
    "route_id",
    "route_name",
    "route_type",
    "exchange",
    "network",
    "receiver_scenario",
    "quantity_mode",
    "payment_amount_usd",
    "sender_required_twd_low",
    "sender_required_twd_base",
    "sender_required_twd_high",
    "total_cost_usd_low",
    "total_cost_usd_base",
    "total_cost_usd_high",
    "effective_cost_rate_low",
    "effective_cost_rate_base",
    "effective_cost_rate_high",
    "receiver_amount_usd_low",
    "receiver_amount_usd_base",
    "receiver_amount_usd_high",
    "receiver_amount_usdc_low",
    "receiver_amount_usdc_base",
    "receiver_amount_usdc_high",
    "settlement_time_low",
    "settlement_time_base",
    "settlement_time_high",
    "confidence_score",
    "confidence_level",
    "data_status",
    "is_rankable",
    "warnings",
    "calculated_at",
]


def write_route_csv(output_dir: Path, routes: list[RouteResult]) -> str:
    """Write route comparison CSV to latest and history directories."""
    latest = output_dir / "latest"
    stamp_time = utc_now()
    history = output_dir / "history" / stamp_time.date().isoformat() / stamp_time.strftime("%Y%m%dT%H%M%S%fZ")
    latest.mkdir(parents=True, exist_ok=True)
    history.mkdir(parents=True, exist_ok=True)
    latest_path = latest / "route_cost_comparison.csv"
    history_path = history / "route_cost_comparison.csv"
    with latest_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for route in routes:
            row = json_ready(route.csv_row())
            row["warnings"] = json.dumps(row["warnings"], ensure_ascii=False)
            writer.writerow({column: row.get(column) for column in CSV_COLUMNS})
    shutil.copy2(latest_path, history_path)
    return str(latest_path)
