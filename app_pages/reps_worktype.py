"""Reps & work type page -- rep quadrant + two work-type panels."""

import streamlit as st

from pipeline.theme import PALETTE, kpi_card
from pipeline.plotly_charts import rep_quadrant_chart, horizontal_bar_panel


def render():
    insights = st.session_state["insights"]
    rep = insights["rep"]
    work_type = insights["work_type"]

    top_rep = rep.sort_values("total_va_amount_gbp", ascending=False).iloc[0]
    st.markdown(
        f"One rep ({top_rep['Rep']}) carries {top_rep['share_of_total_va_pct']:.1f}% of the business "
        f"and several more hold meaningful numbers across only a handful of accounts each."
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            kpi_card("Top rep's share of VA", f"{top_rep['share_of_total_va_pct']:.1f}%",
                     top_rep["Rep"], "neutral"),
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(kpi_card("Reps with ≤3 customers", str(int((rep["n_customers"] <= 3).sum()))), unsafe_allow_html=True)
    with c3:
        st.markdown(kpi_card("Total reps", str(len(rep))), unsafe_allow_html=True)

    st.write("")
    with st.container(key="panel_rep_performance"):
        st.markdown("#### Sales rep performance")
        st.caption("Label shows customers managed, the whole point of this chart.")
        fig = rep_quadrant_chart(rep)
        st.plotly_chart(fig, config={"displayModeBar": False})

        display = rep.copy()
        display["Note"] = display.apply(
            lambda r: ("only " + str(r["n_customers"]) + " accounts" if r["n_customers"] <= 3
                        else ("low sample" if r["low_sample_size"] else "")), axis=1
        )
        st.dataframe(
            display[["rank_by_va", "Rep", "job_count", "n_customers", "total_va_amount_gbp",
                      "share_of_total_va_pct", "va_pct", "Note"]]
            .rename(columns={"rank_by_va": "#", "job_count": "Jobs", "n_customers": "Customers",
                              "total_va_amount_gbp": "VA", "share_of_total_va_pct": "Share", "va_pct": "VA %"}), hide_index=True,
            column_config={
                "VA": st.column_config.NumberColumn(format="£%d"),
                "Share": st.column_config.NumberColumn(format="%.1f%%"),
                "VA %": st.column_config.NumberColumn(format="%.1f%%"),
            },
        )

    st.write("")
    with st.container(key="panel_work_type"):
        st.markdown("#### Work Type - scale vs margin")
        st.caption("Separate scales: Litho is ~97% of all VA, so a shared axis would make the other three invisible.")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Total VA by Work Type**")
            fig1 = horizontal_bar_panel(work_type.sort_values("total_va_amount_gbp", ascending=False),
                                         "Work Type", "total_va_amount_gbp")
            st.plotly_chart(fig1, config={"displayModeBar": False})
        with col2:
            st.markdown("**VA % (margin) by Work Type**")
            fig2 = horizontal_bar_panel(work_type.sort_values("va_pct", ascending=False),
                                         "Work Type", "va_pct", highlight_worst=True)
            st.plotly_chart(fig2, config={"displayModeBar": False})