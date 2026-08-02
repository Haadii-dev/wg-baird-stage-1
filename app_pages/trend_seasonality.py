"""Trend & seasonality page -- granularity toggle + always-visible seasonality panel."""

import streamlit as st

from pipeline.plotly_charts import monthly_trend_chart, period_bar_chart, seasonality_chart


def render():
    insights = st.session_state["insights"]

    st.markdown(
        "Growth is real, and the recent dip is an artefact of open jobs, not lost demand. Scope: "
        "all jobs at booking date (not closed-only), so an in-flight order still counts as real "
        "activity; a period is flagged provisional if fewer than 95% of its jobs are closed yet, "
        "or if it doesn't yet contain a full month/quarter/year of data."
    )

    with st.container(key="panel_trend"):
        gran = st.radio("Granularity", ["Monthly", "Quarterly", "Yearly"], horizontal=True, label_visibility="collapsed")

        if gran == "Monthly":
            fig = monthly_trend_chart(insights["monthly"])
            st.caption("Dashed tail over the shaded band = provisional.")
        elif gran == "Quarterly":
            fig = period_bar_chart(insights["quarterly"], "quarter_label")
            st.caption("Pale yellow fill with yellow border = provisional quarter.")
        else:
            fig = period_bar_chart(insights["yearly"], "year")
            st.caption("Pale yellow fill with yellow border = provisional (incomplete) year.")

        st.plotly_chart(fig, config={"displayModeBar": False})

    st.write("")
    with st.container(key="panel_seasonality"):
        st.markdown("#### Seasonality by calendar month")
        st.caption("Always shown regardless of the toggle above. 'n=' is the number of years averaged — uneven year coverage stays visible rather than implied.")
        fig2 = seasonality_chart(insights["season"])
        st.plotly_chart(fig2, config={"displayModeBar": False})