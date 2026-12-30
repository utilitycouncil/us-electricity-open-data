# What changed the residential electric bill?

An electricity price can fall while the average bill rises. In October 2026 this happened in California, where the residential price fell 2.5% year over year but use per account rose 25.7%. Across the 50 states and D.C., price and bill moved in opposite directions in 12 places that month.

This Utility Council dataset separates the dollar change in the average residential bill into a price component and a usage component. It includes **3,640 comparisons** from January 2021 through October 2026. Every month is compared with the same month a year earlier.

## October 2026 compared with October 2025

| Location | Bill change | Price component | Usage component |
|---|---:|---:|---:|
| United States | +$9.63 | +$5.18 | +$4.45 |
| California | +$34.02 | −$4.24 | +$38.26 |
| Nevada | +$10.47 | −$0.09 | +$10.57 |
| New Jersey | −$4.71 | +$4.04 | −$8.75 |

The components add up before rounding. In New Jersey, for example, lower use per account more than offset the higher price. The decomposition describes an accounting relationship. Weather, household mix and changes in service are outside its scope.

## Files

- [bill-changes.csv](bill-changes.csv) has one comparison per location and month. Use this file for analysis.
- [monthly-input.csv](monthly-input.csv) holds the 4,264 underlying observations from January 2020 through October 2026. The national row is an independent series. Exclude `US` when counting states.
- [build.py](build.py) reproduces the output offline with Python 3.10 or newer, using only the standard library. Run `python build.py` from the downloaded folder.

## Example query

To find places where prices fell but bills rose, load the CSV in DuckDB and run the following query.

```sql
SELECT state, rate_yoy_pct, bill_yoy_pct, price_component_usd, use_component_usd
FROM read_csv_auto('bill-changes.csv')
WHERE month = '2026-10' AND state <> 'US'
  AND rate_yoy_pct < 0 AND bill_yoy_pct > 0
ORDER BY bill_yoy_pct DESC;
```

## Method

Each row compares period 1 with period 0 one year earlier. Divide monthly revenue by the number of residential accounts for a bill. Divide electricity sales by accounts for usage `q` in kWh. The effective price `p` in dollars per kWh is revenue divided by sales after unit conversion.

- Price component = `(p1 − p0) × (q1 + q0) / 2`.
- Usage component = `(q1 − q0) × (p1 + p0) / 2`.
- The two components sum to `p1 × q1 − p0 × q0`. This splits the interaction term equally and avoids choosing an order for the two effects.

The script verifies the identity before rounding each output value to four decimal places. All dollar values are nominal.

## Column guide

| Fields | Meaning |
|---|---|
| `state`, `month`, `base_month` | Two-letter location code and observation months in YYYY-MM format. DC means the District of Columbia. |
| `rate_cents_kwh`, `base_rate_cents_kwh` | Residential prices reported by EIA in cents per kWh. These are rounded separately from the effective price used for the dollar decomposition. |
| `bill_usd`, `base_bill_usd` | Average monthly dollars per residential account. |
| `use_kwh`, `base_use_kwh` | Monthly kWh per account. |
| `rate_yoy_pct`, `bill_yoy_pct`, `use_yoy_pct` | Percent change from the base month. A value of 3.5 means a 3.5% increase. |
| `bill_delta_usd`, `price_component_usd`, `use_component_usd` | Total dollar change and its two components. Negative values reduce the bill. |
| `opposite_directions` | 1 when the reported price and average bill moved in opposite directions. |
| `prior_vintage_sales` | 1 when a sales observation comes from an earlier EIA release. This affects May 2026 in Colorado and March through June 2026 in New Mexico. |

## Sources and updates

Primary data come from the [U.S. Energy Information Administration retail sales series](https://www.eia.gov/opendata/browser/electricity/retail-sales) and [Form EIA-861M](https://www.eia.gov/electricity/data/eia861m/). This snapshot uses the December 22, 2026 release. Later EIA revisions may differ.

For an interactive cross-check, [compare price, usage and bill changes at Utility Council](https://utilitycouncil.org/data/electricity-rates#bill-changes). The [California monthly series](https://utilitycouncil.org/states/california#annual-bill) shows why a year-over-year comparison and a twelve-month average answer different questions.

Suggested citation

Utility Council (2026), *U.S. residential electric bill changes and price–usage decomposition*, October 2026 edition. Calculations based on U.S. EIA residential retail sales.
