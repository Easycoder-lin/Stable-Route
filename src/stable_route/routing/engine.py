"""Route-cost engine orchestration."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from stable_route.config import PROJECT_ROOT, load_config
from stable_route.fees.loader import load_manual_fees
from stable_route.models.common import iso_z, utc_now
from stable_route.models.routes import RouteResult
from stable_route.reporting.csv_exporter import write_route_csv
from stable_route.reporting.json_exporter import write_route_json_outputs
from stable_route.routing.bank_wire import calculate_bank_wire_route
from stable_route.routing.comparison import build_rankings
from stable_route.routing.stablecoin import calculate_stablecoin_route


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_latest_inputs(input_dir: Path) -> dict[str, Any]:
    """Load latest normalized data snapshots."""
    required = {
        "fx_quotes": "fx_quotes.json",
        "orderbooks": "cex_orderbooks.json",
        "stablecoin_market": "stablecoin_market.json",
        "network_fees": "network_fees.json",
    }
    inputs: dict[str, Any] = {}
    missing: list[str] = []
    for key, filename in required.items():
        path = input_dir / filename
        if path.exists():
            inputs[key] = _load_json(path)
        else:
            inputs[key] = []
            missing.append(filename)
    inputs["missing_files"] = missing
    return inputs


def _exchange_key(source: str) -> str:
    return {"max_exchange": "max", "bitopro": "bitopro"}.get(source, source)


def _print_table(routes: list[RouteResult], amount: Decimal) -> None:
    print(f"\nAmount: USD {amount:,.0f}")
    print(f"{'Route':44} {'Base Cost':>12} {'Receiver':>16} {'Time':>10} {'Confidence':>11}")
    for route in [item for item in routes if item.payment_amount_usd == amount]:
        base_cost = "PARTIAL" if route.total_cost_usd.base is None else f"${route.total_cost_usd.base.quantize(Decimal('0.01'))}"
        if route.receiver_amount_usd.base is not None:
            receiver = f"${route.receiver_amount_usd.base.quantize(Decimal('0.01'))}"
        elif route.receiver_amount_usdc.base is not None:
            receiver = f"{route.receiver_amount_usdc.base.quantize(Decimal('0.000001'))} USDC"
        else:
            receiver = "-"
        time = "-" if route.settlement_time.base is None else f"{route.settlement_time.base.quantize(Decimal('0.01'))}d"
        print(f"{route.route_name[:44]:44} {base_cost:>12} {receiver:>16} {time:>10} {route.confidence_score:>11}")


def calculate_routes(
    *,
    amounts: list[Decimal] | None = None,
    exchange: str | None = None,
    network: str | None = None,
    receiver_scenario: str | None = None,
    quantity_mode: str = "nominal",
    input_dir: Path | str = "data/processed/latest",
    output_dir: Path | str = "data/processed",
    offline: bool = False,
) -> tuple[int, dict[str, Any]]:
    """Calculate route costs and export comparison outputs."""
    root = PROJECT_ROOT
    config = load_config(root)
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    if not input_path.is_absolute():
        input_path = root / input_path
    if not output_path.is_absolute():
        output_path = root / output_path

    started = utc_now()
    manual_fees = load_manual_fees(root / "config" / "manual_fees.yaml")
    inputs = load_latest_inputs(input_path)
    payment_amounts = amounts or [Decimal(str(value)) for value in config.scenarios.payment_amounts_usd]
    fx_quote = inputs["fx_quotes"][0] if inputs["fx_quotes"] else None
    usdc_market = inputs["stablecoin_market"][0] if inputs["stablecoin_market"] else None
    orderbooks = {_exchange_key(item["source"]): item for item in inputs["orderbooks"]}

    routes: list[RouteResult] = []
    skipped: list[dict[str, str]] = []
    failed: list[dict[str, str]] = []
    exchanges = [exchange] if exchange else ["max", "bitopro"]
    networks = [network] if network else ["ethereum", "base"]
    receiver_scenarios = [receiver_scenario] if receiver_scenario else ["supplier_accepts_usdc", "supplier_requires_usd"]

    for amount in payment_amounts:
        routes.append(calculate_bank_wire_route(amount, fx_quote, manual_fees, started))
        for ex in exchanges:
            ex_cfg = manual_fees["exchange_fees"].get(ex)
            if not ex_cfg:
                skipped.append({"exchange": ex, "reason": "exchange not configured"})
                continue
            if ex not in orderbooks:
                skipped.append({"exchange": ex, "reason": "order book missing"})
                continue
            for net in networks:
                if not ex_cfg["supported_networks"].get(net, False):
                    skipped.append({"exchange": ex, "network": net, "reason": "network not configured as supported"})
                    continue
                for scenario in receiver_scenarios:
                    try:
                        routes.append(
                            calculate_stablecoin_route(
                                payment_amount_usd=amount,
                                exchange_key=ex,
                                orderbook=orderbooks[ex],
                                network=net,
                                receiver_scenario=scenario,
                                quantity_mode=quantity_mode,
                                fx_quote=fx_quote,
                                usdc_market=usdc_market,
                                manual_fees=manual_fees,
                                calculated_at=started,
                            )
                        )
                    except Exception as exc:
                        failed.append({"exchange": ex, "network": net, "receiver_scenario": scenario, "reason": str(exc)})

    if not fx_quote or not inputs["orderbooks"] or not usdc_market:
        missing = []
        if not fx_quote:
            missing.append("fx_quotes")
        if not inputs["orderbooks"]:
            missing.append("cex_orderbooks")
        if not usdc_market:
            missing.append("stablecoin_market")
        summary = {"missing_critical_inputs": missing, "routes_completed": 0, "routes_failed": len(failed)}
        return 2, summary

    rankings = build_rankings(routes)
    completed = [route for route in routes if route.data_status == "complete"]
    partial = [route for route in routes if route.data_status == "partial"]
    completed_at = utc_now()
    summary: dict[str, Any] = {
        "calculation_started_at": iso_z(started),
        "calculation_completed_at": iso_z(completed_at),
        "input_snapshot_times": {
            "fx_quote": fx_quote.get("collected_at") if fx_quote else None,
            "stablecoin_market": usdc_market.get("collected_at") if usdc_market else None,
            "orderbooks": {key: value.get("collected_at") for key, value in orderbooks.items()},
        },
        "payment_amounts": [str(amount) for amount in payment_amounts],
        "routes_attempted": len(routes) + len(skipped) + len(failed),
        "routes_completed": len(completed),
        "routes_partial": len(partial),
        "routes_skipped": len(skipped),
        "routes_failed": len(failed),
        "rankable_routes": sum(1 for route in routes if route.is_rankable),
        "non_rankable_routes": sum(1 for route in routes if not route.is_rankable),
        "missing_critical_inputs": inputs["missing_files"],
        "stale_inputs": [],
        "skipped_routes": skipped,
        "failed_routes": failed,
        "counts": {
            "traditional": sum(1 for route in routes if route.route_type == "traditional"),
            "stablecoin": sum(1 for route in routes if route.route_type == "stablecoin"),
            "exchange": {ex: sum(1 for route in routes if route.exchange == ex) for ex in ["max", "bitopro"]},
            "network": {net: sum(1 for route in routes if route.network == net) for net in ["ethereum", "base"]},
            "receiver_scenario": {scenario: sum(1 for route in routes if route.receiver_scenario == scenario) for scenario in receiver_scenarios},
        },
        "offline": offline,
        "output_files": {},
        "rounding_policy": "Internal Decimal precision retained; USD display 2 decimals, TWD display 2 decimals or nearest integer, bps 2 decimals, USDC at least 6 decimals.",
    }
    csv_location = write_route_csv(output_path, routes)
    json_locations = write_route_json_outputs(
        output_path,
        {
            "route_cost_comparison.json": routes,
            "route_rankings.json": rankings,
            "route_calculation_summary.json": summary,
        },
    )
    summary["output_files"] = {"route_cost_comparison.csv": csv_location, **json_locations}
    write_route_json_outputs(output_path, {"route_calculation_summary.json": summary})
    for amount in payment_amounts:
        _print_table(routes, amount)
    print("\nRoute calculation completed:")
    print(f"- Complete: {len(completed)}")
    print(f"- Partial: {len(partial)}")
    print(f"- Skipped: {len(skipped)}")
    print(f"- Rankable: {summary['rankable_routes']}")
    return (0 if routes and not failed else 2), summary
