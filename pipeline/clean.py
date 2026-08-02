"""
Loading and cleaning for the W&G Baird sales dataset.
"""

import pandas as pd
import numpy as np
from pathlib import Path

from . import config
from . import dedup


def validate_schema(df: pd.DataFrame) -> None:

    missing_cols = [c for c in config.REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(
            f"Input file is missing required column(s): {missing_cols}. "
            f"Expected all of: {config.REQUIRED_COLUMNS}"
        )

    if len(df) == 0:
        raise ValueError("Input file has no data rows (headers only). Nothing to analyse.")

    for date_col in ["SalesIn", "SalesOut", "Ship date"]:
        if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            bad_values = df[date_col][
                pd.to_datetime(df[date_col], errors="coerce").isna() & df[date_col].notna()
            ].unique()
            raise ValueError(
                f"Column '{date_col}' contains values that aren't valid dates: "
                f"{list(bad_values)[:5]}. All rows must have a real date or be blank."
            )

    n_missing_currency = df["Currency"].isna().sum()
    if n_missing_currency:
        raise ValueError(
            f"{n_missing_currency} row(s) have a missing Currency value. Currency can't be "
            f"safely defaulted (unlike Industry/Rep/Work Type/Region, a job's currency directly "
            f"determines its FX conversion -- guessing would risk silently wrong £ totals). "
            f"Every row must have a Currency of {config.RECOGNISED_CURRENCIES}."
        )

    unrecognised = set(df["Currency"].dropna().str.strip().str.lower().unique()) - config.RECOGNISED_CURRENCIES
    if unrecognised:
        raise ValueError(
            f"Unrecognised Currency value(s): {unrecognised}. Only {config.RECOGNISED_CURRENCIES} "
            f"are handled by the FX conversion logic in config.py -- add explicit support "
            f"before re-running, rather than risk an unconverted value being silently treated as GBP."
        )


def load_raw(path: Path | str = None) -> pd.DataFrame:
    """Load the raw 'Master Plain (Anon)' sheet, no transformation yet."""
    path = path or config.DEFAULT_DATA_PATH
    return pd.read_excel(path, sheet_name=config.SHEET_NAME)


def clean_data(path: Path | str = None) -> pd.DataFrame:
    """
    Load + clean in one call. Returns a dataframe ready for insight functions.

    Documented decisions (see config.py for the *why* on each):
      - Column typo rename (Puchases -> Purchases)
      - Product Type near-duplicate merge
      - Binding Type blank recoded to an explicit outsourced label
      - Derived flags for negative Mup% / Sell Price / VA Amount
      - Derived job-status split (closed vs in-flight)
      - Derived lead-time fields from the three date columns
    """
    df = load_raw(path)

    # typo rename
    df = df.rename(columns=config.COLUMN_RENAMES)
    validate_schema(df)

    # category near-duplicate handling (5 fields)
    decisions = dedup.load_merge_decisions(config.MERGE_DECISIONS_PATH)
    for field in config.DEDUP_FIELDS:
        df[field] = dedup.auto_merge_by_normalization(df[field])
        effective_merges = {
            **config.BUILTIN_MERGES.get(field, {}),
            **dedup.get_confirmed_merges(decisions, field),
        }
        if effective_merges:
            df[field] = df[field].replace(effective_merges)

    # missing-value recode, all 5 dedup fields
    for field in config.DEDUP_FIELDS:
        df[field] = df[field].fillna(config.CATEGORICAL_UNSPECIFIED_LABEL)

    # Binding Type recode
    # Different meaning for a blank here -- not "unspecified", but a
    # documented business meaning (outsourced/non-in-house finishing).
    df["Binding Type"] = df["Binding Type"].fillna(config.BINDING_TYPE_BLANK_LABEL)

    # Job status split 
    df["Is Closed"] = df["Job Status"] == config.CLOSED_STATUS

    #  date / lead-time fields
    df["Lead Time Days"] = (df["SalesOut"] - df["SalesIn"]).dt.days
    
    df["Lead Time Valid"] = df["Lead Time Days"].notna() & (df["Lead Time Days"] >= 0)

    # Outlier / anomaly flags 
    df["Flag Negative Sell Price"] = df["Sell Price"] < 0

    # Negative Mup%: common 
    df["Flag Negative Mup"] = df["Mup%"] < 0

    # Negative VA Amount
    df["Flag Negative VA"] = df["VA Amount"] < 0

    # Currenc
    is_euro = df["Currency"].str.strip().str.lower().eq("euro")
    for col in ["Sell Price", "VA Amount", "Purchases", "AmtInv"]:
        gbp_col = f"{col} (GBP equiv)"
        df[gbp_col] = np.where(is_euro, df[col] * config.FX_GBP_PER_EUR, df[col])

    return df


if __name__ == "__main__":
    data = clean_data()
    print(f"Loaded and cleaned {len(data):,} rows, {data.shape[1]} columns")
    print("\nProduct Type count after merge:", data["Product Type"].nunique())
    print("Binding Type values:\n", data["Binding Type"].value_counts())
    print("\nFlag counts:")
    print(" Negative Sell Price:", data["Flag Negative Sell Price"].sum())
    print(" Negative Mup%:", data["Flag Negative Mup"].sum())
    print(" Negative VA Amount:", data["Flag Negative VA"].sum())
    print(" Closed jobs:", data["Is Closed"].sum(), "/ ", len(data))