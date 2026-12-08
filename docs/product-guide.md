# Capital Budget Explorer

Version 0.1.0

Interactive presentation layer for Scientific Project 002.

The product consumes the preserved analytical CSV files
from commit 1391016 of the source research project.

Features:
- Regional and functional filtering.
- Alternative IBGE and DCA population denominators.
- Monetary, per-inhabitant and expenditure-share comparison.
- Filtered CSV export.
- Explicit missing-observation treatment.

Build:
uv run --locked --offline python -m capital_budget_explorer.dashboard

Open reports/outputs/dashboard-v1/index.html in a browser.

All monetary aggregations are precomputed using Decimal.
Browser numbers are used for presentation and sorting.

The HTML contains its own data and requires no network,
application server or JavaScript framework.

Structural validation is not browser interaction testing.

This source-code distribution excludes original datasets and generated institutional artifacts.
