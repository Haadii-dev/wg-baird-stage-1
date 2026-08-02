"""Overview page"""

import streamlit as st

from pipeline.theme import PALETTE, RISK, inline_bar, tier_ribbon, kpi_card
from pipeline.plotly_charts import monthly_trend_chart


def _goto(page: str):
    st.session_state.page = page
    st.rerun()


def render():
    data = st.session_state["data"]
    insights = st.session_state["insights"]
    undecided = st.session_state["undecided"]

    # Review banner
    if undecided:
        plural = "y" if len(undecided) == 1 else "ies"
        st.markdown(
            f'<div class="wgb-review"><div style="display:flex;justify-content:space-between;'
            f'align-items:center;gap:16px">'
            f'<div><b>{len(undecided)} possible duplicate categor{plural}</b> before these figures are final'
            f'<div style="color:{PALETTE["text_secondary"]};font-size:13px;margin-top:2px">'
            f'The system found them, refused to guess, and will remember whatever you decide.</div></div>'
            f'</div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Review now →", key="ov_review_now"):
            _goto("Data quality")
        st.write("")

    # KPI cards
    full_ranking = insights["full_ranking"]
    churn_summary = insights["churn_summary"]
    kpis = insights["kpis"]
    yearly = insights["yearly"]

    total_va = full_ranking["total_va_amount_gbp"].sum()
    va_delta_str = ""
    va_delta_tone = "neutral"
    if len(yearly) >= 2:
        this_year, prior_year = yearly.iloc[-1], yearly.iloc[-2]
        if prior_year["total_va_amount_gbp"]:
            delta_pct = (this_year["total_va_amount_gbp"] - prior_year["total_va_amount_gbp"]) / prior_year["total_va_amount_gbp"] * 100
            va_delta_str = f"{delta_pct:+.1f}% vs prior year to date"
            va_delta_tone = "up" if delta_pct >= 0 else "down"

    lapsed_count = churn_summary["lapsed_high_risk"]
    lapsed_at_risk_value = insights["reorder"][
        insights["reorder"]["risk_tier"] == "Lapsed / High Risk"
    ]["predicted_next_order_va"].sum()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(kpi_card("Total value added", f"£{total_va:,.0f}", va_delta_str, va_delta_tone),
                     unsafe_allow_html=True)
    with c2:
        st.markdown(kpi_card("Lapsed / high risk", str(lapsed_count),
                              f"£{lapsed_at_risk_value:,.0f} of typical order value at risk", "down",
                              accent=RISK["Lapsed / High Risk"]),
                     unsafe_allow_html=True)
        if st.button("View churn detail →", key="link_ov_churn"):
            _goto("Reorder & churn")
    with c3:
        st.markdown(kpi_card("Repeat purchase rate", f"{kpis['repeat_purchase_rate_pct']:.0f}%",
                              f"{kpis['repeat_customers']} of {kpis['total_customers']} customers", "up"),
                     unsafe_allow_html=True)
    with c4:
        st.markdown(kpi_card("Avg order value", f"£{kpis['avg_order_value_gbp']:,.0f}",
                              f"{kpis['n_order_events']:,} order events", "neutral"),
                     unsafe_allow_html=True)

    st.write("")

    # concentration list + churn watchlist--
    left, right = st.columns([1.35, 1])

    with left:
        with st.container(key="panel_concentration"):
            top5 = full_ranking.head(5)
            top5_share = top5["share_of_total_va_pct"].sum()
            st.markdown(f"#### {len(top5)} customers are {top5_share:.1f}% of your profit")
            st.caption("Ranked by value added, not sell price.")

            rest = full_ranking.iloc[5:10]
            max_va = full_ranking["total_va_amount_gbp"].max()

            for _, row in top5.iterrows():
                st.markdown(
                    inline_bar(row["Customer Name"],
                               f"£{row['total_va_amount_gbp']:,.0f}", f"{row['share_of_total_va_pct']:.1f}%",
                               row["total_va_amount_gbp"] / max_va * 100),
                    unsafe_allow_html=True,
                )
            if len(rest):
                st.markdown(
                    f'<div style="border-top:1px dashed {PALETTE["border_strong"]};margin:8px 0 10px"></div>',
                    unsafe_allow_html=True,
                )
                for _, row in rest.iterrows():
                    st.markdown(
                        inline_bar(row["Customer Name"],
                                   f"£{row['total_va_amount_gbp']:,.0f}", f"{row['share_of_total_va_pct']:.1f}%",
                                   row["total_va_amount_gbp"] / max_va * 100, demoted=True),
                        unsafe_allow_html=True,
                    )
        if st.button("Full ranking →", key="link_ov_full_ranking"):
            _goto("Customer value")

    with right:
        with st.container(key="panel_churn_watchlist"):
            st.markdown("#### Overdue against their own cadence")
            st.caption("Highest typical order value first.")

            tier_counts = {
                "Lapsed / High Risk": churn_summary["lapsed_high_risk"],
                "Follow-Up Opportunity": churn_summary["follow_up_opportunity"],
                "Due Soon": churn_summary["due_soon"],
                "On Track": churn_summary["on_track"],
                "Insufficient History": churn_summary["insufficient_history"],
            }
            st.markdown(tier_ribbon(tier_counts), unsafe_allow_html=True)
            st.markdown(
                f'<div style="display:flex;gap:14px;font-family:\'Roboto Mono\',monospace;'
                f'font-size:10.5px;color:{PALETTE["text_muted"]};margin:6px 0 14px">'
                f'<span>■ {tier_counts["Lapsed / High Risk"]} lapsed</span>'
                f'<span>■ {tier_counts["Follow-Up Opportunity"]} follow-up</span>'
                f'<span>■ {tier_counts["Due Soon"]} due soon</span>'
                f'<span>■ {tier_counts["On Track"]} on track</span>'
                f'<span>■ {tier_counts["Insufficient History"]} no history</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

            flagged = insights["reorder"][
                insights["reorder"]["risk_tier"].isin(["Lapsed / High Risk", "Follow-Up Opportunity"])
            ].sort_values("predicted_next_order_va", ascending=False).head(5)

            for _, row in flagged.iterrows():
                ratio = row["days_since_last_order"] / row["median_gap_days"] if row["median_gap_days"] else 0
                st.markdown(
                    f'<div style="display:flex;justify-content:space-between;padding:7px 0;'
                    f'border-bottom:1px solid {PALETTE["rule_light"]}">'
                    f'<div><b style="font-size:13.5px">{row["Customer Name"]}</b>'
                    f'<div style="font-size:12px;color:{PALETTE["text_muted"]}">'
                    f'{row["days_since_last_order"]:.0f}d since order · normally {row["median_gap_days"]:.0f}d</div></div>'
                    f'<div style="text-align:right">'
                    f'<span style="font-family:\'Roboto Mono\',monospace;font-size:12px;'
                    f'background:{PALETTE["ink"] if row["risk_tier"]=="Lapsed / High Risk" else "#e5761f"};'
                    f'color:#fff;padding:2px 6px">{ratio:.1f}x</span>'
                    f'<div style="font-size:12px;color:{PALETTE["text_muted"]};margin-top:2px">'
                    f'est. £{row["predicted_next_order_va"]:,.0f}</div></div></div>',
                    unsafe_allow_html=True,
                )
        if st.button(f"All {churn_summary['lapsed_high_risk'] + churn_summary['follow_up_opportunity']} flagged customers →", key="link_ov_all_flagged"):
            _goto("Reorder & churn")

    st.write("")

    # Monthly VA trend
    with st.container(key="panel_monthly_trend"):
        st.markdown("#### Monthly value added")
        st.caption("Shaded tail is provisional, booked but not yet closed, so the dip is not a demand drop.")
        fig = monthly_trend_chart(insights["monthly"])
        st.plotly_chart(fig, config={"displayModeBar": False})
    if st.button("Quarterly, yearly & seasonality →", key="link_ov_trend"):
        _goto("Trend & seasonality")