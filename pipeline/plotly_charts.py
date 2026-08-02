"""
Plotly chart library
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .theme import PALETTE, RISK, FONT_MONO, FONT_UI, bubble_marker, provisional_bar_colors


def customer_pareto_chart(ranking_full: pd.DataFrame, top_n: int = 15) -> go.Figure:
    
    ranked = ranking_full.sort_values("rank_blended").reset_index(drop=True)
    top = ranked.head(top_n).copy()
    top["cumulative_share_pct"] = ranked["share_of_total_va_pct"].cumsum().head(top_n).values

    fig = go.Figure()
    fig.add_bar(
        x=top["Customer Name"], y=top["total_va_amount_gbp"],
        marker_color=PALETTE["ink"], name="VA (GBP-equiv)",
        hovertemplate="%{x}<br>VA: £%{y:,.0f}<extra></extra>",
        yaxis="y1",
    )
    fig.add_trace(go.Scatter(
        x=top["Customer Name"], y=top["cumulative_share_pct"],
        mode="lines+markers", name="Cumulative share",
        line=dict(color=PALETTE["yellow"], width=2.6),
        marker=dict(size=7, color=PALETTE["yellow"], line=dict(width=1.6, color=PALETTE["ink"])),
        hovertemplate="Cumulative: %{y:.1f}%<extra></extra>",
        yaxis="y2",
    ))
    fig.add_hline(
        y=80, line_dash="dash", line_color=RISK["Lapsed / High Risk"], yref="y2",
    )
    fig.update_layout(
        yaxis=dict(title="VA, GBP-equivalent (£)", tickprefix="£", separatethousands=True),
        yaxis2=dict(title="Cumulative % of total VA", overlaying="y", side="right",
                     range=[0, 100], ticksuffix="%", showgrid=False),
        xaxis=dict(tickangle=-38),
        showlegend=False,
        height=420,
    )
    return fig


def industry_quadrant_chart(industry_df: pd.DataFrame) -> go.Figure:
    
    d = industry_df.copy()
    marker = bubble_marker(d["job_count"], d["low_sample_size"])

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=d["va_pct"], y=d["total_va_amount_gbp"],
        mode="markers+text", text=d["Industry"], textposition="middle right",
        textfont=dict(family=FONT_UI, size=11, color=PALETTE["ink"]),
        marker=marker,
        customdata=np.stack([d["job_count"], d["low_sample_size"]], axis=-1),
        hovertemplate="<b>%{text}</b><br>VA%%: %{x:.1f}%<br>Total VA: £%{y:,.0f}"
                      "<br>Jobs: %{customdata[0]}<extra></extra>",
    ))
    reliable = d[~d["low_sample_size"]]
    if len(reliable):
        fig.add_vline(x=reliable["va_pct"].median(), line_dash="dot", line_color=PALETTE["border_strong"])
        fig.add_hline(y=reliable["total_va_amount_gbp"].median(), line_dash="dot", line_color=PALETTE["border_strong"])

    fig.update_layout(
        xaxis=dict(title="VA% (margin)", ticksuffix="%"),
        yaxis=dict(title="Total VA, GBP-equivalent (£)", tickprefix="£", separatethousands=True),
        height=460,
    )
    return fig


def rep_quadrant_chart(rep_df: pd.DataFrame) -> go.Figure:
    d = rep_df.copy()
    marker = bubble_marker(d["job_count"], d["low_sample_size"])
    labels = [f"{row.Rep} ({row.n_customers} cust.)" for row in d.itertuples()]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=d["va_pct"], y=d["total_va_amount_gbp"],
        mode="markers+text", text=labels, textposition="middle right",
        textfont=dict(family=FONT_UI, size=11, color=PALETTE["ink"]),
        marker=marker,
        hovertemplate="<b>%{text}</b><br>VA%%: %{x:.1f}%<br>Total VA: £%{y:,.0f}<extra></extra>",
    ))
    reliable = d[~d["low_sample_size"]]
    if len(reliable):
        fig.add_vline(x=reliable["va_pct"].median(), line_dash="dot", line_color=PALETTE["border_strong"])
        fig.add_hline(y=reliable["total_va_amount_gbp"].median(), line_dash="dot", line_color=PALETTE["border_strong"])

    fig.update_layout(
        xaxis=dict(title="VA% (margin)", ticksuffix="%"),
        yaxis=dict(title="Total VA, GBP-equivalent (£)", tickprefix="£", separatethousands=True),
        height=460,
    )
    return fig


def horizontal_bar_panel(df: pd.DataFrame, label_col: str, value_col: str,
                          value_fmt: str = "£%{x:,.0f}", bar_color=None,
                          highlight_worst: bool = False) -> go.Figure:
  
    d = df.copy()
    colors = bar_color or PALETTE["ink"]
    if highlight_worst and not isinstance(colors, str):
        pass
    elif highlight_worst:
        colors = [PALETTE["ink"]] * len(d)
        min_idx = d[value_col].idxmin()
        max_idx = d[value_col].idxmax()
        colors = [RISK["Lapsed / High Risk"] if i == min_idx else
                  (RISK["On Track"] if i == max_idx else PALETTE["ink"]) for i in d.index]

    fig = go.Figure(go.Bar(
        y=d[label_col][::-1], x=d[value_col][::-1], orientation="h",
        marker_color=colors[::-1] if isinstance(colors, list) else colors,
        hovertemplate=f"%{{y}}<br>{value_fmt}<extra></extra>",
    ))
    fig.update_layout(height=340, margin=dict(l=140))
    return fig


def churn_risk_scatter_chart(reorder_df: pd.DataFrame) -> go.Figure:
    
    d = reorder_df[reorder_df["risk_tier"] != "Insufficient History"].copy()
    PLOT_FLOOR = 0.5
    d["_plot_gap"] = d["median_gap_days"].clip(lower=PLOT_FLOOR)
    d["_plot_days_since"] = d["days_since_last_order"].clip(lower=PLOT_FLOOR)

    fig = go.Figure()
    for tier in ["On Track", "Due Soon", "Follow-Up Opportunity", "Lapsed / High Risk"]:
        sub = d[d["risk_tier"] == tier]
        if not len(sub):
            continue
        fig.add_trace(go.Scatter(
            x=sub["_plot_gap"], y=sub["_plot_days_since"],
            mode="markers", name=tier,
            marker=dict(size=9, color=RISK[tier], line=dict(width=1.2, color="#ffffff")),
            customdata=list(zip(sub["Customer Name"], sub["median_gap_days"], sub["days_since_last_order"])),
            hovertemplate="<b>%{customdata[0]}</b><br>Median gap: %{customdata[1]:.0f}d<br>"
                          "Days since: %{customdata[2]:.0f}d<extra></extra>",
        ))

    x_range = np.array([max(d["_plot_gap"].min(), PLOT_FLOOR), d["_plot_gap"].max() * 1.1])
    for mult, dash in [(1.0, "dot"), (1.5, "dash"), (3.0, "solid")]:
        fig.add_trace(go.Scatter(
            x=x_range, y=x_range * mult, mode="lines",
            line=dict(color=PALETTE["border_strong"], dash=dash, width=1),
            showlegend=False, hoverinfo="skip",
        ))

    d["_ratio"] = d["days_since_last_order"] / d["median_gap_days"]
    to_label = d.sort_values("_ratio", ascending=False).head(4)
    for _, row in to_label.iterrows():
        fig.add_annotation(
            x=row["_plot_gap"], y=row["_plot_days_since"], text=row["Customer Name"],
            showarrow=False, xshift=8, yshift=8, font=dict(family=FONT_UI, size=10, color=PALETTE["ink"]),
        )

    import math
    x_min, x_max = d["_plot_gap"].min(), d["_plot_gap"].max() * 1.1
    y_min = d["_plot_days_since"].min()
    y_max = max(d["_plot_days_since"].max(), x_max * 3.0)
    x_log_range = [math.log10(x_min) - 0.15, math.log10(x_max) + 0.15]
    y_log_range = [math.log10(y_min) - 0.15, math.log10(y_max) + 0.15]

    fig.update_xaxes(type="log", title="Customer's typical order gap, median days (log)", range=x_log_range)
    fig.update_yaxes(type="log", title="Days since last order (log)", range=y_log_range)
    fig.update_layout(height=460)
    return fig


def monthly_trend_chart(monthly_df: pd.DataFrame) -> go.Figure:
    d = monthly_df.sort_values("month_date").reset_index(drop=True)
    first_prov = d.index[d["is_provisional"]].min() if d["is_provisional"].any() else None

    fig = go.Figure()
    if first_prov is not None and first_prov > 0:
        solid = d.iloc[: first_prov + 1]
        dashed = d.iloc[first_prov:]
        fig.add_trace(go.Scatter(
            x=solid["month_date"], y=solid["total_va_amount_gbp"], mode="lines",
            line=dict(color=PALETTE["ink"], width=2.2), name="Complete",
            hovertemplate="%{x|%b %Y}<br>VA: £%{y:,.0f}<extra></extra>",
        ))
        fig.add_trace(go.Scatter(
            x=dashed["month_date"], y=dashed["total_va_amount_gbp"], mode="lines",
            line=dict(color=PALETTE["ink"], width=2.2, dash="dash"), name="Provisional",
            hovertemplate="%{x|%b %Y}<br>VA: £%{y:,.0f} (provisional)<extra></extra>",
        ))
        fig.add_vrect(
            x0=d.iloc[first_prov]["month_date"], x1=d["month_date"].max(),
            fillcolor=PALETTE["yellow"], opacity=0.35, line_width=0,
        )
    else:
        fig.add_trace(go.Scatter(
            x=d["month_date"], y=d["total_va_amount_gbp"], mode="lines",
            line=dict(color=PALETTE["ink"], width=2.2),
            hovertemplate="%{x|%b %Y}<br>VA: £%{y:,.0f}<extra></extra>",
        ))

    fig.update_layout(
        yaxis=dict(title="Total VA, GBP-equivalent (£)", tickprefix="£", separatethousands=True),
        height=380, showlegend=False,
    )
    return fig


def period_bar_chart(df: pd.DataFrame, x_col: str) -> go.Figure:
    
    fill, border = provisional_bar_colors(df["is_provisional"])
    fig = go.Figure(go.Bar(
        x=df[x_col].astype(str), y=df["total_va_amount_gbp"],
        marker=dict(color=fill, line=dict(color=border, width=1.5)),
        text=[f"£{v:,.0f}" for v in df["total_va_amount_gbp"]],
        textposition="outside", textfont=dict(family=FONT_MONO, size=10),
        hovertemplate="%{x}<br>VA: £%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        yaxis=dict(title="Total VA, GBP-equivalent (£)", tickprefix="£", separatethousands=True),
        height=380,
    )
    return fig


def seasonality_chart(season_df: pd.DataFrame) -> go.Figure:
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    d = season_df.copy()
    d["month_name"] = d["calendar_month"].apply(lambda m: month_names[m - 1])

    fig = go.Figure(go.Bar(
        x=d["month_name"], y=d["avg_va_amount_gbp"], marker_color=PALETTE["ink"],
        text=[f"n={n}" for n in d["n_years_observed"]],
        textposition="outside", textfont=dict(family=FONT_MONO, size=10, color=PALETTE["text_muted"]),
        hovertemplate="%{x}<br>Avg VA: £%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        yaxis=dict(title="Average VA, GBP-equivalent (£)", tickprefix="£", separatethousands=True),
        height=360,
    )
    return fig