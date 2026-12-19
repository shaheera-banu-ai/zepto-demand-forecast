WITH sku_4w AS (
    SELECT
        f.category,
        f.sku_id,
        s.sku_name,
        ROUND(SUM(f.forecast_units), 2) AS total_4w_units,
        SUM(f.forecast_rev_inr) AS total_4w_rev_inr
    FROM forecast_next4w f
    LEFT JOIN sku_master s
        ON f.sku_id = s.sku_id
    GROUP BY
        f.category,
        f.sku_id,
        s.sku_name
),
ranked AS (
    SELECT
        category,
        sku_id,
        sku_name,
        total_4w_units,
        total_4w_rev_inr,
        ROUND(
            100.0 * total_4w_rev_inr / SUM(total_4w_rev_inr) OVER (PARTITION BY category),
            2
        ) AS category_share_pct,
        ROW_NUMBER() OVER (
            PARTITION BY category
            ORDER BY total_4w_rev_inr DESC
        ) AS rank_in_category
    FROM sku_4w
)
SELECT
    category,
    rank_in_category,
    sku_id,
    sku_name,
    total_4w_units,
    total_4w_rev_inr,
    category_share_pct
FROM ranked
WHERE rank_in_category <= 3
ORDER BY
    category,
    rank_in_category;
