# Festive Inventory & Replenishment Decision Memo

**To:** Category & Dark-Store Operations Leadership  
**From:** Demand Planning Analytics  
**Date:** October 2025 (Forecast Origin: Week 144)  
**Subject:** Diwali 4-Week Replenishment Plan (Weeks 145–148)

---

## Executive Recommendation
Commit **base replenishment** to the **30 core SKUs** totaling **70,059 units (INR 27,800,848)** over weeks 145–148, front-loaded ahead of the **Diwali peak in Week 147 (22,328 units / INR 9,100,646)**, and immediately taper purchase orders for **Post-Diwali Week 148 (12,400 units / INR 4,676,828)** to avoid excess holding costs.

For high-velocity festive items, **plan safety stock closer to the upper accuracy band (`upper_units`)** rather than the point forecast. Our backtest shows an average under-forecasting bias of **+14.8% (`mu = +0.1481`)** during festive surges, meaning a pure point forecast risks stockouts on peak Diwali days.

---

## Key Drivers & Concentration
- **Staples & Dry Fruits anchor revenue:** `SKU029` (Sugar 1kg, INR 2,785,860), `SKU026` (Sunflower Oil 1L, INR 2,408,333), and `SKU030` (Ghee 500ml, INR 2,256,977) account for **76.02%** of Staples value. In Dry Fruits, the top 3 SKUs (`SKU006`, `SKU007`, `SKU008`) generate **68.75%** of category value.
- **High festive sensitivity in Diyas & Decor:** `SKU012` (Rangoli Colour Set, INR 825,380) and `SKU011` (Clay Diya Pack of 12, INR 676,989) drive **67.57%** of category value and show the sharpest post-Diwali cliff (multiplier drops from `2.47x` in Week 147 to `0.55x` in Week 148).
- **Cold-start SKUs (`SKU031`, `SKU032`, `SKU033`):** Launched on `2025-09-08` with only 4 weeks of history. Using category-level festive proxy multipliers (`outputs/forecast_cold_start.csv`), allocate **7,791 units (INR 3,812,130)** across weeks 145–148, prioritizing **Dark Chocolate Gift Box (`SKU031`)** and **Sugar-Free Mithai Box (`SKU032`)** for Diwali gifting week 147.

---

## Risk & Error Profile
- **Backtest MAPE (Origins 94, 113, 134; 360 rows):** **13.92%** overall. Non-festive weeks are stable at **7.64%**, while festive weeks carry higher variance at **22.71%**.
- **Category spread:** Error is consistent across categories—ranging from **12.49% (Sweets)** to **15.47% (Snacks)**.
- **Prediction band calibration:** Relative error (`mu = 0.1481`, `s = 0.1948`) aligns closely with the empirical rule (**70.0%** within `mu ± 1s`, **95.3%** within `mu ± 2s`), validating the `lower_units` and `upper_units` columns appended to `outputs/forecast_next4w.csv`.

---

## Immediate Actions
1. **Lock Week 147 inbound capacity first:** Prioritize top-3 SKUs per category from `outputs/top3_per_category.csv`.
2. **Buffer festive stock upward:** Use `upper_units` for non-perishable gifting and decor SKUs (`Sweets` tins, `Dry Fruits`, `Diyas & Decor`).
3. **Cut Week 148 POs proactively:** Apply the post-Diwali taper immediately after Week 147 to protect dark-store shelf space.
4. **Track cold-start sell-through daily:** Re-forecast `SKU031–SKU033` once they reach 8 weeks of sales history.
