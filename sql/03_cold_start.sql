WITH cold_skus AS (
    SELECT
        s.sku_id,
        s.sku_name,
        s.category,
        s.launch_date
    FROM sku_master s
    WHERE s.launch_date >= '2025-09-08'
),
cold_hist AS (
    SELECT
        w.sku_id,
        ROUND(AVG(w.weekly_units), 2) AS observed_avg_weekly_units,
        MAX(w.price_inr) AS price_inr
    FROM weekly_demand w
    JOIN cold_skus c
        ON w.sku_id = c.sku_id
    WHERE w.week_no <= 144
    GROUP BY w.sku_id
),
cat_festive_mult AS (
    SELECT
        category,
        week_no,
        week_start,
        is_festive_week,
        festival_label,
        ROUND(AVG(festive_multiplier), 4) AS cat_festive_multiplier
    FROM forecast_next4w
    GROUP BY
        category,
        week_no,
        week_start,
        is_festive_week,
        festival_label
)
SELECT
    c.sku_id,
    c.sku_name,
    c.category,
    m.week_no,
    m.week_start,
    m.is_festive_week,
    m.festival_label,
    h.observed_avg_weekly_units AS proxy_baseline_units,
    m.cat_festive_multiplier AS applied_multiplier,
    ROUND(h.observed_avg_weekly_units * m.cat_festive_multiplier, 2) AS forecast_units,
    h.price_inr,
    CAST(ROUND(h.observed_avg_weekly_units * m.cat_festive_multiplier * h.price_inr, 0) AS INTEGER) AS forecast_rev_inr,
    'cold_start_category_proxy' AS method
FROM cold_skus c
JOIN cold_hist h
    ON c.sku_id = h.sku_id
JOIN cat_festive_mult m
    ON c.category = m.category
ORDER BY
    m.week_no,
    c.sku_id;
