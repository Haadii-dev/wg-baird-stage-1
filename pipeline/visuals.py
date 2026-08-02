"""
Chart-producing functions.
"""

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import numpy as np

from . import config


def customer_value_pareto_chart(ranking_full: pd.DataFrame, top_n: int = 15, save_path=None):
    # Bar + cumulative-line chart
    ranked = ranking_full.sort_values("rank_blended").reset_index(drop=True)
    top = ranked.head(top_n).copy()
    cum_share = ranked["share_of_total_va_pct"].cumsum()
    top["cumulative_share_pct"] = cum_share.head(top_n).values

    fig, ax1 = plt.subplots(figsize=(11, 6))

    bars = ax1.bar(
        top["Customer Name"], top["total_va_amount_gbp"],
        color="#1f4e5f", zorder=3,
    )
    ax1.set_ylabel("VA (GBP-equivalent, £)")
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"£{x:,.0f}"))
    ax1.set_xticks(range(len(top)))
    ax1.set_xticklabels(top["Customer Name"], rotation=45, ha="right")
    ax1.set_title(
        f"Top {top_n} Customers by Value Added (VA)\n"
        "Blended GBP-equivalent \u2014 native currency preserved in underlying table",
        fontsize=12, fontweight="bold",
    )

    ax2 = ax1.twinx()
    ax2.plot(
        top["Customer Name"], top["cumulative_share_pct"],
        color="#d1495b", marker="o", linewidth=2, zorder=4,
    )
    ax2.set_ylabel("Cumulative % of total VA")
    ax2.set_ylim(0, 100)
    ax2.yaxis.set_major_formatter(mticker.PercentFormatter())

    # 80% reference line
    ax2.axhline(80, color="grey", linestyle="--", linewidth=1)
    ax2.text(len(top) - 1, 82, "80%", color="grey", fontsize=9, ha="right")

    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
    return fig


def industry_quadrant_chart(industry_df: pd.DataFrame, save_path=None):
    # Quadrant/bubble chart
    d = industry_df.copy()

    fig, ax = plt.subplots(figsize=(10, 7))

    reliable = d[~d["low_sample_size"]]
    thin = d[d["low_sample_size"]]

    size_scale = 2.2  

    ax.scatter(
        reliable["va_pct"], reliable["total_va_amount_gbp"],
        s=reliable["job_count"] * size_scale,
        color="#1f4e5f", alpha=0.75, edgecolor="white", linewidth=1,
        zorder=3, label="Reliable sample",
    )
    ax.scatter(
        thin["va_pct"], thin["total_va_amount_gbp"],
        s=thin["job_count"] * size_scale,
        facecolor="none", edgecolor="#d1495b", linewidth=1.5,
        linestyle="--", zorder=3, label="Small sample (caution)",
    )

    for _, row in d.iterrows():
        ax.annotate(
            row["Industry"], (row["va_pct"], row["total_va_amount_gbp"]),
            xytext=(6, 6), textcoords="offset points", fontsize=8.5,
        )

    med_x = reliable["va_pct"].median()
    med_y = reliable["total_va_amount_gbp"].median()
    ax.axvline(med_x, color="grey", linestyle=":", linewidth=1)
    ax.axhline(med_y, color="grey", linestyle=":", linewidth=1)

    ax.set_xlabel("VA% (margin)")
    ax.set_ylabel("Total VA, GBP-equivalent (£)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"£{x:,.0f}"))
    ax.xaxis.set_major_formatter(mticker.PercentFormatter())
    ax.set_title(
        "Industry Profitability: Margin vs Scale\n"
        "Bubble size = job count \u2022 dashed = small sample, treat with caution",
        fontsize=12, fontweight="bold",
    )
    ax.legend(loc="lower right", fontsize=9, framealpha=0.9)
    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
    return fig


def rep_performance_chart(rep_df: pd.DataFrame, save_path=None):
   # Quadrant chart
    d = rep_df.copy()

    fig, ax = plt.subplots(figsize=(10, 7))

    reliable = d[~d["low_sample_size"]]
    thin = d[d["low_sample_size"]]

    size_scale = 2.2

    ax.scatter(
        reliable["va_pct"], reliable["total_va_amount_gbp"],
        s=reliable["job_count"] * size_scale,
        color="#1f4e5f", alpha=0.75, edgecolor="white", linewidth=1,
        zorder=3, label="Reliable sample",
    )
    ax.scatter(
        thin["va_pct"], thin["total_va_amount_gbp"],
        s=thin["job_count"] * size_scale,
        facecolor="none", edgecolor="#d1495b", linewidth=1.5,
        linestyle="--", zorder=3, label="Small sample (caution)",
    )

    for _, row in d.iterrows():
        label = f"{row['Rep']} ({row['n_customers']} cust.)"
        ax.annotate(
            label, (row["va_pct"], row["total_va_amount_gbp"]),
            xytext=(6, 6), textcoords="offset points", fontsize=8.5,
        )

    if len(reliable):
        med_x = reliable["va_pct"].median()
        med_y = reliable["total_va_amount_gbp"].median()
        ax.axvline(med_x, color="grey", linestyle=":", linewidth=1)
        ax.axhline(med_y, color="grey", linestyle=":", linewidth=1)

    ax.set_xlabel("VA% (margin)")
    ax.set_ylabel("Total VA, GBP-equivalent (£)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"£{x:,.0f}"))
    ax.xaxis.set_major_formatter(mticker.PercentFormatter())
    ax.set_title(
        "Sales Rep Performance: Margin vs Scale\n"
        "Bubble size = job count \u2022 label shows customers managed \u2022 dashed = small sample",
        fontsize=12, fontweight="bold",
    )
    ax.legend(loc="lower right", fontsize=9, framealpha=0.9)
    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
    return fig


def product_type_margin_chart(product_df: pd.DataFrame, save_path=None):
   # Two-panel bar chart: top 8 product types by VA
    reliable = product_df[~product_df["low_sample_size"]].copy()

    top_by_va = reliable.sort_values("total_va_amount_gbp", ascending=False).head(8)
    lowest_margin = reliable.sort_values("va_pct").head(8)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

    ax1.barh(top_by_va["Product Type"][::-1], top_by_va["total_va_amount_gbp"][::-1], color="#1f4e5f")
    ax1.set_title("Top 8 Product Types by Total VA", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Total VA, GBP-equivalent (£)")
    ax1.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"£{x:,.0f}"))

    ax2.barh(lowest_margin["Product Type"][::-1], lowest_margin["va_pct"][::-1], color="#d1495b")
    ax2.set_title("8 Lowest-Margin Product Types (VA%)\nreliable sample only", fontsize=11, fontweight="bold")
    ax2.set_xlabel("VA%")
    ax2.xaxis.set_major_formatter(mticker.PercentFormatter())

    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
    return fig


def work_type_chart(work_type_df: pd.DataFrame, save_path=None):
    # Two-panel bar chart
    d = work_type_df.sort_values("total_va_amount_gbp", ascending=False)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.5))

    ax1.bar(d["Work Type"], d["total_va_amount_gbp"], color="#1f4e5f")
    ax1.set_title("Total VA by Work Type", fontsize=11, fontweight="bold")
    ax1.set_ylabel("Total VA, GBP-equivalent (£)")
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"£{x:,.0f}"))

    d2 = work_type_df.sort_values("va_pct", ascending=False)
    colors = ["#d1495b" if low else "#1f4e5f" for low in d2["low_sample_size"]]
    ax2.bar(d2["Work Type"], d2["va_pct"], color=colors)
    ax2.set_title("VA% (margin) by Work Type", fontsize=11, fontweight="bold")
    ax2.set_ylabel("VA%")
    ax2.yaxis.set_major_formatter(mticker.PercentFormatter())

    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
    return fig


def churn_risk_scatter_chart(reorder_df: pd.DataFrame, save_path=None):
    # Log-log scatter
    d = reorder_df[reorder_df["risk_tier"] != "Insufficient History"].copy()

    tier_colors = {
        "On Track": "#3a923a",
        "Due Soon": "#e0a72e",
        "Follow-Up Opportunity": "#e0752e",
        "Lapsed / High Risk": "#d1495b",
    }

    fig, ax = plt.subplots(figsize=(10, 7.5))

    for tier, color in tier_colors.items():
        sub = d[d["risk_tier"] == tier]
        if len(sub) == 0:
            continue
        ax.scatter(
            sub["median_gap_days"], sub["days_since_last_order"],
            color=color, label=tier, s=70, alpha=0.85, edgecolor="white", linewidth=0.5, zorder=3,
        )

    x_range = np.array([max(d["median_gap_days"].min(), 1), d["median_gap_days"].max() * 1.1])
    for multiplier, style, label in [(1.0, ":", "1.0x (on track boundary)"),
                                      (1.5, "--", "1.5x (follow-up boundary)"),
                                      (3.0, "-", "3.0x (lapsed boundary)")]:
        ax.plot(x_range, x_range * multiplier, color="grey", linestyle=style, linewidth=1, zorder=1)

    d["_overdue_ratio"] = d["days_since_last_order"] / d["median_gap_days"]
    to_label = d.sort_values("_overdue_ratio", ascending=False).head(5)
    for _, row in to_label.iterrows():
        ax.annotate(
            row["Customer Name"], (row["median_gap_days"], row["days_since_last_order"]),
            xytext=(6, 6), textcoords="offset points", fontsize=8.5, fontweight="bold",
        )

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Customer's typical order gap, median days (log scale)")
    ax.set_ylabel("Days since last order (log scale)")
    ax.set_title(
        "Reorder / Churn Risk: Each Customer vs Their Own History\n"
        "Above the dashed/solid lines = overdue relative to that customer's normal cadence",
        fontsize=12, fontweight="bold",
    )
    ax.legend(loc="upper left", fontsize=9, framealpha=0.9)
    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
    return fig


def monthly_trend_chart(monthly_df: pd.DataFrame, save_path=None):
    # Line chart of monthly VA (GBP-equivalent)
    
    d = monthly_df.sort_values("month_date").reset_index(drop=True)
    first_provisional_idx = d.index[d["is_provisional"]].min() if d["is_provisional"].any() else None

    fig, ax = plt.subplots(figsize=(13, 6))

    if first_provisional_idx is not None and first_provisional_idx > 0:
        solid = d.iloc[: first_provisional_idx + 1]
        dashed = d.iloc[first_provisional_idx:]
        ax.plot(solid["month_date"], solid["total_va_amount_gbp"], color="#1f4e5f", linewidth=2, zorder=3)
        ax.plot(dashed["month_date"], dashed["total_va_amount_gbp"], color="#1f4e5f", linewidth=2, linestyle="--", zorder=3)
        ax.axvspan(
            d.iloc[first_provisional_idx]["month_date"], d["month_date"].max(),
            color="#d1495b", alpha=0.08, zorder=1,
        )
        ax.text(
            d.iloc[first_provisional_idx]["month_date"], ax.get_ylim()[1] if ax.get_ylim()[1] else 0,
            "  provisional (jobs still open)", color="#d1495b", fontsize=9, va="top",
        )
    else:
        ax.plot(d["month_date"], d["total_va_amount_gbp"], color="#1f4e5f", linewidth=2, zorder=3)

    ax.set_ylabel("Total VA, GBP-equivalent (£)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"£{x:,.0f}"))
    ax.set_title(
        "Monthly Value Added (VA), Jan 2023 \u2013 Latest\n"
        "Dashed / shaded region = provisional months, jobs still open",
        fontsize=12, fontweight="bold",
    )
    fig.autofmt_xdate()
    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
    return fig


def seasonality_chart(season_df: pd.DataFrame, save_path=None):
    # Bar chart of average VA by calendar month (Jan-Dec)
    
    d = season_df.copy()
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    d["month_name"] = d["calendar_month"].apply(lambda m: month_names[m - 1])

    fig, ax = plt.subplots(figsize=(11, 6))
    bars = ax.bar(d["month_name"], d["avg_va_amount_gbp"], color="#1f4e5f", zorder=3)

    for bar, n_years in zip(bars, d["n_years_observed"]):
        ax.annotate(
            f"n={n_years}", (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            xytext=(0, 4), textcoords="offset points", ha="center", fontsize=8, color="grey",
        )

    ax.set_ylabel("Average VA, GBP-equivalent (£)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"£{x:,.0f}"))
    ax.set_title(
        "Seasonality: Average VA by Calendar Month\n"
        "\"n=\" above each bar is the number of years averaged (2026 only has Jan\u2013May)",
        fontsize=12, fontweight="bold",
    )
    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
    return fig


def _period_bar_chart(df, x_col, x_labels, title, save_path=None):
    
    fig, ax = plt.subplots(figsize=(11, 5.5))

    colors = ["#1f4e5f" if not prov else "none" for prov in df["is_provisional"]]
    edgecolors = ["#1f4e5f" if not prov else "#d1495b" for prov in df["is_provisional"]]
    hatches = [None if not prov else "//" for prov in df["is_provisional"]]

    bars = ax.bar(x_labels, df["total_va_amount_gbp"], color=colors, edgecolor=edgecolors, linewidth=1.5)
    for bar, hatch in zip(bars, hatches):
        if hatch:
            bar.set_hatch(hatch)

    ax.set_ylabel("Total VA, GBP-equivalent (£)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"£{x:,.0f}"))
    ax.set_title(title, fontsize=12, fontweight="bold")

    from matplotlib.patches import Patch
    legend_elems = [
        Patch(facecolor="#1f4e5f", label="Complete"),
        Patch(facecolor="none", edgecolor="#d1495b", hatch="//", label="Provisional (incomplete)"),
    ]
    ax.legend(handles=legend_elems, loc="upper left", fontsize=9)
    fig.autofmt_xdate()
    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
    return fig


def quarterly_trend_chart(quarterly_df: pd.DataFrame, save_path=None):
    return _period_bar_chart(
        quarterly_df, "quarter", quarterly_df["quarter_label"],
        "Quarterly Value Added (VA)\nHatched = provisional (incomplete quarter or jobs still open)",
        save_path=save_path,
    )


def yearly_trend_chart(yearly_df: pd.DataFrame, save_path=None):
    return _period_bar_chart(
        yearly_df, "year", yearly_df["year"].astype(str),
        "Yearly Value Added (VA)\nHatched = provisional (incomplete year or jobs still open)",
        save_path=save_path,
    )


if __name__ == "__main__":
    from .clean import clean_data
    from .insights import (
        customer_value_ranking, industry_profitability, product_type_profitability,
        customer_reorder_and_churn, monthly_trend, seasonality_by_month,
    )

    data = clean_data()
    full_ranking = customer_value_ranking(data, top_n=None)

    out_path = config.OUTPUT_DIR / "customer_value_pareto.png"
    customer_value_pareto_chart(full_ranking, top_n=15, save_path=out_path)
    print(f"Saved chart to {out_path}")

    ind = industry_profitability(data)
    out_path2 = config.OUTPUT_DIR / "industry_quadrant.png"
    industry_quadrant_chart(ind, save_path=out_path2)
    print(f"Saved chart to {out_path2}")

    pt = product_type_profitability(data)
    out_path3 = config.OUTPUT_DIR / "product_type_margin.png"
    product_type_margin_chart(pt, save_path=out_path3)
    print(f"Saved chart to {out_path3}")

    reorder = customer_reorder_and_churn(data)
    out_path4 = config.OUTPUT_DIR / "churn_risk_scatter.png"
    churn_risk_scatter_chart(reorder, save_path=out_path4)
    print(f"Saved chart to {out_path4}")

    monthly = monthly_trend(data)
    out_path5 = config.OUTPUT_DIR / "monthly_trend.png"
    monthly_trend_chart(monthly, save_path=out_path5)
    print(f"Saved chart to {out_path5}")

    season = seasonality_by_month(monthly)
    out_path6 = config.OUTPUT_DIR / "seasonality.png"
    seasonality_chart(season, save_path=out_path6)
    print(f"Saved chart to {out_path6}")