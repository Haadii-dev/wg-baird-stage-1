"""
W&G Baird Sales Analytics dashboard
"""

import sys
import time
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from pipeline import config
from pipeline.clean import clean_data
from pipeline.dedup import detect_near_duplicates, filter_undecided, load_merge_decisions
from pipeline.theme import apply_theme, register_plotly_template, PALETTE, FONT_MONO, summary_line
from pipeline.insights import (
    customer_value_ranking, customer_concentration_summary,
    industry_profitability, product_type_profitability,
    customer_reorder_and_churn, churn_risk_summary, commercial_kpi_summary,
    monthly_trend, quarterly_trend, yearly_trend, seasonality_by_month,
    rep_performance, work_type_profitability,
)

st.set_page_config(page_title="W&G Baird Sales Analytics", layout="wide", initial_sidebar_state="expanded")
register_plotly_template()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOGO_PATHS = [
    str(PROJECT_ROOT / "assets" / "qub.png"),
    str(PROJECT_ROOT / "assets" / "innovate_uk.png"),
    str(PROJECT_ROOT / "assets" / "wgbaird.png"),
]
apply_theme(logo_paths=LOGO_PATHS)


# Data loading 
@st.cache_data(show_spinner="Loading and cleaning data...")
def load_and_clean(file_bytes_or_path, cache_key):
    return clean_data(file_bytes_or_path)


@st.cache_data(show_spinner=False)
def compute_all_insights(_data, cache_key):
    full_ranking = customer_value_ranking(_data, top_n=None)
    concentration = customer_concentration_summary(full_ranking)
    industry = industry_profitability(_data)
    product_type = product_type_profitability(_data)
    reorder = customer_reorder_and_churn(_data)
    churn_summary = churn_risk_summary(reorder)
    kpis = commercial_kpi_summary(_data, reorder)
    monthly = monthly_trend(_data)
    quarterly = quarterly_trend(monthly)
    yearly = yearly_trend(monthly)
    season = seasonality_by_month(monthly)
    rep = rep_performance(_data)
    work_type = work_type_profitability(_data)
    return {
        "full_ranking": full_ranking, "concentration": concentration,
        "industry": industry, "product_type": product_type,
        "reorder": reorder, "churn_summary": churn_summary, "kpis": kpis,
        "monthly": monthly, "quarterly": quarterly, "yearly": yearly,
        "season": season, "rep": rep, "work_type": work_type,
    }


def compute_undecided_candidates(data):
    """Same logic as the original dashboard's wizard gate, but this version
    only ever produces a NOTIFICATION (see Overview page) -- it never
    calls st.stop(). The dashboard always renders."""
    decisions = load_merge_decisions(config.MERGE_DECISIONS_PATH)
    found = []
    for field in config.DEDUP_FIELDS:
        candidates = detect_near_duplicates(data[field])
        candidates = filter_undecided(candidates, field, decisions)
        for _, row in candidates.iterrows():
            found.append({
                "field": field, "value_a": row["value_a"],
                "value_b": row["value_b"], "similarity": row["similarity"],
            })
    return found


# Sidebar: 
DATA_DIR = PROJECT_ROOT / "data"
SOURCE_OPTIONS = {
    "Sample data (as supplied)": DATA_DIR / "sample_data.xlsx",
    "Snapshot A — as of Dec 2025": DATA_DIR / "snapshot_a_dec2025.xlsx",
    "Snapshot B — full, as of May 2026": DATA_DIR / "snapshot_b_may2026.xlsx",
}

with st.sidebar:
    logo_path = PROJECT_ROOT / "assets" / "wgbaird_logo.png"
    if logo_path.exists():
        st.image(str(logo_path), width=140)
    else:
        st.markdown(
            f'<div style="border:1px solid {PALETTE["border_strong"]};padding:8px 14px;'
            f'display:inline-block;margin-bottom:8px"><span style="font-family:{FONT_MONO};'
            f'font-size:11px;color:{PALETTE["text_on_ink"]};letter-spacing:0.05em">W&amp;G BAIRD</span></div>',
            unsafe_allow_html=True,
        )

    st.caption("Sales analytics")
    nav_board = ["Overview", "Customer value", "Industry & product", "Reorder & churn",
                 "Trend & seasonality", "Reps & work type"]
    nav_system = ["Data quality", "Method & definitions"]

    if "page" not in st.session_state:
        st.session_state.page = "Overview"

    _prev_insights = st.session_state.get("insights")
    _prev_data = st.session_state.get("data")
    nav_labels = {label: label for label in nav_board + nav_system}
    if _prev_data is not None:
        nav_labels["Customer value"] = f"Customer value  `{_prev_data['CustomerID'].nunique()}`"
    if _prev_insights is not None:
        _flagged = _prev_insights["churn_summary"]["lapsed_high_risk"] + _prev_insights["churn_summary"]["follow_up_opportunity"]
        if _flagged > 0:
            nav_labels["Reorder & churn"] = f"Reorder & churn  :red-background[{_flagged}]"
    if st.session_state.get("undecided"):
        nav_labels["Data quality"] = "Data quality  🟡"

    for label in nav_board:
        is_active = st.session_state.page == label
        if st.button(nav_labels[label], key=f"nav_{label}",
                     type="primary" if is_active else "secondary"):
            st.session_state.page = label
            st.rerun()

    st.caption("THE SYSTEM")
    for label in nav_system:
        is_active = st.session_state.page == label
        if st.button(nav_labels[label], key=f"nav_{label}",
                     type="primary" if is_active else "secondary"):
            st.session_state.page = label
            st.rerun()


# Top bar
PAGE_TITLES = {
    "Overview": ("Overview", "what needs a decision today"),
    "Customer value": ("Customer value", "ranked by value added, not sell price"),
    "Industry & product": ("Industry & product", "where the business earns, and where margin leaks"),
    "Reorder & churn": ("Reorder & churn risk", "each customer judged against their own history"),
    "Trend & seasonality": ("Trend & seasonality", "monthly, quarterly, yearly"),
    "Reps & work type": ("Reps & work type", "concentration and margin by team and process"),
    "Data quality": ("Data quality", "the system will not guess where a human should decide"),
    "Method & definitions": ("Method & definitions", "scope, thresholds and limitations, stated plainly"),
}
title, subtitle = PAGE_TITLES.get(st.session_state.page, (st.session_state.page, ""))

top_l, top_r = st.columns([3, 1.1])
with top_l:
    st.markdown(f"## {title}")

with top_r:
    st.write("")
    source_choice = st.selectbox(
        "Data source", list(SOURCE_OPTIONS.keys()) + ["Upload my own file"],
        label_visibility="collapsed", key="source_select",
    )
    if source_choice == "Upload my own file":
        uploaded = st.file_uploader("Excel file, same schema", type=["xlsx"], label_visibility="collapsed")
        if uploaded is None:
            st.info("Upload a file to continue.")
            st.stop()
        data_source = uploaded
        cache_key = uploaded.name + str(uploaded.size)
        source_label = uploaded.name
    else:
        data_source = SOURCE_OPTIONS[source_choice]
        cache_key = str(data_source)
        source_label = source_choice


# Load + compute
_t0 = time.time()
data = load_and_clean(data_source, cache_key)
_clean_elapsed = time.time() - _t0
insights = compute_all_insights(data, cache_key)

decisions_all = load_merge_decisions(config.MERGE_DECISIONS_PATH)
n_merge_decisions = sum(
    len(v.get("confirmed_merges", {})) + len(v.get("rejected_pairs", []))
    for v in decisions_all.values()
)
undecided = compute_undecided_candidates(data)

st.session_state["data"] = data
st.session_state["insights"] = insights
st.session_state["undecided"] = undecided
st.session_state["source_label"] = source_label
st.session_state["clean_elapsed"] = round(_clean_elapsed, 2)
st.session_state["n_merge_decisions"] = n_merge_decisions


# Top bar, summary
date_min, date_max = data["SalesIn"].min().date(), data["SalesIn"].max().date()
date_range_str = f"{date_min} → {date_max}"

with top_l:
    st.markdown(
        summary_line(date_range_str, len(data), data["CustomerID"].nunique(), subtitle),
        unsafe_allow_html=True,
    )

# black notice strip
provisional_note = ""
if len(insights["monthly"]) and insights["monthly"]["is_provisional"].any():
    prov_months = insights["monthly"][insights["monthly"]["is_provisional"]]
    provisional_note = f"{prov_months['month_date'].min().strftime('%b')}–{prov_months['month_date'].max().strftime('%b %Y')} provisional"

st.markdown(
    f'<div class="wgb-provenance">'
    f'<span class="live">● live pipeline</span>'
    f'<span>{source_label}</span>'
    f'<span>cleaned in {st.session_state["clean_elapsed"]}s</span>'
    f'<span>{n_merge_decisions} merge decisions remembered</span>'
    f'<span>{provisional_note}</span>'
    f'<span>FX: blended GBP-equiv</span>'
    f'</div>',
    unsafe_allow_html=True,
)

st.divider()


# Router
from app_pages import (
    overview, customer_value, industry_product, reorder_churn,
    trend_seasonality, reps_worktype, data_quality, method_definitions,
)

PAGE_MODULES = {
    "Overview": overview,
    "Customer value": customer_value,
    "Industry & product": industry_product,
    "Reorder & churn": reorder_churn,
    "Trend & seasonality": trend_seasonality,
    "Reps & work type": reps_worktype,
    "Data quality": data_quality,
    "Method & definitions": method_definitions,
}
PAGE_MODULES[st.session_state.page].render()
