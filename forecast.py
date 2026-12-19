from pathlib import Path
import numpy as np
import pandas as pd

WEEKLY_PATH = Path("data/weekly_demand.csv")
SKU_PATH = Path("data/sku_master.csv")
CAL_PATH = Path("data/calendar.csv")
OUT_PATH = Path("outputs/forecast_next4w.csv")


def load_data():
    """Load cleaned weekly demand, SKU master, and week-level calendar."""
    weekly = pd.read_csv(WEEKLY_PATH)
    sku_master = pd.read_csv(SKU_PATH)
    cal = pd.read_csv(CAL_PATH)

    # Deduplicate calendar to one row per week
    weeks = (
        cal[["week_no", "week_start", "is_festive_week", "festival_label"]]
        .drop_duplicates(subset=["week_no"])
        .sort_values("week_no")
        .reset_index(drop=True)
    )
    return weekly, sku_master, weeks


def baseline(weekly: pd.DataFrame, origin: int, window: int = 8) -> pd.DataFrame:
    """
    Compute each SKU's non-festive baseline weekly demand using only
    non-festive weeks up to and including `origin`.

    Uses the mean of the most recent `window` non-festive weeks per SKU.
    Falls back to all available non-festive weeks if fewer than `window` exist.
    """
    hist = weekly[(weekly["week_no"] <= origin) & (weekly["is_festive_week"] == 0)].copy()
    hist = hist.sort_values(["sku_id", "week_no"])

    recent = hist.groupby("sku_id", group_keys=False).tail(window)
    base = (
        recent.groupby("sku_id", as_index=False)
        .agg(
            baseline_units=("weekly_units", "mean"),
            non_festive_weeks_used=("week_no", "count"),
            price_inr=("price_inr", "last"),
        )
    )
    return base


def festive_multipliers(
    origin: int,
    weekly: pd.DataFrame | None = None,
    sku_master: pd.DataFrame | None = None,
    window: int = 8,
) -> pd.DataFrame:
    """
    Estimate category-level festive uplift multipliers for each festival_label
    using only historical data up to and including `origin`.

    Multiplier = mean(festive weekly_units / SKU non-festive baseline) per (category, festival_label).
    If a category has no history for a given festival_label, falls back to the
    overall festival_label multiplier, then 1.0.
    """
    if weekly is None or sku_master is None:
        weekly, sku_master, _ = load_data()

    base = baseline(weekly, origin, window=window)[["sku_id", "baseline_units"]]
    hist_fest = weekly[(weekly["week_no"] <= origin) & (weekly["is_festive_week"] == 1)].copy()

    merged = (
        hist_fest
        .merge(sku_master[["sku_id", "category"]], on="sku_id", how="left")
        .merge(base, on="sku_id", how="inner")
    )
    merged = merged[merged["baseline_units"] > 0].copy()
    merged["ratio"] = merged["weekly_units"] / merged["baseline_units"]

    cat_mult = (
        merged.groupby(["category", "festival_label"], as_index=False)["ratio"]
        .mean()
        .rename(columns={"ratio": "festive_multiplier"})
    )
    cat_mult["festive_multiplier"] = cat_mult["festive_multiplier"].round(4)
    return cat_mult


def make_forecast(
    origin: int,
    horizon: int = 4,
    weekly: pd.DataFrame | None = None,
    sku_master: pd.DataFrame | None = None,
    weeks: pd.DataFrame | None = None,
    window: int = 8,
    min_history_weeks: int = 8,
) -> pd.DataFrame:
    """
    Generate a `horizon`-week SKU-level forecast for weeks (origin + 1)
    through (origin + horizon) using only data up to `origin`.
    """
    if weekly is None or sku_master is None or weeks is None:
        weekly, sku_master, weeks = load_data()

    # Identify core SKUs with enough history up to origin
    hist_counts = (
        weekly[weekly["week_no"] <= origin]
        .groupby("sku_id")["week_no"]
        .count()
    )
    eligible_skus = hist_counts[hist_counts >= min_history_weeks].index

    base = baseline(weekly, origin, window=window)
    base = base[base["sku_id"].isin(eligible_skus)].copy()
    base = base.merge(sku_master[["sku_id", "category"]], on="sku_id", how="left")

    mults = festive_multipliers(origin, weekly=weekly, sku_master=sku_master, window=window)
    overall_mults = (
        mults.groupby("festival_label")["festive_multiplier"]
        .mean()
        .to_dict()
    )

    future_weeks = weeks[(weeks["week_no"] > origin) & (weeks["week_no"] <= origin + horizon)].copy()

    # Cross-join eligible SKUs with the future forecast horizon weeks
    base["_key"] = 1
    future_weeks["_key"] = 1
    fc = base.merge(future_weeks, on="_key").drop(columns=["_key"])

    # Attach category-specific festive multiplier
    fc = fc.merge(mults, on=["category", "festival_label"], how="left")

    # Apply multiplier rules:
    # - Non-festive week -> 1.0
    # - Festive week -> category multiplier, else overall festival multiplier, else 1.0
    def resolve_mult(row):
        if row["is_festive_week"] == 0:
            return 1.0
        if pd.notna(row["festive_multiplier"]):
            return float(row["festive_multiplier"])
        return float(overall_mults.get(row["festival_label"], 1.0))

    fc["festive_multiplier"] = fc.apply(resolve_mult, axis=1).round(4)
    fc["forecast_units"] = (fc["baseline_units"] * fc["festive_multiplier"]).round(2)
    fc["forecast_rev_inr"] = (fc["forecast_units"] * fc["price_inr"]).round(0).astype("Int64")
    fc["origin_week"] = origin

    cols = [
        "origin_week",
        "sku_id",
        "category",
        "week_no",
        "week_start",
        "is_festive_week",
        "festival_label",
        "baseline_units",
        "festive_multiplier",
        "forecast_units",
        "price_inr",
        "forecast_rev_inr",
    ]
    fc = fc[cols].sort_values(["week_no", "sku_id"]).reset_index(drop=True)
    return fc


if __name__ == "__main__":
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    weekly, sku_master, weeks = load_data()

    origin = 144
    fc = make_forecast(origin, horizon=4, weekly=weekly, sku_master=sku_master, weeks=weeks)
    fc.to_csv(OUT_PATH, index=False)

    # Report cold-start SKUs excluded from core forecast
    hist_counts = weekly[weekly["week_no"] <= origin].groupby("sku_id")["week_no"].count()
    cold_start = sorted(hist_counts[hist_counts < 8].index.tolist())

    print(f"Origin week: {origin}")
    print(f"Core forecast rows written: {len(fc)} -> {OUT_PATH}")
    print(f"Cold-start SKUs excluded (<8 weeks history): {cold_start}")
    print("\nCluster totals by week:")
    print(
        fc.groupby(["week_no", "week_start", "festival_label"], dropna=False)[["forecast_units", "forecast_rev_inr"]]
        .sum()
        .reset_index()
        .to_string(index=False)
    )
