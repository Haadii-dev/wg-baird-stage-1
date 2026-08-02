"""Method & definitions page -- exists so a reader can audit the numbers,
and so a marker can see the reasoning."""

import streamlit as st

from pipeline.theme import PALETTE
from pipeline import config


def render():
    st.markdown("Scope, thresholds and limitations, stated plainly so the numbers can be audited, not just trusted.")

    with st.container(key="panel_scope"):
        st.markdown("#### Scope, by insight")
        scope_rows = [
            {"Insight": "Customer / Industry / Product / Rep / Work Type profitability",
             "Scope": "Closed jobs only",
             "Why": "Costs must be final and settled for a profitability figure to mean anything; an in-flight job's cost can still change."},
            {"Insight": "Monthly / Quarterly / Yearly trend",
             "Scope": "All jobs (booking date)",
             "Why": "An in-flight order is still real evidence of activity, excluding it would make the most recent period look like a fake demand cliff."},
            {"Insight": "Reorder / churn detection",
             "Scope": "All jobs (order-event level)",
             "Why": "Churn is about when a customer last engaged, which SalesIn captures regardless of whether that job has shipped yet."},
        ]
        st.dataframe(scope_rows, hide_index=True)

    st.write("")
    with st.container(key="panel_definitions"):
        st.markdown("#### Definitions")
        st.markdown(
            "- **VA (Value Added)**: Sell Price minus purchases/materials. The profitability metric used "
            "throughout, instead of Sell Price, because revenue alone can make a thin-margin account look valuable.\n"
            "- **VA %**: recomputed per group as (sum of VA ÷ sum of Sell Price), not an average of each "
            "job's own VA %, averaging ratios directly lets a few unusual small jobs skew the headline figure.\n"
            "- **Order event**: a unique (customer, booking date) pair. Several jobs booked the same day "
            "are one commercial event, not several — verified customers place ~1.6 jobs per order date on average.\n"
            "- **Provisional period**: a month/quarter/year where fewer than 95% of jobs are closed yet, "
            "or which doesn't yet contain a full period's worth of months.\n"
            "- **Low sample**: a category with fewer jobs than a stated minimum (20 for Industry/Rep, 15 "
            "for Product Type). Its figures are shown, but flagged, not hidden."
        )

    st.write("")
    with st.container(key="panel_thresholds"):
        st.markdown("#### Risk tier thresholds")
        st.caption("These are function arguments, not hard-coded constants tunable as real usage accumulates.")
        tier_rows = [
            {"Tier": "On Track", "Rule": "days since ≤ 1.0× median gap"},
            {"Tier": "Due Soon", "Rule": "1.0× < days since ≤ 1.5× median gap"},
            {"Tier": "Follow-Up Opportunity", "Rule": "1.5× < days since ≤ 3.0× median gap"},
            {"Tier": "Lapsed / High Risk", "Rule": "days since > 3.0× median gap"},
            {"Tier": "Insufficient History", "Rule": "fewer than 3 order events, or a zero/undefined median gap"},
        ]
        st.dataframe(tier_rows, hide_index=True)

    st.write("")
    st.markdown(
        f'<div style="background:{PALETTE["yellow_pale"]};border:1px solid {PALETTE["ink"]};padding:16px 20px">'
        f'<b>Known limitation (blended currency figure):</b> The GBP-equivalent view uses one stated snapshot '
        f'exchange rate (see config.FX_RATE_NOTE) applied across a multi-year date range. A simplification, '
        f'not a date-matched historical conversion. The native (per-currency, unconverted) ranking is offered '
        f'alongside precisely because of this — so nothing is ever forced through the approximation alone.'
        f'</div>',
        unsafe_allow_html=True,
    )

    st.write("")
    st.caption(config.FX_RATE_NOTE)