"""
Insight functions for the W&G Baird sales dataset.
"""

import pandas as pd
import numpy as np

from . import config


def customer_value_ranking(df: pd.DataFrame, top_n: int = 15) -> pd.DataFrame:
    """
    Rank customers by Value Added (VA)
    """
    closed = df[df["Is Closed"]].copy()

    grouped = closed.groupby("CustomerID", observed=True)

    agg = grouped.agg(
        job_count=("Title", "count"),
        total_sell_price=("Sell Price", "sum"),
        total_va_amount=("VA Amount", "sum"),
        total_sell_price_gbp=("Sell Price (GBP equiv)", "sum"),
        total_va_amount_gbp=("VA Amount (GBP equiv)", "sum"),
        first_order=("SalesIn", "min"),
        last_order=("SalesIn", "max"),
        loss_making_jobs=("Flag Negative VA", "sum"),
    ).reset_index()

    for col in ["Customer Name", "Currency", "Region", "Industry"]:
        mode_series = (
            closed.groupby("CustomerID", observed=True)[col]
            .agg(lambda s: s.value_counts().idxmax())
            .rename(col)
        )
        n_unique = closed.groupby("CustomerID", observed=True)[col].nunique()
        flag_col = f"has_inconsistent_{col.lower().replace(' ', '_')}"
        flag_series = (n_unique > 1).rename(flag_col)
        agg = agg.merge(mode_series, on="CustomerID", how="left")
        agg = agg.merge(flag_series, on="CustomerID", how="left")

    agg["va_pct"] = np.where(
        agg["total_sell_price"] != 0,
        agg["total_va_amount"] / agg["total_sell_price"] * 100,
        np.nan,
    )
    agg["avg_va_per_job"] = agg["total_va_amount"] / agg["job_count"]
    agg["tenure_days"] = (agg["last_order"] - agg["first_order"]).dt.days
    agg["loss_making_job_share_pct"] = agg["loss_making_jobs"] / agg["job_count"] * 100

    # Dominant Work Type per customer
    work_type_mode = (
        closed.groupby(["CustomerID"], observed=True)["Work Type"]
        .agg(lambda s: s.value_counts().idxmax())
        .rename("dominant_work_type")
    )
    work_type_share = (
        closed.groupby(["CustomerID", "Work Type"], observed=True)
        .size()
        .groupby(level=0)
        .apply(lambda s: s.max() / s.sum() * 100)
        .rename("dominant_work_type_share_pct")
    )
    agg = agg.merge(work_type_mode, on="CustomerID", how="left")
    agg = agg.merge(work_type_share, on="CustomerID", how="left")

    # Leaderboard in gbp-equivalent group
    agg["rank_blended"] = agg["total_va_amount_gbp"].rank(ascending=False, method="min").astype(int)

    # Native rank
    agg["rank_native"] = (
        agg.groupby("Currency")["total_va_amount"]
        .rank(ascending=False, method="min")
        .astype(int)
    )

    # Share of total blended VA 
    total_va_gbp = agg["total_va_amount_gbp"].sum()
    agg["share_of_total_va_pct"] = agg["total_va_amount_gbp"] / total_va_gbp * 100

    agg = agg.sort_values("rank_blended")

    cols = [
        "rank_blended", "rank_native", "CustomerID", "Customer Name", "Currency",
        "Region", "Industry", "job_count", "total_va_amount", "total_va_amount_gbp",
        "share_of_total_va_pct", "va_pct", "avg_va_per_job", "total_sell_price",
        "dominant_work_type", "dominant_work_type_share_pct",
        "loss_making_jobs", "loss_making_job_share_pct", "tenure_days",
        "has_inconsistent_customer_name", "has_inconsistent_currency",
        "has_inconsistent_region", "has_inconsistent_industry",
    ]
    result = agg[cols].reset_index(drop=True)

    return result.head(top_n) if top_n else result


def category_profitability(df: pd.DataFrame, category_col: str, min_job_count: int = 20) -> pd.DataFrame:
    #Profitability ranking by any categorical field (Industry, Product Type, Work Type.
    
    closed = df[df["Is Closed"]].copy()
    is_euro = closed["Currency"].str.strip().str.lower().eq("euro")

    closed["_va_stg"] = np.where(~is_euro, closed["VA Amount"], np.nan)
    closed["_va_euro"] = np.where(is_euro, closed["VA Amount"], np.nan)
    closed["_sell_stg"] = np.where(~is_euro, closed["Sell Price"], np.nan)
    closed["_sell_euro"] = np.where(is_euro, closed["Sell Price"], np.nan)

    grouped = closed.groupby(category_col, observed=True)

    agg = grouped.agg(
        job_count=("Title", "count"),
        n_customers=("CustomerID", "nunique"),
        total_va_amount_stg=("_va_stg", "sum"),
        total_va_amount_euro=("_va_euro", "sum"),
        total_sell_price_stg=("_sell_stg", "sum"),
        total_sell_price_euro=("_sell_euro", "sum"),
        total_va_amount_gbp=("VA Amount (GBP equiv)", "sum"),
        total_sell_price_gbp=("Sell Price (GBP equiv)", "sum"),
        loss_making_jobs=("Flag Negative VA", "sum"),
    ).reset_index()

    agg["va_pct"] = np.where(
        agg["total_sell_price_gbp"] != 0,
        agg["total_va_amount_gbp"] / agg["total_sell_price_gbp"] * 100,
        np.nan,
    )
    agg["avg_va_per_job_gbp"] = agg["total_va_amount_gbp"] / agg["job_count"]
    agg["loss_making_job_share_pct"] = agg["loss_making_jobs"] / agg["job_count"] * 100

    total_va_gbp = agg["total_va_amount_gbp"].sum()
    agg["share_of_total_va_pct"] = agg["total_va_amount_gbp"] / total_va_gbp * 100
    agg["low_sample_size"] = agg["job_count"] < min_job_count

    agg["rank_by_va"] = agg["total_va_amount_gbp"].rank(ascending=False, method="min").astype(int)

    cols = [
        "rank_by_va", category_col, "job_count", "n_customers",
        "total_va_amount_gbp", "share_of_total_va_pct", "va_pct",
        "avg_va_per_job_gbp", "total_sell_price_gbp",
        "total_va_amount_stg", "total_va_amount_euro",
        "loss_making_jobs", "loss_making_job_share_pct", "low_sample_size",
    ]
    return agg[cols].sort_values("rank_by_va").reset_index(drop=True)


def industry_profitability(df: pd.DataFrame) -> pd.DataFrame:
    #Profitability ranking by customer Industry sector.
    return category_profitability(df, "Industry", min_job_count=20)


def product_type_profitability(df: pd.DataFrame, min_job_count: int = 15) -> pd.DataFrame:
    #Profitability ranking by product type
    
    return category_profitability(df, "Product Type", min_job_count=min_job_count)


def rep_performance(df: pd.DataFrame, min_job_count: int = 20) -> pd.DataFrame:
    #Performance ranking by Sales Rep.
    
    return category_profitability(df, "Rep", min_job_count=min_job_count)


def work_type_profitability(df: pd.DataFrame, min_job_count: int = 20) -> pd.DataFrame:
    #Profitability ranking by Work Type
    
    return category_profitability(df, "Work Type", min_job_count=min_job_count)


def customer_concentration_summary(ranking: pd.DataFrame) -> dict:
 #Pareto-style concentration summary
    
    ranked = ranking.sort_values("rank_blended")
    cum_share = ranked["share_of_total_va_pct"].cumsum()

    return {
        "top_5_share_pct": round(cum_share.iloc[4], 1) if len(cum_share) >= 5 else None,
        "top_10_share_pct": round(cum_share.iloc[9], 1) if len(cum_share) >= 10 else None,
        "customers_for_80pct_va": int((cum_share <= 80).sum()) + 1,
        "total_customers": len(ranked),
    }


def customer_reorder_and_churn(
    df: pd.DataFrame,
    min_orders_for_gap: int = 3,
    due_soon_multiplier: float = 1.0,
    followup_multiplier: float = 1.5,
    lapsed_multiplier: float = 3.0,
) -> pd.DataFrame:
    """
    Reorder-gap and churn detection.
    """
    d = df.copy()

    order_events = (
        d.groupby(["CustomerID", "Customer Name", "Currency", "Region", "Industry", "SalesIn"], observed=True)
        .agg(order_va=("VA Amount", "sum"))
        .reset_index()
        .sort_values(["CustomerID", "SalesIn"])
    )

    as_of_date = d["SalesIn"].max()

    results = []
    for cust_id, grp in order_events.groupby("CustomerID", observed=True):
        grp = grp.sort_values("SalesIn")
        dates = grp["SalesIn"]
        gaps = dates.diff().dt.days.dropna()

        order_count = len(grp)
        last_order = dates.max()
        first_order = dates.min()
        days_since_last = (as_of_date - last_order).days

        row = {
            "CustomerID": cust_id,
            "Customer Name": grp["Customer Name"].iloc[0],
            "Currency": grp["Currency"].iloc[0],
            "Region": grp["Region"].iloc[0],
            "Industry": grp["Industry"].iloc[0],
            "order_event_count": order_count,
            "first_order_date": first_order,
            "last_order_date": last_order,
            "as_of_date": as_of_date,
            "days_since_last_order": days_since_last,
            "avg_order_va": grp["order_va"].mean(),
        }

        if order_count >= min_orders_for_gap and len(gaps) > 0:
            median_gap = gaps.median()
            row["median_gap_days"] = median_gap
            row["mean_gap_days"] = gaps.mean()
            row["std_gap_days"] = gaps.std()
            row["predicted_next_order_date"] = last_order + pd.Timedelta(days=median_gap)
            row["predicted_next_order_va"] = grp["order_va"].mean()

            if median_gap <= 0:
                row["risk_tier"] = "Insufficient History"
            elif days_since_last <= due_soon_multiplier * median_gap:
                row["risk_tier"] = "On Track"
            elif days_since_last <= followup_multiplier * median_gap:
                row["risk_tier"] = "Due Soon"
            elif days_since_last <= lapsed_multiplier * median_gap:
                row["risk_tier"] = "Follow-Up Opportunity"
            else:
                row["risk_tier"] = "Lapsed / High Risk"
        else:
            row["median_gap_days"] = np.nan
            row["mean_gap_days"] = np.nan
            row["std_gap_days"] = np.nan
            row["predicted_next_order_date"] = pd.NaT
            row["predicted_next_order_va"] = np.nan
            row["risk_tier"] = "Insufficient History"

        results.append(row)

    result_df = pd.DataFrame(results)
    tier_order = {"Lapsed / High Risk": 0, "Follow-Up Opportunity": 1, "Due Soon": 2, "On Track": 3, "Insufficient History": 4}
    result_df["_tier_sort"] = result_df["risk_tier"].map(tier_order)
    result_df = result_df.sort_values(["_tier_sort", "days_since_last_order"], ascending=[True, False])
    result_df = result_df.drop(columns="_tier_sort").reset_index(drop=True)

    return result_df


def churn_risk_summary(reorder_df: pd.DataFrame) -> dict:
    counts = reorder_df["risk_tier"].value_counts().to_dict()
    return {
        "as_of_date": str(reorder_df["as_of_date"].iloc[0].date()) if len(reorder_df) else None,
        "total_customers": len(reorder_df),
        "lapsed_high_risk": counts.get("Lapsed / High Risk", 0),
        "follow_up_opportunity": counts.get("Follow-Up Opportunity", 0),
        "due_soon": counts.get("Due Soon", 0),
        "on_track": counts.get("On Track", 0),
        "insufficient_history": counts.get("Insufficient History", 0),
    }


def commercial_kpi_summary(df: pd.DataFrame, reorder_df: pd.DataFrame) -> dict:
   
  #  KPIs for the dashboard.
   
    closed = df[df["Is Closed"]].copy()
    order_events = closed.drop_duplicates(subset=["CustomerID", "SalesIn"])
    n_order_events = len(order_events)
    total_sell_price_gbp = closed["Sell Price (GBP equiv)"].sum()
    avg_order_value_gbp = total_sell_price_gbp / n_order_events if n_order_events else np.nan

    total_customers = len(reorder_df)
    repeat_customers = int((reorder_df["order_event_count"] > 1).sum())
    repeat_purchase_rate_pct = (
        repeat_customers / total_customers * 100 if total_customers else np.nan
    )

    return {
        "avg_order_value_gbp": avg_order_value_gbp,
        "n_order_events": n_order_events,
        "repeat_customers": repeat_customers,
        "total_customers": total_customers,
        "repeat_purchase_rate_pct": repeat_purchase_rate_pct,
    }


def monthly_trend(df: pd.DataFrame, provisional_threshold_pct: float = 95.0) -> pd.DataFrame:
    
    #Monthly volume & value trend
    
    d = df.copy()
    d["YearMonth"] = d["SalesIn"].dt.to_period("M")

    agg = d.groupby("YearMonth", observed=True).agg(
        job_count=("Title", "count"),
        closed_count=("Is Closed", "sum"),
        total_sell_price_gbp=("Sell Price (GBP equiv)", "sum"),
        total_va_amount_gbp=("VA Amount (GBP equiv)", "sum"),
    ).reset_index()

    order_events = d.drop_duplicates(subset=["CustomerID", "SalesIn"])
    order_event_counts = (
        order_events.groupby("YearMonth", observed=True).size().rename("order_event_count")
    )
    agg = agg.merge(order_event_counts, on="YearMonth", how="left")

    agg["pct_closed"] = agg["closed_count"] / agg["job_count"] * 100
    agg["is_provisional"] = agg["pct_closed"] < provisional_threshold_pct
    agg["va_pct"] = np.where(
        agg["total_sell_price_gbp"] != 0,
        agg["total_va_amount_gbp"] / agg["total_sell_price_gbp"] * 100,
        np.nan,
    )
    agg["month_date"] = agg["YearMonth"].dt.to_timestamp()
    agg["calendar_month"] = agg["YearMonth"].dt.month
    agg["year"] = agg["YearMonth"].dt.year

    return agg.sort_values("YearMonth").reset_index(drop=True)


def quarterly_trend(monthly_df: pd.DataFrame) -> pd.DataFrame:

   # Quarterly
    
    d = monthly_df.copy()
    d["quarter"] = d["month_date"].dt.to_period("Q")

    agg = d.groupby("quarter", observed=True).agg(
        job_count=("job_count", "sum"),
        order_event_count=("order_event_count", "sum"),
        total_sell_price_gbp=("total_sell_price_gbp", "sum"),
        total_va_amount_gbp=("total_va_amount_gbp", "sum"),
        n_months_present=("month_date", "count"),
        any_month_provisional=("is_provisional", "any"),
    ).reset_index()

    agg["is_provisional"] = agg["any_month_provisional"] | (agg["n_months_present"] < 3)
    agg["va_pct"] = np.where(
        agg["total_sell_price_gbp"] != 0,
        agg["total_va_amount_gbp"] / agg["total_sell_price_gbp"] * 100,
        np.nan,
    )
    agg["quarter_label"] = agg["quarter"].astype(str)
    agg["quarter_start"] = agg["quarter"].dt.to_timestamp()

    return agg.sort_values("quarter").reset_index(drop=True)


def yearly_trend(monthly_df: pd.DataFrame) -> pd.DataFrame:
    #yearly
    d = monthly_df.copy()
    d["year"] = d["month_date"].dt.year

    agg = d.groupby("year", observed=True).agg(
        job_count=("job_count", "sum"),
        order_event_count=("order_event_count", "sum"),
        total_sell_price_gbp=("total_sell_price_gbp", "sum"),
        total_va_amount_gbp=("total_va_amount_gbp", "sum"),
        n_months_present=("month_date", "count"),
        any_month_provisional=("is_provisional", "any"),
    ).reset_index()

    agg["is_provisional"] = agg["any_month_provisional"] | (agg["n_months_present"] < 12)
    agg["va_pct"] = np.where(
        agg["total_sell_price_gbp"] != 0,
        agg["total_va_amount_gbp"] / agg["total_sell_price_gbp"] * 100,
        np.nan,
    )

    return agg.sort_values("year").reset_index(drop=True)


def seasonality_by_month(monthly_df: pd.DataFrame) -> pd.DataFrame:
    
    #Average business activity by CALENDaR month
   
    reliable = monthly_df[~monthly_df["is_provisional"]]
    agg = reliable.groupby("calendar_month", observed=True).agg(
        avg_job_count=("job_count", "mean"),
        avg_order_event_count=("order_event_count", "mean"),
        avg_va_amount_gbp=("total_va_amount_gbp", "mean"),
        avg_va_pct=("va_pct", "mean"),
        n_years_observed=("year", "nunique"),
    ).reset_index()
    return agg.sort_values("calendar_month").reset_index(drop=True)


if __name__ == "__main__":
    from .clean import clean_data

    data = clean_data()
    top15 = customer_value_ranking(data, top_n=15)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 200)
    print("=== Top 15 customers by VA (blended GBP-equivalent rank) ===")
    print(top15[[
        "rank_blended", "Customer Name", "Currency", "job_count",
        "total_va_amount_gbp", "share_of_total_va_pct", "va_pct",
        "dominant_work_type", "loss_making_jobs",
    ]].to_string(index=False))

    full_ranking = customer_value_ranking(data, top_n=None)
    summary = customer_concentration_summary(full_ranking)
    print("\n=== Concentration summary ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")

    print("\n\n=== Industry profitability (all, ranked by VA) ===")
    ind = industry_profitability(data)
    print(ind[[
        "rank_by_va", "Industry", "job_count", "total_va_amount_gbp",
        "share_of_total_va_pct", "va_pct", "loss_making_job_share_pct", "low_sample_size",
    ]].to_string(index=False))

    print("\n\n=== Product Type profitability: top 10 by VA ===")
    pt = product_type_profitability(data)
    print(pt.head(10)[[
        "rank_by_va", "Product Type", "job_count", "total_va_amount_gbp",
        "va_pct", "loss_making_job_share_pct", "low_sample_size",
    ]].to_string(index=False))

    print("\n\n=== Product Type profitability: lowest VA% (min 15 jobs) ===")
    reliable = pt[~pt["low_sample_size"]].sort_values("va_pct").head(10)
    print(reliable[[
        "Product Type", "job_count", "total_va_amount_gbp", "va_pct", "loss_making_job_share_pct",
    ]].to_string(index=False))

    print("\n\n=== Reorder-gap / churn detection ===")
    reorder = customer_reorder_and_churn(data)
    risk_summary = churn_risk_summary(reorder)
    print("As-of date:", risk_summary["as_of_date"])
    for k, v in risk_summary.items():
        if k != "as_of_date":
            print(f"  {k}: {v}")
    print("\nLapsed / High Risk and Follow-Up Opportunity customers:")
    flagged = reorder[reorder["risk_tier"].isin(["Lapsed / High Risk", "Follow-Up Opportunity"])]
    print(flagged[[
        "Customer Name", "Industry", "order_event_count", "last_order_date",
        "days_since_last_order", "median_gap_days", "risk_tier",
    ]].to_string(index=False))

    print("\n\n=== Monthly trend (last 8 months) ===")
    monthly = monthly_trend(data)
    print(monthly[[
        "YearMonth", "job_count", "order_event_count", "total_va_amount_gbp",
        "va_pct", "pct_closed", "is_provisional",
    ]].tail(8).to_string(index=False))

    print("\n\n=== Seasonality by calendar month (provisional months excluded) ===")
    season = seasonality_by_month(monthly)
    print(season.to_string(index=False))