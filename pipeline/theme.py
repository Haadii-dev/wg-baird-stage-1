"""
W&G Baird Sales Analytics them layer.
"""

import base64
from pathlib import Path

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

PALETTE = {
    "ink": "#101010",
    "ink_soft": "rgba(16,16,16,0.72)",   
    "ink_secondary": "#1c1c1c",
    "yellow": "#ffec4f",
    "yellow_pressed": "#f2dd2d",
    "yellow_pale": "#fffce6",
    "yellow_pale_fill": "#fff7bf",       
    "yellow_rule": "#d9c62f",            
    "paper": "#f4f3f0",
    "surface": "#ffffff",
    "border": "#e3e1da",
    "border_strong": "#c9c7bf",
    "rule_light": "#f0eee7",
    "bar_track": "#eeece5",
    "text_secondary": "#6e6e68",
    "text_muted": "#9a9992",
    "text_on_ink": "#d8d6ce",
    "grey_bar": "#b4b2aa",               
}

RISK = {
    "Lapsed / High Risk": "#cc2b2b",
    "Follow-Up Opportunity": "#e5761f",
    "Due Soon": "#ffec4f",
    "On Track": "#2f7d32",
    "Insufficient History": "#cbc9c1",
}


RISK_TEXT = {
    "Lapsed / High Risk": "#ffffff",
    "Follow-Up Opportunity": "#ffffff",
    "Due Soon": "#101010",
    "On Track": "#ffffff",
    "Insufficient History": "#6e6e68",
}

FONT_UI = "Roboto, system-ui, sans-serif"
FONT_DISPLAY = "Arima, Roboto, serif"
FONT_MONO = "'Roboto Mono', monospace"

FONT_IMPORT = (
    "https://fonts.googleapis.com/css2"
    "?family=Arima:wght@400;500;600;700"
    "&family=Roboto:wght@300;400;500;700"
    "&family=Roboto+Mono:wght@400;500"
    "&display=swap"
)


def register_plotly_template(set_default: bool = True) -> None:
    """Register the 'wgbaird' Plotly template and make it the default."""
    axis = dict(
        showgrid=True,
        gridcolor=PALETTE["bar_track"],
        gridwidth=1,
        zeroline=False,
        linecolor=PALETTE["ink"],
        linewidth=1,
        ticks="outside",
        tickcolor=PALETTE["border_strong"],
        ticklen=4,
        tickfont=dict(family=FONT_MONO, size=11, color=PALETTE["text_muted"]),
        title=dict(font=dict(family=FONT_MONO, size=11, color=PALETTE["text_muted"])),
    )

    pio.templates["wgbaird"] = go.layout.Template(
        layout=dict(
            font=dict(family=FONT_UI, size=13, color=PALETTE["ink"]),
            paper_bgcolor=PALETTE["surface"],
            plot_bgcolor=PALETTE["surface"],
            colorway=[
                PALETTE["ink"],
                PALETTE["grey_bar"],
                RISK["On Track"],
                RISK["Follow-Up Opportunity"],
                RISK["Lapsed / High Risk"],
            ],
            title=dict(font=dict(family=FONT_DISPLAY, size=19, color=PALETTE["ink"]), x=0, xanchor="left"),
            margin=dict(l=64, r=24, t=16, b=48),
            xaxis=axis,
            yaxis=axis,
            legend=dict(
                orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                font=dict(family=FONT_MONO, size=11, color=PALETTE["text_secondary"]),
                bgcolor="rgba(0,0,0,0)", borderwidth=0,
            ),
            hoverlabel=dict(
                bgcolor=PALETTE["ink"], bordercolor=PALETTE["ink"],
                font=dict(family=FONT_MONO, size=12, color="#ffffff"),
            ),
            hovermode="closest",
            bargap=0.28,
            # No animation anywhere. This is an instrument, not a presentation.
            transition=dict(duration=0),
        )
    )

    if set_default:
        pio.templates.default = "wgbaird"


def bubble_marker(job_counts, low_sample_flags, size_ref: float = 2.2) -> dict:
   
    return dict(
        size=[max(9.0, (c ** 0.5) * size_ref) for c in job_counts],
        sizemode="diameter",
        color=[
            "rgba(0,0,0,0)" if low else PALETTE["ink_soft"]
            for low in low_sample_flags
        ],
        line=dict(
            width=1.6,
            color=[
                RISK["Lapsed / High Risk"] if low else "#ffffff"
                for low in low_sample_flags
            ],
        ),
    )


def provisional_bar_colors(is_provisional):
    
    fill = [PALETTE["yellow_pale_fill"] if p else PALETTE["ink"] for p in is_provisional]
    border = [PALETTE["yellow_rule"] if p else PALETTE["ink"] for p in is_provisional]
    return fill, border


def _b64(path: str) -> str:
    data = Path(path).read_bytes()
    suffix = Path(path).suffix.lower().lstrip(".")
    mime = "svg+xml" if suffix == "svg" else suffix
    return f"data:image/{mime};base64,{base64.b64encode(data).decode()}"


def _footer_html(logo_paths) -> str:
    if not logo_paths:
        return ""

    imgs = []
    widths = [132, 132, 118]
    for i, p in enumerate(logo_paths):
        try:
            src = _b64(p)
        except OSError:
            continue
        w = widths[i] if i < len(widths) else 132
        imgs.append(
            f'<img src="{src}" style="width:{w}px;height:36px;object-fit:contain" alt="">'
        )

    divider = '<span class="wgb-footer-div"></span>'
    logos = divider.join(imgs)

    return f"""
    <div class="wgb-footer">
      <div class="wgb-footer-note">Knowledge Transfer Partnership &middot; W&amp;G Baird
        &times; Queen's University Belfast</div>
      <div class="wgb-footer-logos">{logos}</div>
    </div>
    """


def apply_theme(logo_paths=None) -> None:
    
    p = PALETTE

    css = f"""
    <style>
    @import url('{FONT_IMPORT}');
    html, body, [class*="st-"], .stMarkdown, .stButton button {{
      font-family: {FONT_UI} !important;
    }}
    h1, h2, h3, h4 {{
      font-family: {FONT_DISPLAY} !important;
      font-weight: 600;
      letter-spacing: -0.01em;
      color: {p['ink']};
    }}
    h1 {{ font-size: 25px; }}
    h2 {{ font-size: 24px; line-height: 1.25; }}
    h3 {{ font-size: 20px; }}
    h4 {{ font-size: 18px; }}
    p, li {{ color: {p['text_secondary']}; line-height: 1.55; text-wrap: pretty; }}

    [data-testid="stDataFrame"] div, [data-testid="stTable"] td {{
      font-family: {FONT_MONO};
      font-variant-numeric: tabular-nums;
    }}

    /* KPI figures */
    [data-testid="stMetricValue"] {{
      font-family: {FONT_UI};
      font-weight: 700;
      font-size: 42px;
      letter-spacing: -0.03em;
      line-height: 1;
      font-variant-numeric: tabular-nums;
      color: {p['ink']};
    }}
    [data-testid="stMetricLabel"] {{
      font-family: {FONT_MONO};
      font-size: 10px;
      letter-spacing: 0.15em;
      text-transform: uppercase;
      color: {p['text_muted']};
    }}

    .stButton button, .stDownloadButton button, [data-testid="stMetric"],
    [data-baseweb="select"] > div, [data-baseweb="input"] > div,
    [data-testid="stDataFrame"], [data-testid="stExpander"],
    [data-testid="stFileUploaderDropzone"], .stAlert, [data-testid="stNotification"] {{
      border-radius: 0 !important;
    }}

    /* Cards  */
    [data-testid="stMetric"] {{
      background: {p['surface']};
      border: 1px solid {p['border']};
      border-top: 4px solid {p['ink']};
      padding: 16px 20px;
    }}
    /* Add class="wgb-risk" via st.markdown on the container to accent a
       risk KPI in red. */
    .wgb-risk [data-testid="stMetric"] {{ border-top-color: {RISK['Lapsed / High Risk']}; }}
    .wgb-risk [data-testid="stMetricValue"] {{ color: {RISK['Lapsed / High Risk']}; }}

    /* Buttons */
    .stButton button {{
      border: 1px solid {p['border_strong']} !important;
      background: {p['paper']} !important;
      color: {p['ink']} !important;
      font-weight: 400 !important;
      transition: none !important;
    }}
    .stButton button:hover {{ border-color: {p['ink']} !important; background: {p['paper']} !important; }}
    .stButton button[kind="primary"] {{
      background: {p['yellow']} !important;
      border: 1px solid {p['ink']} !important;
      color: {p['ink']} !important;
      font-weight: 500 !important;
    }}
    .stButton button[kind="primary"]:hover {{
      background: {p['ink']} !important;
      color: {p['yellow']} !important;
    }}

    /* Sidebar: black rail, yellow active marker*/
    [data-testid="stSidebar"] {{
      background: {p['ink']};
      border-right: 1px solid {p['ink']};
      width: 240px !important;
    }}
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
      align-items: stretch !important;
    }}
    [data-testid="stSidebar"] [data-testid="stElementContainer"] {{
      width: 100% !important;
    }}
    [data-testid="stSidebar"] .stButton {{
      width: 100% !important;
    }}
    [data-testid="stSidebar"] .stButton button {{
      background: transparent !important;
      border: none !important;
      border-left: 3px solid transparent !important;
      color: {p['text_on_ink']} !important;
      text-align: left !important;
      justify-content: flex-start !important;
      font-size: 14.5px !important;
      padding: 7px 20px !important;
      width: 100% !important;
      box-shadow: none !important;
    }}
    [data-testid="stSidebar"] .stButton button:hover {{
      background: {p['ink_secondary']} !important;
      color: #ffffff !important;
      border-left-color: transparent !important;
    }}
    [data-testid="stSidebar"] .stButton button span,
    [data-testid="stSidebar"] .stButton button [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] .stButton button p {{
      margin: 0 !important;
      padding: 0 !important;
      text-align: left !important;
      justify-content: flex-start !important;
      width: auto !important;
    }}
    [data-testid="stSidebar"] .stButton button > div {{
      justify-content: flex-start !important;
      width: 100% !important;
    }}
    [data-testid="stSidebar"] .stButton button[kind="primary"] {{
      background: {p['ink_secondary']} !important;
      border-left: 3px solid {p['yellow']} !important;
      color: #ffffff !important;
      font-weight: 500 !important;
    }}
    [data-testid="stSidebar"] .stButton button[kind="primary"]:hover {{
      background: {p['ink_secondary']} !important;
      color: #ffffff !important;
    }}

    [data-testid="stSidebar"] .stButton code {{
      background: {p['ink_secondary']} !important;
      color: {p['text_muted']} !important;
      border-radius: 9px !important;
      padding: 1px 7px !important;
      font-size: 10.5px !important;
      font-family: {FONT_MONO} !important;
    }}
    [data-testid="stSidebar"] .stButton .stMarkdownColoredBackground {{
      background: {RISK['Lapsed / High Risk']} !important;
      color: #ffffff !important;
      border-radius: 9px !important;
      padding: 1px 7px !important;
      font-size: 10.5px !important;
      font-weight: 600 !important;
      font-family: {FONT_MONO} !important;
    }}
    [data-testid="stSidebar"] label, [data-testid="stSidebar"] p {{
      color: {p['text_on_ink']};
    }}
    /* Mono uppercase group headings: st.sidebar.caption("BOARD VIEW") */
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
      font-family: {FONT_MONO};
      font-size: 9.5px;
      letter-spacing: 0.18em;
      text-transform: uppercase;
      color: {p['yellow']};
    }}

    /* black strip  */
    .wgb-provenance {{
      background: {p['ink']};
      color: {p['text_on_ink']};
      font-family: {FONT_MONO};
      font-size: 11px;
      letter-spacing: 0.02em;
      padding: 8px 34px;
      margin: 0 -34px 20px;
      display: flex;
      gap: 18px;
      flex-wrap: wrap;
    }}
    .wgb-provenance .live {{ color: {p['yellow']}; }}

    /* Review banner */
    .wgb-review {{
      background: {p['yellow_pale']};
      border: 1px solid {p['ink']};
      border-left: 6px solid {p['yellow']};
      padding: 16px 22px;
    }}

    /*  KTP footer  */
.wgb-footer {{
      position: fixed;
      left: 240px; right: 0; bottom: 0;
      height: 52px;
      background: {p['surface']};
      border-top: 2px solid {p['ink']};
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 32px;
      padding: 0 24px;
      z-index: 60;
    }}
    .wgb-footer-note {{
      font-family: {FONT_MONO};
      font-size: 9.5px;
      letter-spacing: 0.16em;
      text-transform: uppercase;
      color: {p['text_muted']};
      white-space: nowrap;
    }}
    .wgb-footer-logos {{ display: flex; align-items: center; gap: 18px; flex: none; }}
    .wgb-footer-div {{ width: 1px; height: 28px; background: {p['border']}; display: block; }}
    /* Keep the last row of content clear of the footer. */
    [data-testid="stMain"] .block-container {{ padding-bottom: 84px; padding-top: 8px; }}

    [data-testid="stHeader"] {{
      height: 40px !important;
      min-height: 40px !important;
      background: transparent !important;
      box-shadow: none !important;
    }}

    [data-testid="stSidebarCollapseButton"] {{
      position: absolute !important;
      top: 10px !important;
      right: 10px !important;
      z-index: 10 !important;
    }}
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
      gap: 4px !important;
    }}
    [data-testid="stSidebar"] img {{
      margin-top: 4px !important;
      max-width: 150px !important;
    }}
    [data-testid="stSidebarHeader"] {{
      height: 0 !important;
      min-height: 0 !important;
      padding: 0 !important;
    }}
    [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {{
      padding-top: 12px !important;
    }}

    [data-testid="stFileUploaderDropzone"] [data-testid="stIconMaterial"]::before {{
      content: "\\2191";
      font-size: 22px;
      font-family: {FONT_UI};
      color: {p['text_muted']};
    }}

    /*  sidebar toggle buttons */
    [data-testid="stSidebarCollapseButton"] button,
    [data-testid="stExpandSidebarButton"] {{
      background: {p['paper']} !important;
      border: 1px solid {p['border_strong']} !important;
      border-radius: 0 !important;
    }}
    [data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"],
    [data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] {{
      font-size: 0 !important;
    }}
    [data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"]::before {{
      content: "\\00ab";
      font-size: 18px;
      font-family: {FONT_UI};
      color: {p['ink']};
    }}
    [data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"]::before {{
      content: "\\00bb";
      font-size: 18px;
      font-family: {FONT_UI};
      color: {p['ink']};
    }}

    [data-testid="stIconMaterial"] {{
      font-size: 0 !important;
    }}
    [data-testid="stExpander"] [data-testid="stIconMaterial"]::before {{
      content: "\\25be";
      font-size: 13px;
      font-family: {FONT_UI};
      color: {p['text_muted']};
    }}

    [data-testid="stHeadingWithActionElements"] a {{
      display: none !important;
    }}

    [class*="st-key-link_"] button {{
      background: transparent !important;
      border: none !important;
      color: {p['yellow_pressed']} !important;
      text-decoration: underline !important;
      font-weight: 500 !important;
      padding: 2px 0 !important;
      box-shadow: none !important;
    }}
    [class*="st-key-link_"] button:hover {{
      background: transparent !important;
      color: {p['ink']} !important;
    }}

    [class*="st-key-panel_"] {{
      background: #ffffff !important;
      border: 1px solid {p['border']} !important;
      padding: 18px 20px !important;
      margin-bottom: 16px !important;
    }}

    /*  Table headers  */
    [data-testid="stDataFrame"] thead tr th {{
      background: {p['paper']} !important;
      border-bottom: 1px solid {p['ink']} !important;
      font-family: {FONT_MONO} !important;
      font-size: 9.5px !important;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: {p['text_muted']} !important;
    }}

    #MainMenu, header [data-testid="stStatusWidget"] {{ visibility: hidden; }}
    </style>
    """

    st.markdown(css, unsafe_allow_html=True)

    footer = _footer_html(logo_paths or [])
    if footer:
        st.markdown(footer, unsafe_allow_html=True)


# helpers

def kpi_card(label: str, value: str, delta: str | None = None, delta_tone: str = "neutral",
             accent: str | None = None) -> str:
    
    tone_colors = {"up": "#2e7d32", "down": "#c62828", "neutral": PALETTE["text_muted"]}
    accent_color = accent or PALETTE["ink"]
    delta_html = ""
    if delta:
        delta_html = (
            f'<div style="font-size:12.5px;color:{tone_colors.get(delta_tone, PALETTE["text_muted"])};'
            f'margin-top:5px">{delta}</div>'
        )
    return f"""
    <div style="background:#ffffff;border:1px solid {PALETTE['border']};border-top:4px solid {accent_color};
                padding:16px 18px;min-height:108px">
      <div style="font-family:{FONT_MONO};font-size:10px;letter-spacing:0.1em;
                  text-transform:uppercase;color:{PALETTE['text_muted']}">{label}</div>
      <div style="font-size:28px;font-weight:700;color:{PALETTE['ink']};margin-top:5px;
                  font-family:{FONT_MONO};font-variant-numeric:tabular-nums">{value}</div>
      {delta_html}
    </div>
    """


def inline_bar(label: str, value: str, share: str, pct: float, demoted: bool = False) -> str:
    
    fill = PALETTE["grey_bar"] if demoted else PALETTE["ink"]
    height = 14 if demoted else 20
    colour = PALETTE["text_secondary"] if demoted else PALETTE["ink"]
    return f"""
    <div style="display:grid;grid-template-columns:190px 1fr 92px 62px;
                align-items:center;gap:14px;margin-bottom:9px">
      <div style="font-size:13.5px;color:{colour};font-weight:{400 if demoted else 500}">{label}</div>
      <div style="height:{height}px;background:{PALETTE['bar_track']}">
        <div style="height:100%;background:{fill};width:{pct:.1f}%"></div>
      </div>
      <div style="font-family:{FONT_MONO};font-size:13px;color:{colour};
                  text-align:right;font-variant-numeric:tabular-nums">{value}</div>
      <div style="font-family:{FONT_MONO};font-size:12px;color:{PALETTE['text_muted']};
                  text-align:right">{share}</div>
    </div>
    """


def tier_chip(tier: str, text: str | None = None) -> str:
    bg = RISK.get(tier, PALETTE["border"])
    fg = RISK_TEXT.get(tier, PALETTE["ink"])
    return (
        f'<span style="font-family:{FONT_MONO};font-size:10.5px;padding:2px 7px;'
        f'background:{bg};color:{fg}">{text or tier}</span>'
    )


def summary_line(date_range: str, jobs: int, customers: int, subtitle: str) -> str:
    
    bold = f"font-family:{FONT_MONO};font-weight:700;color:{PALETTE['ink']}"
    return (
        f'<div style="font-size:14px;color:{PALETTE["text_secondary"]};margin:2px 0 10px;line-height:1.6">'
        f'<span style="{bold}">{date_range}</span>'
        f' &nbsp;·&nbsp; <span style="{bold}">{jobs:,}</span> jobs'
        f' &nbsp;·&nbsp; <span style="{bold}">{customers}</span> customers'
        f' &nbsp;·&nbsp; {subtitle}'
        f'</div>'
    )


def tier_ribbon(counts: dict) -> str:
    order = ["Lapsed / High Risk", "Follow-Up Opportunity", "Due Soon",
             "On Track", "Insufficient History"]
    segs = "".join(
        f'<div style="flex:{max(counts.get(t, 0), 0.001)};height:7px;background:{RISK[t]}"></div>'
        for t in order
    )
    return f'<div style="display:flex;gap:4px">{segs}</div>'