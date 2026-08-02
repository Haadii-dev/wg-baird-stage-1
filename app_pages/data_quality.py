"""Data quality page --Plus a cleaning report for the current run and a permanent decision log."""

import streamlit as st

from pipeline import config
from pipeline.theme import PALETTE
from pipeline.dedup import (
    load_merge_decisions, save_merge_decisions, record_merge, record_rejection,
)


def render():
    data = st.session_state["data"]
    undecided = st.session_state["undecided"]
    cache_key = st.session_state.get("source_label", "current")

    if undecided:
        st.markdown("#### The system will not guess where a human should decide")

        with st.container(key="panel_wizard"):
            st.markdown(
                f'<div class="wgb-review" style="display:flex;justify-content:space-between;'
                f'align-items:center"><div>Review each pair below — a decision here is remembered '
                f'automatically for every future data refresh.</div>'
                f'<div style="font-family:\'Roboto Mono\',monospace;font-size:12px">'
                f'1 OF {len(undecided)}</div></div>',
                unsafe_allow_html=True,
            )
            st.write("")

            with st.form("dq_wizard"):
                pending = []
                for i, cand in enumerate(undecided):
                    st.markdown(
                        f"**{cand['field']}**: \u201c{cand['value_a']}\u201d vs \u201c{cand['value_b']}\u201d "
                        f"— similarity {cand['similarity']:.0%}"
                    )
                    choice = st.radio(
                        "Are these the same thing?",
                        [f"Same thing — merge \u201c{cand['value_b']}\u201d into \u201c{cand['value_a']}\u201d", "Keep separate"],
                        key=f"dq_choice_{cache_key}_{i}", label_visibility="collapsed",
                    )
                    pending.append((cand, choice))
                    st.divider()

                submitted = st.form_submit_button("Save these decisions", type="primary")

            if submitted:
                decisions = load_merge_decisions(config.MERGE_DECISIONS_PATH)
                for cand, choice in pending:
                    if choice.startswith("Same thing"):
                        decisions = record_merge(decisions, cand["field"], cand["value_b"], cand["value_a"])
                    else:
                        decisions = record_rejection(decisions, cand["field"], cand["value_a"], cand["value_b"])
                save_merge_decisions(decisions, config.MERGE_DECISIONS_PATH)
                st.cache_data.clear()
                st.rerun()
    else:
        st.markdown("#### All categories decided and remembered for every future refresh")
        st.markdown(
            f'<div style="background:#f2f9f2;'
            f'border:1px solid {PALETTE["border"]};padding:16px 20px">'
            f'Nothing left to review, every category the system flagged has a human decision behind it.'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.write("")
    col1, col2 = st.columns(2)

    with col1:
        with st.container(key="panel_cleaning_report"):
            st.markdown("#### Cleaning report")
            closed_share = data["Is Closed"].mean() * 100
            st.markdown(
                f"- **Rows read:** {len(data):,}\n"
                f"- **Closed jobs:** {data['Is Closed'].sum():,} ({closed_share:.1f}%)\n"
                f"- **Dates coerced / validated:** SalesIn, SalesOut, Ship date\n"
                f"- **Negative-VA jobs flagged:** {int(data['Flag Negative VA'].sum()):,}\n"
                f"- **Negative Mup% jobs flagged:** {int(data['Flag Negative Mup'].sum()):,}\n"
                f"- **Merges applied this run:** {st.session_state.get('n_merge_decisions', 0)}\n"
                f"- **Pairs awaiting decision:** {len(undecided)}\n"
                f"- **Cleaned in:** {st.session_state.get('clean_elapsed', '—')}s"
            )

    with col2:
        with st.container(key="panel_decision_log"):
            st.markdown("#### Decision log")
            decisions = load_merge_decisions(config.MERGE_DECISIONS_PATH)
            rows = []
            for field, d in decisions.items():
                for variant, canonical in d.get("confirmed_merges", {}).items():
                    rows.append({"Field": field, "Pair": f"{variant} → {canonical}", "Decision": "Merged"})
                for pair in d.get("rejected_pairs", []):
                    rows.append({"Field": field, "Pair": f"{pair[0]} / {pair[1]}", "Decision": "Kept separate"})
            if rows:
                st.dataframe(rows, hide_index=True)
            else:
                st.caption("No decisions recorded yet.")