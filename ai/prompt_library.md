# Prompt Library — Zepto Festive Demand Forecast

Reusable prompts used across data cleaning, SQL aggregation, forecasting, backtesting, and cold-start modeling. Each prompt specifies exact inputs, rules, and output schema to prevent hallucinated columns or leakage.

---

## 1. Data Cleaning (`clean_data.py`)
**Goal:** Standardize `data/raw_daily_sales.csv` into `data/clean_daily_sales.csv` with an auditable data-quality log.

> Write a Python script `clean_data.py` that reads `data/raw_daily_sales.csv` as strings and applies these steps in exact order:
> 1. Drop exact duplicate rows.
> 2. Strip whitespace and uppercase `sku_id`.
> 3. Strip non-numeric characters from `selling_price` (e.g., `Rs. `, `₹`) and convert to nullable integer column `price_inr`, dropping `selling_price`.
> 4. Convert `units_sold` to numeric; set values `> 1000` to null (entry errors). Leave all other blanks as null.
> 5. Save `sale_date, sku_id, units_sold, price_inr` to `data/clean_daily_sales.csv` with empty strings for nulls.
> Print counts for raw rows, duplicates dropped, distinct `sku_id` before/after, outliers blanked, and total null sales.

---

## 2. Weekly Demand SQL Aggregation (`sql/01_weekly_demand.sql`)
**Goal:** Aggregate daily cleaned sales to weekly SKU demand using the `calendar` table.

> Write a SQLite query `sql/01_weekly_demand.sql` joining `clean_daily_sales d` with `calendar c` on `d.sale_date = c.date`.
> Group by `d.sku_id`, `c.week_no`, `c.week_start`, `c.is_festive_week`, `c.festival_label`.
> Compute `weekly_units` as `ROUND(7.0 * AVG(d.units_sold), 2)` (ignoring null days) and `price_inr` as `MAX(d.price_inr)`.
> Order by `c.week_no, d.sku_id`.

---

## 3. Core 4-Week Forecast (`forecast.py`)
**Goal:** Build a leak-free baseline + festive multiplier model.

> Write `forecast.py` with three reusable functions:
> - `baseline(weekly, origin, window=8)`: mean of each SKU's most recent `window` non-festive weeks with `week_no <= origin`.
> - `festive_multipliers(origin, weekly, sku_master, window=8)`: mean ratio of `weekly_units / baseline_units` per `(category, festival_label)` using only `week_no <= origin`.
> - `make_forecast(origin, horizon=4, ...)`: generate forecasts for weeks `(origin + 1)` to `(origin + horizon)` for SKUs with at least 8 weeks of history up to `origin`.
> Exclude cold-start SKUs with `< 8` weeks of history and save origin `144` output to `outputs/forecast_next4w.csv`. Keep all revenue in whole INR.

---

## 4. Top-3 Per Category SQL Ranking (`sql/02_rank_forecast.sql`)
**Goal:** Rank the top 3 SKUs per category by 4-week forecasted INR value and share of category revenue.

> Write a SQLite query `sql/02_rank_forecast.sql` using CTEs on `forecast_next4w` joined with `sku_master`.
> Aggregate 4-week `total_4w_units` and `total_4w_rev_inr` per `(category, sku_id, sku_name)`.
> Use window functions: `SUM(total_4w_rev_inr) OVER (PARTITION BY category)` for `category_share_pct` and `ROW_NUMBER() OVER (PARTITION BY category ORDER BY total_4w_rev_inr DESC)` for `rank_in_category`.
> Filter `rank_in_category <= 3` and order by `category, rank_in_category`.

---

## 5. Multi-Origin Backtest & Accuracy Bands (`backtest.py`)
**Goal:** Evaluate forecast error across origins `94`, `113`, and `134` and compute empirical error bands.

> Write `backtest.py` importing `load_data` and `make_forecast` from `forecast.py`.
> Run `make_forecast` at origins `[94, 113, 134]` with `horizon=4`, merge with actual `weekly_units`, and save `outputs/backtest.csv`.
> Print overall MAPE, festive vs. non-festive MAPE, and category-level MAPE as Markdown tables.
> Compute mean (`mu`) and sample std dev (`s`) of relative error `(actual - forecast) / forecast`, check empirical rule coverage (`mu ± 1s`, `mu ± 2s`), and append `lower_units` and `upper_units` to `outputs/forecast_next4w.csv`.

---

## 6. Cold-Start SKU Extension (`sql/03_cold_start.sql`)
**Goal:** Forecast recently launched SKUs (`launch_date >= '2025-09-08'`) that lack 8 weeks of history.

> Write a SQLite query `sql/03_cold_start.sql` that selects SKUs from `sku_master` with `launch_date >= '2025-09-08'`, computes each SKU's observed average weekly units for `week_no <= 144` from `weekly_demand`, and applies the category-level average `festive_multiplier` from `forecast_next4w` for weeks `145–148`.
> Tag every row with `method = 'cold_start_category_proxy'` and calculate `forecast_rev_inr` in whole INR.
