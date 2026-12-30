-- Run from the bill-changes directory with DuckDB.
-- For each month, count jurisdictions where prices and bills moved apart.
-- The national series is a separate benchmark, not a 52nd jurisdiction.
SELECT month,
       count(*) AS jurisdictions,
       count(*) FILTER (WHERE rate_yoy_pct < 0 AND bill_yoy_pct > 0) AS lower_price_higher_bill,
       count(*) FILTER (WHERE rate_yoy_pct > 0 AND bill_yoy_pct < 0) AS higher_price_lower_bill,
       sum(opposite_directions) AS opposite_directions_total
FROM read_csv_auto('bill-changes.csv')
WHERE state <> 'US'
GROUP BY month
ORDER BY month DESC;
