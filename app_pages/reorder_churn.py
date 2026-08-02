"""Reorder & churn page -- tier cards, log-log scatter, filterable flagged table."""

import streamlit as st

from pipeline.theme import PALETTE, RISK
from pipeline.plotly_charts import churn_risk_scatter_chart


def render():
    insights = st.session_state["insights"]
    reorder = insights["reorder"]
    cs = insights["churn_summary"]

    total_flagged = cs["lapsed_high_risk"] + cs["follow_up_opportunity"]
    st.markdown(f"#### {total_flagged} customers need a follow-up decision")
    st.markdown(
        "Each customer is judged against **their own** historical ordering cadence, not one fixed rule. "
        "A flat **\"90 days = churned\"** rule would falsely flag half the educational-publisher book, "
        "which plausibly orders on an academic-year cycle."
    )

    tiers = [
        ("Lapsed / High Risk", cs["lapsed_high_risk"]),
        ("Follow-Up Opportunity", cs["follow_up_opportunity"]),
        ("Due Soon", cs["due_soon"]),
        ("On Track", cs["on_track"]),
        ("Insufficient History", cs["insufficient_history"]),
    ]
    cols = st.columns(5)
    for col, (tier, count) in zip(cols, tiers):
        with col:
            st.markdown(
                f'<div style="background:#ffffff;border:1px solid {PALETTE["border"]};'
                f'border-top:4px solid {RISK[tier]};padding:14px 16px">'
                f'<div style="font-family:\'Roboto Mono\',monospace;font-size:10px;'
                f'letter-spacing:0.1em;text-transform:uppercase;color:{PALETTE["text_muted"]}">{tier}</div>'
                f'<div style="font-size:30px;font-weight:700;margin-top:4px">{count}</div></div>',
                unsafe_allow_html=True,
            )

    st.write("")
    with st.container(key="panel_churn_scatter"):
        st.markdown("#### Each customer vs their own history")
        st.caption("Diagonal lines mark the 1.0x / 1.5x / 3.0x thresholds. Above the line = overdue relative to that customer's normal cadence.")
        fig = churn_risk_scatter_chart(reorder)
        chart_key = f"churn_scatter_{len(reorder)}_{reorder['days_since_last_order'].sum():.0f}"
        st.plotly_chart(fig, config={"displayModeBar": False}, key=chart_key)

    st.write("")
    with st.container(key="panel_flagged_table"):
        st.markdown("#### Flagged customers")
        filter_choice = st.radio(
            "Filter", ["All flagged", "Lapsed only", "Follow-up only"],
            horizontal=True, label_visibility="collapsed",
        )
        flagged = reorder[reorder["risk_tier"].isin(["Lapsed / High Risk", "Follow-Up Opportunity"])]
        if filter_choice == "Lapsed only":
            flagged = flagged[flagged["risk_tier"] == "Lapsed / High Risk"]
        elif filter_choice == "Follow-up only":
            flagged = flagged[flagged["risk_tier"] == "Follow-Up Opportunity"]

        st.dataframe(
            flagged[["Customer Name", "Industry", "order_event_count", "days_since_last_order",
                      "median_gap_days", "predicted_next_order_date", "predicted_next_order_va", "risk_tier"]]
            .rename(columns={"Customer Name": "Customer", "order_event_count": "Orders",
                              "days_since_last_order": "Days since", "median_gap_days": "Cadence",
                              "predicted_next_order_date": "Next order est.", "predicted_next_order_va": "Est. value",
                              "risk_tier": "Tier"}), hide_index=True,
            column_config={"Est. value": st.column_config.NumberColumn(format="£%d")},
        )
        insufficient = reorder[reorder["risk_tier"] == "Insufficient History"]
        st.caption(f"Showing {len(flagged)} flagged customers · {len(insufficient)} customers have insufficient order history to judge yet.")