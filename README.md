# W&G Baird Sales Analytics  KTP Stage 1 Task

**A system, not a report.** Programmatic analysis of W&G Baird's sales transaction data, built to be re-run against any new extract in the same schema — every insight, chart and table regenerates automatically, with zero code changes.

Built for the AI Engineer / Data Scientist KTP Associate Stage 1 assessment (Ref 26/113420), W&G Baird Ltd × Queen's University Belfast.

![Overview page](./assets/overview.png)

## What it does

- **Ranks by Value Added (VA), not Sell Price** — throughout every page, since revenue alone can make a thin-margin account look valuable
- **Flags churn risk against each customer's own ordering history**, not one flat rule for everyone — a fast B2B account and an annual academic-cycle publisher are judged on their own terms
- **Refreshes automatically** on any new data file in the same schema — no code changes required
- **Fails safely and loudly on bad data** rather than silently producing a wrong answer — an unrecognised currency, a missing column, or an invalid date all stop the pipeline with a specific, actionable error message
- **Escalates ambiguous data-cleaning decisions to a human**, once, and remembers the answer for every future refresh (see the Data Quality page's merge wizard)

![Reorder & churn page](./assets/reorder%20&%20churn.png)

## Proven, not just claimed

- **Dynamic system, verified**: the same code was run against two real snapshots of the data, five months apart (5,540 → 6,355 rows), every number updated correctly
- **Stress-tested against failure**: 12 deliberately corrupted input files (missing columns, invalid dates, unrecognised currencies, empty files) checked across all 8 dashboard pages — 96 test combinations, all correct
- **Testing found a real bug**: an unrecognised currency was being silently treated as GBP, with no warning. It's fixed now, and the system fails loudly instead.

## Project structure

```
pipeline/
  config.py           # paths, FX rate, and every documented cleaning decision
  clean.py            # load_raw() + clean_data() -- the one place raw data is touched
  dedup.py            # near-duplicate category detection + the human-decision persistence layer
  insights.py          # one function per insight (customer value, churn, trend, industry, rep, work type...)
  plotly_charts.py     # interactive Plotly chart functions, used by the dashboard
  visuals.py            # matplotlib chart functions, used by the CLI for static PNG output
  theme.py              # design system: palette, fonts, CSS injection, reusable HTML components
  dashboard.py       # the dashboard entry point -- run this
  run_pipeline.py       # CLI: run everything against any data file, write CSVs + static charts + summary.json

app_pages/
  overview.py, customer_value.py, industry_product.py, reorder_churn.py,
  trend_seasonality.py, reps_worktype.py, data_quality.py, method_definitions.py

data/
  sample_data.xlsx              # as supplied
  snapshot_a_dec2025.xlsx        # real data, filtered to SalesIn <= 2025-12-31
  snapshot_b_may2026.xlsx        # full dataset -- used together to prove the system is genuinely dynamic

assets/                 # W&G Baird / QUB / Innovate UK logos (sidebar + footer)
.streamlit/config.toml   # Streamlit theme, colour-matched to theme.py's design tokens
tests/edge_case_data/    # the 12 deliberately corrupted files used for stress-testing
```

## Running the dashboard

```bash
pip install -r requirements.txt
python -m streamlit run pipeline/dashboard.py
```

Opens at `http://localhost:8501`. Pick a data source from the top-right of the header (sample data, either of the two dated snapshots, or upload your own file in the same schema).

## Key design decisions

| Choice | Why |
|---|---|
| Value Added, not Sell Price | Nets out materials and purchases — reflects what a customer actually contributes, not revenue passing through |
| Relative churn thresholds | Each customer judged against their own historical cadence — a flat "90 days" rule misreads both fast accounts and annual-cycle customers |
| Closed jobs for profitability, all jobs for trend/churn | Different questions need different scope: a profitability figure needs a settled cost; a trend or churn signal is still real even mid-job |
| Two-tier category deduplication | Safe, unambiguous near-duplicates auto-merge; anything ambiguous is escalated to a human once and remembered permanently |
| GBP-equivalent *and* native currency views, side by side | The blended view is a labelled simplification (one snapshot FX rate), never the only option |

See the dashboard's **Method & definitions** page for the full scope and limitations, stated plainly.

## Testing

```bash
# Edge-case files used for stress-testing live in tests/edge_case_data/
# Each one is fed through every dashboard page; 4 are expected to fail loudly
# with a specific error message, 8 are expected to run cleanly.
```

12 files × 8 pages = 96 verified combinations. See `tests/edge_case_data/` for the individual files.

## Deployment

Deployed via [Streamlit Community Cloud](https://share.streamlit.io) — free tier, connects directly to this repo. Main file path: `pipeline/dashboard.py`.