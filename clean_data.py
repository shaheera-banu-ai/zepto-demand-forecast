import pandas as pd
import numpy as np
from pathlib import Path

RAW_PATH = Path("data/raw_daily_sales.csv")
OUT_PATH = Path("data/clean_daily_sales.csv")


def clean_daily_sales(raw_path: Path = RAW_PATH, out_path: Path = OUT_PATH) -> pd.DataFrame:
    df = pd.read_csv(raw_path, dtype=str)
    rows_raw = len(df)

    # 1. Drop exact duplicate rows (first, per A1 order)
    df = df.drop_duplicates().copy()
    dupes_removed = rows_raw - len(df)

    # 2. Strip spaces from sku_id and make it uppercase
    sku_before = df["sku_id"].nunique()
    df["sku_id"] = df["sku_id"].str.strip().str.upper()
    sku_after = df["sku_id"].nunique()

    # 3. Turn selling_price text (e.g. "₹560" or "Rs. 560") into whole number column price_inr
    df["price_inr"] = (
        df["selling_price"]
        .astype(str)
        .str.replace(r"[^0-9]", "", regex=True)
        .replace("", np.nan)
    )
    df["price_inr"] = pd.to_numeric(df["price_inr"], errors="coerce").astype("Int64")
    df = df.drop(columns=["selling_price"])

    # 4. units_sold above 1,000 is an entry error: set it blank
    df["units_sold"] = pd.to_numeric(df["units_sold"], errors="coerce")
    outliers_mask = df["units_sold"] > 1000
    outliers_blanked = int(outliers_mask.sum())
    df.loc[outliers_mask, "units_sold"] = np.nan

    # 5. Every other blank units_sold stays blank
    total_nulls = int(df["units_sold"].isna().sum())

    # Keep exact required columns in order
    df = df[["sale_date", "sku_id", "units_sold", "price_inr"]]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, na_rep="")

    print(f"Raw rows:           {rows_raw}")
    print(f"Duplicates dropped: {dupes_removed} -> {len(df)} rows")
    print(f"Distinct sku_id:    {sku_before} -> {sku_after}")
    print(f"Outliers (>1000):   {outliers_blanked} (blanked to null)")
    print(f"Total null sales:   {total_nulls}")
    print(f"Clean rows written: {len(df)} -> {out_path}")
    return df


if __name__ == "__main__":
    clean_daily_sales()
