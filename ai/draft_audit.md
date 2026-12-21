# Draft Audit — AI Output Verification Log

This log records where AI-generated drafts required human verification, correction, or refinement against the actual repository schema and outputs.

| Stage | Initial AI Draft Issue | Verification Check | Fix Applied | Verified Result |
|:---|:---|:---|:---|:---|
| **A2 (`sql/01_weekly_demand.sql`)** | Used placeholder column names (`week_num`, `week_end`, `festive_flag`, `festive_label`) instead of actual `calendar.csv` headers. | Ran `run_sql.py` in Colab; SQLite raised `no such column: c.week_num` and `weekly_demand.csv` was not created. | Mapped columns to `c.week_no`, `c.date`, `c.week_start`, `c.is_festive_week`, `c.festival_label` and applied `ROUND(7.0 * AVG(d.units_sold), 2)`. | `data/weekly_demand.csv` generated with shape `(4332, 7)` and 4 weeks for each cold-start SKU. |
| **B3 (`sql/02_rank_forecast.sql`)** | Initial query returned `total_4w_units`, `total_4w_rev_inr`, and `rank_in_category`, omitting each SKU's share of category revenue. | Re-read Part B3 requirements ("each one's share of its category's value (a window sum)"). | Added `ROUND(100.0 * total_4w_rev_inr / SUM(total_4w_rev_inr) OVER (PARTITION BY category), 2) AS category_share_pct`. | All 6 categories ranked 1–3 (18 rows) with exact category share percentages. |
| **C1–C3 (`backtest.py`)** | Needed confirmation that relative error sign and empirical rule coverage aligned with festive under-forecasting risk. | Executed `backtest.py` across origins `94, 113, 134` (360 rows). | Verified `mu = 0.1481`, `s = 0.1948`, `70.0%` within `mu ± 1s`, `95.3%` within `mu ± 2s`; clipped `lower_units` at `0`. | `outputs/backtest.csv` (360 rows) and updated `outputs/forecast_next4w.csv` with `lower_units` and `upper_units`. |
| **E3 (`sql/03_cold_start.sql`)** | Needed a grounded proxy method without inventing external benchmarks for `SKU031`, `SKU032`, `SKU033`. | Checked `sku_master.csv` (`launch_date >= '2025-09-08'`) and `weekly_demand.csv` (4 weeks available: 141–144). | Blended each cold-start SKU's own observed 4-week average with category-level `festive_multiplier` from `forecast_next4w.csv`. | `outputs/forecast_cold_start.csv` generated with 12 rows (3 SKUs × 4 weeks), tagged `cold_start_category_proxy`. |

## Key Audit Takeaways
- **Always validate column names against generated CSVs** before running SQL pipelines.
- **Check requirement completeness** (e.g., window sums for category share, explicit INR formatting).
- **Inspect bias, not just MAPE:** Backtest MAPE is `13.92%` overall (`7.64%` non-festive vs. `22.71%` festive), and positive mean error (`mu = +0.1481`) confirms the model slightly under-forecasts festive surges on average.
