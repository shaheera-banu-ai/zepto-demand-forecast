from pathlib import Path
import numpy as np
import pandas as pd

from forecast import load_data, make_forecast

OUT_BACKTEST = Path("outputs/backtest.csv")
OUT_FORECAST = Path("outputs/forecast_next4w.csv")
ORIGINS = [94, 113, 134]
HORIZON = 4


def run_backtest() -> pd.DataFrame:
    weekly, sku_master, weeks = load_data()

    all_runs = []
    for origin in ORIGINS:
        fc = make_forecast(
            origin=origin,
            horizon=HORIZON,
            weekly=weekly,
            sku_master=sku_master,
            weeks=weeks,
        )
        all_runs.append(fc)

    bt = pd.concat(all_runs, ignore_index=True)

    # Merge actual weekly units for the backtest horizon weeks
    actuals = weekly[["sku_id", "week_no", "weekly_units"]].rename(
        columns={"weekly_units": "actual_units"}
    )
    bt = bt.merge(actuals, on=["sku_id", "week_no"], how="inner")

    # Compute error metrics
    bt["error_units"] = (bt["actual_units"] - bt["forecast_units"]).round(2)
    bt["abs_error"] = bt["error_units"].abs().round(2)
    bt["pct_error"] = np.where(
        bt["actual_units"] > 0,
        (bt["error_units"] / bt["actual_units"]),
        np.nan,
    )
    bt["ape_pct"] = (bt["pct_error"].abs() * 100.0).round(2)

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
        "actual_units",
        "error_units",
        "abs_error",
        "ape_pct",
    ]
    bt = bt[cols].sort_values(["origin_week", "week_no", "sku_id"]).reset_index(drop=True)

    OUT_BACKTEST.parent.mkdir(parents=True, exist_ok=True)
    bt.to_csv(OUT_BACKTEST, index=False)
    print(f"Backtest rows written: {len(bt)} -> {OUT_BACKTEST}")
    return bt


def print_accuracy_tables(bt: pd.DataFrame):
    print("\n=== C2: MAPE Summary ===")
    overall_mape = bt["ape_pct"].mean()
    print(f"Overall MAPE: {overall_mape:.2f}%")

    print("\nMAPE: Festive vs Non-Festive")
    fest_tbl = (
        bt.groupby("is_festive_week", as_index=False)
        .agg(rows=("ape_pct", "count"), mape_pct=("ape_pct", "mean"))
    )
    fest_tbl["week_type"] = fest_tbl["is_festive_week"].map({0: "Non-festive", 1: "Festive"})
    fest_tbl["mape_pct"] = fest_tbl["mape_pct"].round(2)
    print(fest_tbl[["week_type", "rows", "mape_pct"]].to_markdown(index=False))

    print("\nMAPE by Category")
    cat_tbl = (
        bt.groupby("category", as_index=False)
        .agg(rows=("ape_pct", "count"), mape_pct=("ape_pct", "mean"))
        .sort_values("mape_pct")
    )
    cat_tbl["mape_pct"] = cat_tbl["mape_pct"].round(2)
    print(cat_tbl.to_markdown(index=False))


def add_accuracy_bands(bt: pd.DataFrame):
    """
    C3: Compute mean (mu) and std dev (s) of relative percentage error
    ((actual - forecast) / forecast) from the backtest, check the empirical
    rule, and add lower_units / upper_units (+/- 1s and +/- 2s) to
    outputs/forecast_next4w.csv.
    """
    rel_err = (bt["actual_units"] - bt["forecast_units"]) / bt["forecast_units"]
    mu = rel_err.mean()
    s = rel_err.std(ddof=1)

    within_1s = ((rel_err >= mu - s) & (rel_err <= mu + s)).mean() * 100
    within_2s = ((rel_err >= mu - 2 * s) & (rel_err <= mu + 2 * s)).mean() * 100

    print("\n=== C3: Accuracy Band Stats (relative error: (actual - forecast) / forecast) ===")
    print(f"mu (mean):       {mu:.4f}")
    print(f"s  (std dev):    {s:.4f}")
    print(f"Within mu ± 1s:  {within_1s:.1f}%  (empirical rule ~68%)")
    print(f"Within mu ± 2s:  {within_2s:.1f}%  (empirical rule ~95%)")

    if OUT_FORECAST.exists():
        fc = pd.read_csv(OUT_FORECAST)
        # 95% band (mu +/- 2s), clipped at 0 so units are never negative
        fc["lower_units"] = (fc["forecast_units"] * (1 + mu - 2 * s)).clip(lower=0).round(2)
        fc["upper_units"] = (fc["forecast_units"] * (1 + mu + 2 * s)).round(2)
        fc.to_csv(OUT_FORECAST, index=False)
        print(f"\nUpdated {OUT_FORECAST} with lower_units and upper_units.")


if __name__ == "__main__":
    bt_df = run_backtest()
    print_accuracy_tables(bt_df)
    add_accuracy_bands(bt_df)
