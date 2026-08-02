"""Industry & product page -- quadrant chart, industry table, product-type panels."""

import streamlit as st

from pipeline.plotly_charts import industry_quadrant_chart, horizontal_bar_panel


def render():
    insights = st.session_state["insights"]
    industry = insights["industry"]
    product_type = insights["product_type"]

    st.markdown(
        "Educational publishing is both the biggest sector by value and among the best-margin."
    )

    with st.container(key="panel_industry"):
        st.markdown("#### Profitability by industry")
        st.caption("Bubble size = job count. Hollow, dashed-red ring = small sample, treat with caution.")
        fig = industry_quadrant_chart(industry)
        st.plotly_chart(fig, config={"displayModeBar": False})

        display = industry.copy()
        display["Industry"] = display.apply(
            lambda r: f"{r['Industry']} ⚠️ low sample" if r["low_sample_size"] else r["Industry"], axis=1
        )
        st.dataframe(
            display[["rank_by_va", "Industry", "job_count", "n_customers", "total_va_amount_gbp",
                      "share_of_total_va_pct", "va_pct", "loss_making_job_share_pct"]]
            .rename(columns={"rank_by_va": "#", "job_count": "Jobs", "n_customers": "Cust.",
                              "total_va_amount_gbp": "VA", "share_of_total_va_pct": "Share",
                              "va_pct": "VA %", "loss_making_job_share_pct": "Loss-making %"}), hide_index=True,
            column_config={
                "VA": st.column_config.NumberColumn(format="£%d"),
                "Share": st.column_config.NumberColumn(format="%.1f%%"),
                "VA %": st.column_config.NumberColumn(format="%.1f%%"),
                "Loss-making %": st.column_config.NumberColumn(format="%.1f%%"),
            },
        )

    st.write("")
    with st.container(key="panel_product_type"):
        st.markdown("#### Product Type — where the money is vs where the margin leaks")
        st.caption("Two separate scales, stated explicitly: total VA (left) vs margin (right).")

        reliable = product_type[~product_type["low_sample_size"]]
        top_by_va = reliable.sort_values("total_va_amount_gbp", ascending=False).head(8)
        lowest_margin = reliable.sort_values("va_pct").head(8)

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Where the money is** — top 8 by VA")
            fig1 = horizontal_bar_panel(top_by_va, "Product Type", "total_va_amount_gbp")
            st.plotly_chart(fig1, config={"displayModeBar": False})
        with col2:
            st.markdown("**Where the margin leaks** — 8 lowest-margin reliable types")
            fig2 = horizontal_bar_panel(lowest_margin, "Product Type", "va_pct", highlight_worst=True)
            st.plotly_chart(fig2, config={"displayModeBar": False})

        with st.expander("Full Product Type table"):
            st.dataframe(product_type, hide_index=True)