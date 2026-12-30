"""Build state electricity bill comparisons with Python 3.10+. No network or dependencies."""
import csv
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parent
fields = ('state', 'month', 'base_month', 'rate_cents_kwh', 'base_rate_cents_kwh',
          'bill_usd', 'base_bill_usd', 'use_kwh', 'base_use_kwh', 'rate_yoy_pct',
          'bill_yoy_pct', 'use_yoy_pct', 'bill_delta_usd', 'price_component_usd',
          'use_component_usd', 'opposite_directions', 'prior_vintage_sales')


def measures(row):
    sales, revenue, customers = (D(row[k]) for k in ('salesMWh', 'revenueThousand', 'customers'))
    assert min(sales, revenue, customers) > 0
    return (D(row['rateCentsPerKwh']), revenue * 1000 / customers,
            sales * 1000 / customers, revenue / sales)


def changes(before, now):
    r0, b0, q0, p0 = measures(before)
    r1, b1, q1, p1 = measures(now)
    price = (p1 - p0) * (q1 + q0) / 2
    use = (q1 - q0) * (p1 + p0) / 2
    assert abs(b1 - b0 - price - use) < D('1e-16')
    numeric = [r1, r0, b1, b0, q1, q0, (r1/r0-1)*100,
               (b1/b0-1)*100, (q1/q0-1)*100, b1-b0, price, use]
    opposing = int((r1 - r0) * (b1 - b0) < 0)
    vintage = int(any('prior EIA' in x['status'] for x in (before, now)))
    return [now['state'], now['observationPeriod'], before['observationPeriod'],
            *[format(v, '.4f') for v in numeric], opposing, vintage]


def build():
    groups = defaultdict(dict)
    with (ROOT/'monthly-input.csv').open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            place, date = row['state'], row['observationPeriod']
            assert date not in groups[place], (place, date)
            groups[place][date] = row
    months = sorted(groups['US'])
    assert len(groups) == 52 and len(months) >= 13
    index = [int(t[:4])*12+int(t[5:]) for t in months]
    assert all(b-a == 1 for a, b in zip(index, index[1:]))
    assert all(sorted(group) == months for group in groups.values())
    total = 0
    with (ROOT/'bill-changes.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(fields)
        for i in range(12, len(months)):
            for group in sorted(groups):
                rows = groups[group]
                writer.writerow(changes(rows[months[i-12]], rows[months[i]]))
                total += 1
    print(f'{total:,} comparisons for {len(groups)} regions from {months[12]} to {months[-1]}')


if __name__ == '__main__':
    build()

