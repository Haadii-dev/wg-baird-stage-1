"""Customer value page -- full ranking, Pareto chart, currency toggle."""

import streamlit as st

from pipeline.theme import PALETTE, kpi_card
from pipeline.plotly_charts import customer_pareto_chart


def render():
    insights = st.session_state["insights"]
    full_ranking = insights["full_ranking"]
    concentration = insights["concentration"]

    st.markdown(
        "Value added, not sell price. Sell price is revenue that can partly just pass through to "
        "materials and purchases. Customers are grouped on **CustomerID alone**: a typo in a name or "
        "a reclassified region can never silently split one customer into two rows."
    )

    cur = st.radio("Currency view", ["Blended GBP", "Native currency"], horizontal=True, label_visibility="collapsed")

    loss_making_total = full_ranking["loss_making_jobs"].sum()
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(kpi_card("Top 5 share of VA", f"{concentration['top_5_share_pct']}%"), unsafe_allow_html=True)
    with c2:
        st.markdown(kpi_card("Customers for 80% of VA", f"{concentration['customers_for_80pct_va']} of {concentration['total_customers']}"), unsafe_allow_html=True)
    with c3:
        st.markdown(kpi_card("Loss-making jobs", f"{loss_making_total:,}"), unsafe_allow_html=True)
    with c4:
        st.markdown(kpi_card("Median tenure", f"{full_ranking['tenure_days'].median():.0f}d"), unsafe_allow_html=True)

    st.write("")
    with st.container(key="panel_pareto"):
        st.markdown("#### Pareto — bars are VA, the line is cumulative share")
        fig = customer_pareto_chart(full_ranking, top_n=15)
        st.plotly_chart(fig, config={"displayModeBar": False})

    st.write("")
    with st.container(key="panel_full_ranking"):
        st.markdown(f"#### Full customer ranking — click a column head to sort · {len(full_ranking)} rows")

        if cur == "Blended GBP":
            rank_col, va_col = "rank_blended", "total_va_amount_gbp"
        else:
            rank_col, va_col = "rank_native", "total_va_amount"

        display = full_ranking[[
            rank_col, "Customer Name", "Industry", "Currency", "job_count", va_col,
            "va_pct", "share_of_total_va_pct", "dominant_work_type",
        ]].rename(columns={
            rank_col: "#", "Customer Name": "Customer", "Currency": "Cur.",
            "job_count": "Jobs", va_col: "VA", "va_pct": "VA %",
            "share_of_total_va_pct": "Share", "dominant_work_type": "Dominant work type",
        }).sort_values("#")

        st.dataframe(
            display, hide_index=True,
            column_config={
                "VA": st.column_config.NumberColumn(format="£%d"),
                "VA %": st.column_config.NumberColumn(format="%.1f%%"),
                "Share": st.column_config.NumberColumn(format="%.1f%%"),
            },
        )

        inconsistent = full_ranking[
            full_ranking[["has_inconsistent_customer_name", "has_inconsistent_currency",
                           "has_inconsistent_region", "has_inconsistent_industry"]].any(axis=1)
        ]
        if len(inconsistent):
            st.caption(f"⚠️ {len(inconsistent)} customer(s) have an inconsistent attribute across their own "
                       f"order history (see Method & definitions) — flagged, not silently resolved.")