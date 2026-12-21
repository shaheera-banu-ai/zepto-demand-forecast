# AI Collaboration Log

This log documents how AI assistance was used across the project, where outputs were checked, and what was corrected before finalizing.

| Step | AI Assistance Used | Human Verification & Corrections |
|:---|:---|:---|
| **A1 (`clean_data.py`)** | Structured string-cleaning steps, duplicate removal, INR parsing, and outlier blanking. | Executed `!python clean_data.py` in Colab; verified `30374 -> 30324` rows, `96 -> 33` distinct SKUs, `12` outliers blanked, and `254` total nulls. |
| **A2 (`sql/01_weekly_demand.sql`)** | Drafted initial SQLite weekly aggregation query. | First draft used mismatched column names (`week_num`, `festive_flag`). Fixed to match `calendar.csv` (`week_no`, `date`, `week_start`, `is_festive_week`, `festival_label`) and `ROUND(7.0 * AVG(d.units_sold), 2)`. Verified `(4332, 7)` output. |
| **B1–B2 (`forecast.py`)** | Wrote modular `baseline`, `festive_multipliers`, and `make_forecast` functions with strict `week_no <= origin` filtering. | Ran origin `144` forecast; verified 120 core rows (`30 SKUs × 4 weeks`), excluded cold-start SKUs (`SKU031–SKU033`), and checked Diwali Week 147 peak (`22,328.14` units). |
| **B3 (`sql/02_rank_forecast.sql`)** | Drafted CTE + `ROW_NUMBER()` top-3 per category query. | Caught missing category share column; added `SUM(total_4w_rev_inr) OVER (PARTITION BY category)` to compute `category_share_pct`. Verified 18 rows across 6 categories. |
| **C1–C3 (`backtest.py`)** | Built multi-origin backtest (`94, 113, 134`), MAPE summary tables, and empirical-rule error bands. | Verified 360 backtest rows, overall MAPE `13.92%` (`7.64%` non-festive, `22.71%` festive), `mu = 0.1481`, `s = 0.1948`, and `lower_units`/`upper_units` columns added to `outputs/forecast_next4w.csv`. |
| **E3 (`sql/03_cold_start.sql`)** | Built category-proxy SQL forecast for SKUs launched on `2025-09-08`. | Verified 12 rows (`SKU031–SKU033 × weeks 145–148`), multipliers applied from `forecast_next4w`, and `cold_start_category_proxy` tag. |
| **D1–D3, E1, E4 (Docs)** | Drafted reusable prompt library, audit table, executive memo, and README structure. | Reviewed every figure against Colab outputs to ensure zero placeholder or ungrounded numbers. |
