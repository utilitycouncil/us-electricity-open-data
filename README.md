# U.S. electricity open data

December 2026 edition covering 50 states and Washington, D.C. See the [research](https://utilitycouncil.org/research) and [data catalog](https://utilitycouncil.org/data).

| Comparison | Finding |
| --- | --- |
| Model 3 vs. Camry Hybrid at 12,000 miles, all home charging | Camry costs less in 6 of 51 jurisdictions |
| Same vehicles with 30% peak DC charging at $0.58/kWh | Camry costs less in 46 of 51 |
| 2025 annual residential electricity bill divided by median household income | Mississippi 3.36%, Utah 1.20% |

Fuel costs use October 2025 through September 2026 home electricity rates and gasoline prices for the week of December 14, 2026. They exclude vehicle ownership costs. The income ratio uses state averages and does not measure individual households.

Each JSON file includes source URLs, observation periods, units and records. Join state records on the two-letter state code. Missing prices are not zero.

## Reproduce

Use Python 3.11 or newer in a fresh virtual environment. Validate the shipped data before rebuilding.

    python -m pip install -r scripts/requirements.txt
    python scripts/validate_vault.py
    python scripts/build_vault.py
    python scripts/validate_vault.py

Rebuilding downloads federal source files and overwrites datasets. Live sources may change. Use the committed files to reproduce the published edition exactly.
