# Vault validation — PASS

Checked 8 datasets; 43,057 assertions. Errors: 0.

| File | Records | SHA-256 |
| --- | ---: | --- |
| affordability_and_trends.json | 51 | `5ceab51c167e18f6131bbdfc60a5bf5bf07d812af5cf16193ea5f669422d8e29` |
| ev_vs_gas_51_states.json | 51 | `8e92f5ef4c696cf65b92ac165ca4c180b7edf443b2f4e09fbd34365a9f7dca12` |
| heating_fuels_by_state.json | 51 | `2237d3791b2b64fb62321a0cab552d4630870f8b0ec72fbb7943195ff9e0cf66` |
| solar_state_benchmarks.json | 51 | `37ba133ddcc9274d8d29449dbeeaedee1eeb18b6e2b7dbc67d11e8f0fed9651c` |
| top_100_us_utilities.json | 100 | `97f6c37706fd12869009b16f858d227587ad4be5f29912f553a745956c5bd83e` |
| tou_tariff_presets.json | 20 | `885fafe8c68896bf340ad540764b33c214c62ef36cc99b44ed1fc8b464453b0e` |
| us_home_energy_breakdown.json | 6 | `75da369faf2d60947c013cbebcad2fb717e0055abaa7059a8ec1830ca78d8702` |
| top_100_us_utilities.csv | 100 | `18b6ed58b705e08ee809bb3028f5a20a0b9487c735bbd9a8b7093b4cff77afaa` |

Checks: JSON/CSV syntax, duplicate JSON keys, finite numeric values, no JSON null values, source metadata, 51-region coverage, 81-month annual coverage, utility ranking, CSV/JSON agreement, 12-month TOU seasons, 5×51×2 EV coverage and formula reconciliation, solar yield, fuel conversion, climate category percentages and appliance cohorts.

Optional missing state fuel/installation values are represented by status strings, never numerical zero. Xcel rate version is marked hold; validation does not certify date-current tariff applicability.

