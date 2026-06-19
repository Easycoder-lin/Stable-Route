# Route Cost Methodology

StableRoute is informational. It does not execute payments, custody funds, validate willingness to pay, or make legal-compliance conclusions.

## Principal Versus Cost

The invoice principal is the target amount the sender wants the supplier to receive. It is not counted as route cost.

Route cost is the economic difference between the route and a reference midpoint benchmark, plus explicit fees:

```text
total_route_cost = sender_required_value + explicit_route_fees - reference_principal_value
```

## FX Markup

For bank wires, the sender buys USD with TWD. When an observed Bank of Taiwan quote is available:

```text
mid_rate = (buy_rate + sell_rate) / 2
twd_at_mid = payment_amount_usd * mid_rate
twd_at_bank_sell = payment_amount_usd * sell_rate
fx_markup_twd = twd_at_bank_sell - twd_at_mid
fx_markup_usd = fx_markup_twd / mid_rate
```

If no observed quote exists, the engine uses configured low/base/high basis-point assumptions:

```text
fx_markup_usd = payment_amount_usd * fx_markup_bps / 10000
```

The two methods are not applied at the same time.

## Order-Book Spread And Slippage

Stablecoin routes use executable ask levels, not latest trade price. The engine consumes asks from lowest to highest until the target USDC amount is filled.

```text
vwap = total_twd_paid / filled_usdc
reference_twd = payment_amount_usd * usd_twd_mid_rate
cex_spread_and_slippage_usd = (orderbook_twd_cost - reference_twd) / usd_twd_mid_rate
```

If liquidity is insufficient, the route is incomplete and not rankable.

## Trading Fees

Trading fees are applied only when configured. The engine supports:

```text
fee_on_quote: trading_fee_twd = orderbook_twd_cost * fee_rate
fee_on_base: trading_fee_usdc = target_usdc * fee_rate
```

If the trading fee is missing, the route remains partial. Missing fees are never replaced with zero.

## Withdrawal And Network Fees

For the MVP centralized-exchange withdrawal route:

```text
sender pays exchange withdrawal fee
no extra wallet-originated network transfer is added
```

This avoids double-counting the exchange withdrawal fee and blockchain network fee. Additional wallet transfers can be modeled later as explicit route steps.

## Off-Ramp Costs

For `supplier_accepts_usdc`, off-ramp cost is `not_applicable`.

For `supplier_requires_usd`, configured low/base/high off-ramp assumptions are subtracted from the receiver market-value estimate:

```text
receiver_amount_usd = receiver_usdc * usdc_price_usd - off_ramp_fee_usd
```

This is not guaranteed USD received. Eligibility, account availability, bank fees, and legal treatment may vary.

## Missing Data

Missing data remains `null` with status `missing`. This prevents the system from silently making unavailable fees look free.

Routes with critical missing components, such as exchange trading fee or withdrawal fee, are partial and non-rankable.

## Scenario Bounds

Low/base/high scenarios are public-data assumption bounds. They are not statistical confidence intervals and do not imply probability.

Observed public market values remain the same across low/base/high unless a configured assumption explicitly varies.

## Rounding Policy

Internal calculations use `Decimal` and retain precision. Display conventions are:

- USD: 2 decimal places
- TWD: nearest integer or 2 decimal places where useful
- Basis points: 2 decimal places
- USDC: at least 6 decimal places

## Worked Example

Sample values below are illustrative fixture-style values, not live quotes.

For a USD 10,000 Taiwan to United States payment:

```text
Bank buy rate: 30.00
Bank sell rate: 31.00
Mid rate: 30.50
Correspondent/beneficiary base fee: USD 20
```

Bank FX markup:

```text
twd_at_mid = 10,000 * 30.50 = 305,000
twd_at_bank_sell = 10,000 * 31.00 = 310,000
fx_markup_twd = 5,000
fx_markup_usd = 5,000 / 30.50 = 163.93
total_base_cost_usd = 163.93 + 20 = 183.93
receiver_amount_usd = 10,000 - 20 = 9,980
```

For a stablecoin route with:

```text
Target USDC: 10,000
Order-book VWAP: 31.00 TWD/USDC
Reference midpoint: 30.50 TWD/USD
Trading fee: missing
Withdrawal fee: missing
```

The observed order-book cost is calculated, but the final total route cost is partial because critical exchange fee components are missing. The route is not eligible for cheapest-route ranking.

## Public Data Limitations

Public posted prices may differ from actual enterprise quotes. Correspondent-bank fees, negotiated FX rates, off-ramp eligibility, exchange withdrawal support, and legal treatment may vary by customer and transaction.
