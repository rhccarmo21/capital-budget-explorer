# Reproduction guide

## Source-only verification

    uv sync --locked
    uv run --locked pytest
    uv run --locked ruff check .

22 tests passed during the institutional candidate validation.
The tests do not need the full fiscal data.

## Analytical prerequisites

Place this checkout next to brazilian-capital-budget-priorities
under laboratory/projects/. The dashboard resolves its inputs
relative to that sibling, not from DATASETS_ROOT.

Required files in the research project's data/processed/capitals-2024-v1/:

- capital-totals.csv (26 capital totals)
- functional-indicators.csv (521 reported functional observations)
- SHA256SUMS (source manifest)

Use the research repository's reproduction guide. Check the source
manifest against the files before building. The original analytical
snapshot is not included. The dashboard records source hashes and
enforces the cohort and exact monetary reconciliation.

## Build and run

From this project root, with the generated source inputs in place:

    uv run --locked python -m capital_budget_explorer.dashboard

Open reports/outputs/dashboard-v1/index.html in a browser.

Build the web edition after the standalone build:

    uv run --locked python scripts/build_web.py
    python3 reports/outputs/web-v1/server.py --check
    python3 reports/outputs/web-v1/server.py --port 8765

Open http://127.0.0.1:8765 and press Ctrl+C in the terminal to stop.

Output directories must not exist before each build.

Optional browser diagnostics (compatible Chromium installed):

    uv run --locked python scripts/check_browser.py reports/outputs/dashboard-v1 reports/outputs/web-v1 browser-validation.json

The original 10 browser checks exercised both interfaces.
They were not a security or accessibility audit or a test of
actual file downloads to disk.

The service binds to loopback and is intended for local demonstration.
