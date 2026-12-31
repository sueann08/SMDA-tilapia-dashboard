"""
Tilapia Aquaculture Community — Social Network & Malay NLP Insights Platform
Universiti Utara Malaysia (UUM) | Service Learning Malaysia – University for Society (SULAM)
Strict Swiss International Style Edition (DESIGN.md)
  - Pure white canvas (#FFFFFF), black ink (#000000), body (#3F3F46), muted (#71717A)
  - Structural rules (#000000 2px, #E4E4E7 1px), single Swiss Cobalt accent (#004E89)
  - Official UUM & SULAM institutional branding, public-friendly bilingual (BM/EN) wording, +12% readability scale
  - All 20 ForceAtlas2 Gephi graphs, Community Spotlight, Reusable CSV Analyzer, & Plain-Language User Manual
"""
import base64
import html
import io
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from engine import (
    THEME_PATTERNS,
    validate_uploaded_df,
    run_nlp_pipeline,
    run_sna_pipeline,
    extract_top_hashtags,
    build_plotly_network,
)

st.set_page_config(
    page_title="Wawasan Rangkaian Komuniti Tilapia / Tilapia Community Network Insights — UUM SULAM",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Session State Initialization & Bilingual Helpers ---
st.session_state.setdefault("lang", "BM")
st.session_state.setdefault("operating_mode", "dashboard")
st.session_state.setdefault("active_main_tab_idx", 0)
st.session_state.setdefault("active_upload_tab_idx", 0)
st.session_state.setdefault("demo_loaded", False)


def t(bm_text: str, en_text: str) -> str:
    """Return Bahasa Melayu or English string based on active session language."""
    return bm_text if st.session_state.get("lang", "BM") == "BM" else en_text


def tl(lang_code: str, bm_text: str, en_text: str) -> str:
    """Pure language selector for widget format_func closures."""
    return bm_text if lang_code == "BM" else en_text


def get_main_tab_labels(lang: str) -> list[str]:
    if lang == "BM":
        return [
            "01 / RINGKASAN & TREN (Q1–Q4)",
            "02 / PETA RANGKAIAN (FORCEATLAS2)",
            "03 / PEMPENGARUH & PENGHUBUNG",
            "04 / TOPIK, CABARAN & MAKANAN",
            "05 / IMPAK KOMUNITI & SOROTAN",
            "06 / PANDUAN PENGGUNA",
        ]
    return [
        "01 / OVERVIEW & TRENDS (Q1–Q4)",
        "02 / NETWORK MAPS (FORCEATLAS2)",
        "03 / KEY INFLUENCERS & BRIDGES",
        "04 / TOPICS, CHALLENGES & FEED",
        "05 / COMMUNITY IMPACT & SPOTLIGHT",
        "06 / USER MANUAL",
    ]


def get_upload_tab_labels(lang: str) -> list[str]:
    if lang == "BM":
        return [
            "01 / RANGKAIAN INTERAKTIF & CbC",
            "02 / TOPIK, TEKANAN & TANDA PAGAR",
            "03 / MUAT TURUN KEPUTUSAN",
        ]
    return [
        "01 / INTERACTIVE NETWORK & CbC",
        "02 / TOPICS, DISTRESS & HASHTAGS",
        "03 / DOWNLOAD RESULTS",
    ]


def _on_main_tab_change():
    cur = st.session_state.get("main_tabs")
    for labels in (get_main_tab_labels("BM"), get_main_tab_labels("EN")):
        if cur in labels:
            st.session_state["active_main_tab_idx"] = labels.index(cur)
            break


def _on_upload_tab_change():
    cur = st.session_state.get("upload_tabs")
    for labels in (get_upload_tab_labels("BM"), get_upload_tab_labels("EN")):
        if cur in labels:
            st.session_state["active_upload_tab_idx"] = labels.index(cur)
            break


def _on_lang_change():
    new_lang = st.session_state.get("lang", "BM")
    main_labels = get_main_tab_labels(new_lang)
    idx_main = min(max(0, int(st.session_state.get("active_main_tab_idx", 0))), len(main_labels) - 1)
    if "main_tabs" in st.session_state:
        st.session_state["main_tabs"] = main_labels[idx_main]

    upload_labels = get_upload_tab_labels(new_lang)
    idx_up = min(max(0, int(st.session_state.get("active_upload_tab_idx", 0))), len(upload_labels) - 1)
    if "upload_tabs" in st.session_state:
        st.session_state["upload_tabs"] = upload_labels[idx_up]

    # Re-assign keys using language-dependent format_func so Streamlit 1.69 pushes translated wire values
    for _k in (
        "operating_mode",
        "easy_role",
        "atlas_network",
        "atlas_view_mode",
        "tab3_net",
        "tab3_metric",
        "tab3_op_role",
        "mode_b_size_by",
        "map_col_role",
        "map_col_plat",
        "map_col_qtr",
    ):
        if _k in st.session_state:
            st.session_state[_k] = st.session_state[_k]


# --- Strict Swiss International Style CSS (DESIGN.md) with +12% Readability Scale ---
st.html(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root {
        --bg: #FFFFFF;
        --ink: #000000;
        --ink-body: #3F3F46;
        --ink-muted: #71717A;
        --rule-primary: #000000;
        --rule-subtle: #E4E4E7;
        --accent: #004E89;
        --radius: 6px;
    }

    *, *::before, *::after {
        box-shadow: none !important;
        background-image: none !important;
        transition: none !important;
        animation: none !important;
    }

    *:focus-visible {
        outline: 2px solid #004E89 !important;
        outline-offset: 2px !important;
    }

    html, body, [class*="css"], .stApp {
        font-family: 'Helvetica Neue', 'Inter', Helvetica, Arial, sans-serif !important;
        background-color: #FFFFFF !important;
        color: #000000 !important;
        font-size: 15.7px;
    }

    /* Native Markdown, Bullets, Tables & Controls (+12% Readability) */
    .stMarkdown, .stMarkdown p, .stMarkdown li,
    div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stMarkdownContainer"] li {
        font-size: 15.7px !important;
        line-height: 1.62 !important;
        color: #3F3F46;
    }
    .stMarkdown table, .stMarkdown th, .stMarkdown td,
    div[data-testid="stMarkdownContainer"] table {
        font-size: 14.6px !important;
        line-height: 1.5 !important;
    }
    div[role="radiogroup"] label p,
    div[data-baseweb="select"],
    div[data-baseweb="input"] input,
    div[data-testid="stSegmentedControl"] button {
        font-size: 15px !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] div[role="radiogroup"] label p {
        font-size: 14.6px !important;
        line-height: 1.5 !important;
    }

    /* Chrome Cleanup */
    #MainMenu, footer, [data-testid="stDecoration"] {
        display: none !important;
    }
    header[data-testid="stHeader"] {
        background-color: #FFFFFF !important;
        border-bottom: 1px solid #E4E4E7 !important;
    }

    /* Main Container */
    .block-container {
        padding-left: 2.5rem !important;
        padding-right: 2.5rem !important;
        max-width: 1400px !important;
    }

    /* Sidebar — Pure White Canvas with Thick 2px Structural Rule */
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF !important;
        border-right: 2px solid #000000 !important;
    }
    section[data-testid="stSidebar"] > div {
        padding-left: 1.25rem !important;
        padding-right: 1.25rem !important;
    }
    .sb-logos {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 12px;
        padding-bottom: 12px;
        border-bottom: 1px solid #E4E4E7;
    }
    .sb-logos img.logo-uum-sb {
        height: 30px;
        width: auto;
        display: block;
    }
    .sb-logos img.logo-sulam-sb {
        height: 36px;
        width: auto;
        display: block;
    }
    .sb-logo-sep {
        width: 1px;
        height: 28px;
        background: #E4E4E7;
    }
    .sb-brand {
        font-size: 19px;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #000000;
        line-height: 1.2;
        text-align: left;
        margin: 4px 0 0 0;
    }
    .sb-spec {
        font-size: 14px;
        line-height: 1.65;
        color: #3F3F46;
        text-align: left;
        font-variant-numeric: tabular-nums;
    }
    .sb-spec strong {
        color: #000000;
        font-weight: 700;
    }
    .sb-spec-head {
        font-size: 11.2px;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: #71717A;
        margin: 16px 0 6px 0;
        padding-bottom: 4px;
        border-bottom: 1px solid #E4E4E7;
        text-align: left;
    }

    /* Institutional Top Brand Lockup */
    .swiss-brand-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 20px;
        padding-bottom: 16px;
        margin-bottom: 20px;
        border-bottom: 1px solid #E4E4E7;
        flex-wrap: wrap;
    }
    .swiss-brand-logos {
        display: flex;
        align-items: center;
        gap: 18px;
    }
    .swiss-brand-logos img.logo-uum-hdr {
        height: 46px;
        width: auto;
        display: block;
    }
    .swiss-brand-logos img.logo-sulam-hdr {
        height: 54px;
        width: auto;
        display: block;
    }
    .swiss-brand-sep {
        width: 1px;
        height: 42px;
        background-color: #D4D4D8;
    }
    .swiss-brand-tag {
        font-size: 11.8px;
        font-weight: 700;
        letter-spacing: 0.11em;
        text-transform: uppercase;
        color: #71717A;
        text-align: left;
        line-height: 1.48;
    }
    .swiss-brand-tag strong {
        color: #000000;
    }

    /* Strict 12-Column Swiss Masthead */
    .swiss-grid-12 {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        column-gap: 24px;
        row-gap: 16px;
        align-items: start;
        text-align: left;
        margin-bottom: 20px;
    }
    .swiss-col-8 {
        grid-column: span 8;
        text-align: left;
    }
    .swiss-col-4 {
        grid-column: span 4;
        border-left: 1px solid #E4E4E7;
        padding-left: 20px;
        text-align: left;
    }
    .swiss-kicker {
        font-size: 12.3px;
        font-weight: 700;
        letter-spacing: 0.13em;
        text-transform: uppercase;
        color: #004E89;
        margin-bottom: 10px;
        text-align: left;
    }
    .swiss-h1 {
        font-size: clamp(38px, 4.1vw, 56px);
        font-weight: 800;
        line-height: 1.04;
        letter-spacing: -0.03em;
        color: #000000;
        margin: 0 0 14px 0;
        text-align: left;
    }
    .swiss-lead {
        font-size: 15.7px;
        line-height: 1.62;
        color: #3F3F46;
        max-width: 780px;
        margin: 0;
        text-align: left;
    }
    .swiss-meta-row {
        display: grid;
        grid-template-columns: 118px minmax(0, 1fr);
        column-gap: 12px;
        padding: 8px 0;
        border-bottom: 1px solid #E4E4E7;
        font-size: 13.5px;
        text-align: left;
        align-items: baseline;
    }
    .swiss-meta-row:first-child {
        border-top: 2px solid #000000;
    }
    .swiss-meta-k {
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        color: #71717A;
        font-size: 11.2px;
        text-align: left;
    }
    .swiss-meta-v {
        font-weight: 600;
        color: #000000;
        text-align: left;
        font-variant-numeric: tabular-nums;
    }

    /* Structural Rules */
    .rule-thick {
        border: none;
        border-top: 2px solid #000000;
        margin: 0 0 24px 0;
    }
    .rule-thin {
        border: none;
        border-top: 1px solid #E4E4E7;
        margin: 18px 0;
    }

    /* Section Designations */
    .sec-head {
        display: grid;
        grid-template-columns: auto minmax(0, 1fr);
        column-gap: 20px;
        align-items: baseline;
        border-top: 2px solid #000000;
        padding-top: 16px;
        margin: 34px 0 16px 0;
        text-align: left;
    }
    .sec-num {
        font-size: clamp(40px, 3.8vw, 54px);
        font-weight: 800;
        line-height: 0.92;
        color: #004E89;
        font-variant-numeric: tabular-nums;
        letter-spacing: -0.03em;
    }
    .sec-title {
        font-size: 20.2px;
        font-weight: 700;
        letter-spacing: 0.02em;
        color: #000000;
        text-transform: uppercase;
        line-height: 1.24;
        text-align: left;
    }

    /* Plain-Language Reader Explanation Strip */
    .swiss-explain {
        font-size: 14.6px;
        line-height: 1.6;
        color: #3F3F46;
        margin: 0 0 14px 0;
        text-align: left;
        max-width: 920px;
    }
    .swiss-explain strong {
        color: #000000;
    }

    /* Metric Glossary Grid */
    .swiss-glossary {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 16px;
        margin: 6px 0 8px 0;
    }
    .swiss-gloss-item {
        grid-column: span 4;
        border-top: 1px solid #000000;
        padding-top: 10px;
        text-align: left;
    }
    .swiss-gloss-term {
        font-size: 12.3px;
        font-weight: 800;
        letter-spacing: 0.07em;
        text-transform: uppercase;
        color: #004E89;
        margin-bottom: 5px;
    }
    .swiss-gloss-def {
        font-size: 14px;
        line-height: 1.55;
        color: #3F3F46;
    }

    /* Strict 12-Column KPI Strip */
    .swiss-kpi-grid-12 {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 16px;
        margin-bottom: 20px;
    }
    .swiss-kpi {
        grid-column: span 3;
        background: #FFFFFF;
        border: 1px solid #E4E4E7;
        border-top: 2px solid #000000;
        border-radius: 6px !important;
        padding: 16px 18px;
        text-align: left;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .swiss-kpi.accent {
        border-top: 2px solid #004E89;
    }
    .swiss-kpi-code {
        font-size: 11.2px;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #71717A;
        margin-bottom: 10px;
        text-align: left;
    }
    .swiss-kpi-num {
        font-size: clamp(26px, 2.3vw, 35px);
        font-weight: 800;
        line-height: 1.05;
        letter-spacing: -0.025em;
        color: #000000;
        font-variant-numeric: tabular-nums;
        text-align: left;
        overflow-wrap: break-word;
    }
    .swiss-kpi.accent .swiss-kpi-num {
        color: #004E89;
    }
    .swiss-kpi-sub {
        font-size: 13.5px;
        color: #71717A;
        margin-top: 10px;
        line-height: 1.45;
        font-variant-numeric: tabular-nums;
        text-align: left;
    }

    /* Editorial Note Block */
    .swiss-note {
        background: #FFFFFF;
        border: 1px solid #E4E4E7;
        border-left: 3px solid #004E89;
        border-radius: 6px !important;
        padding: 16px 20px;
        margin: 14px 0 22px 0;
        text-align: left;
        font-size: 15.7px;
        line-height: 1.62;
        color: #3F3F46;
    }
    .swiss-note strong {
        color: #000000;
        font-weight: 700;
    }
    .swiss-caption {
        font-size: 14.6px;
        color: #71717A;
        line-height: 1.58;
        margin: 10px 0 16px 0;
        text-align: left;
        font-variant-numeric: tabular-nums;
    }
    .swiss-caption strong {
        color: #000000;
    }
    .swiss-table-label {
        font-size: 12.3px;
        font-weight: 700;
        letter-spacing: 0.09em;
        text-transform: uppercase;
        color: #000000;
        border-bottom: 1px solid #000000;
        padding-bottom: 6px;
        margin: 14px 0 10px 0;
        text-align: left;
    }
    .swiss-chart-title {
        font-size: 12.9px;
        font-weight: 700;
        letter-spacing: 0.07em;
        text-transform: uppercase;
        color: #000000;
        border-top: 1px solid #000000;
        padding-top: 10px;
        margin: 12px 0 4px 0;
        text-align: left;
        line-height: 1.38;
    }
    .swiss-chart-sub {
        font-size: 13.5px;
        color: #71717A;
        margin: 0 0 8px 0;
        text-align: left;
        line-height: 1.48;
    }

    /* Community Benefit Cards */
    .swiss-benefit-grid {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 16px;
        margin: 14px 0 24px 0;
    }
    .swiss-benefit-card {
        grid-column: span 6;
        background: #FFFFFF;
        border: 1px solid #E4E4E7;
        border-top: 3px solid #000000;
        border-radius: 6px !important;
        padding: 18px 20px;
        text-align: left;
    }
    .swiss-benefit-card.accent {
        border-top: 3px solid #004E89;
    }
    .swiss-benefit-num {
        font-size: 11.2px;
        font-weight: 800;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #004E89;
        margin-bottom: 6px;
    }
    .swiss-benefit-title {
        font-size: 16.8px;
        font-weight: 700;
        color: #000000;
        margin-bottom: 8px;
        line-height: 1.32;
    }
    .swiss-benefit-body {
        font-size: 14.6px;
        line-height: 1.6;
        color: #3F3F46;
        margin: 0;
    }
    .swiss-benefit-meta {
        font-size: 12.9px;
        color: #71717A;
        margin-top: 10px;
        padding-top: 8px;
        border-top: 1px solid #E4E4E7;
        line-height: 1.48;
    }

    /* User Manual Step & Tip Cards (Strict Swiss Grid, +12% Readability) */
    .manual-step-grid {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 16px;
        margin: 12px 0 24px 0;
    }
    .manual-step-card {
        grid-column: span 6;
        background: #FFFFFF;
        border: 1px solid #E4E4E7;
        border-top: 2px solid #000000;
        border-radius: 6px !important;
        padding: 18px 20px;
        text-align: left;
    }
    .manual-step-card.accent {
        border-top: 2px solid #004E89;
    }
    .manual-step-num {
        font-size: 11.2px;
        font-weight: 800;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #004E89;
        margin-bottom: 6px;
    }
    .manual-step-title {
        font-size: 16.8px;
        font-weight: 700;
        color: #000000;
        margin-bottom: 8px;
        line-height: 1.32;
    }
    .manual-step-body {
        font-size: 15.7px;
        line-height: 1.62;
        color: #3F3F46;
        margin: 0;
    }
    .manual-list {
        margin: 8px 0 0 18px;
        padding: 0;
        font-size: 15.7px;
        line-height: 1.62;
        color: #3F3F46;
    }
    .manual-list li {
        margin-bottom: 6px;
    }

    /* Gephi Plate Frame */
    .gephi-plate {
        background: #FFFFFF;
        border: 1px solid #E4E4E7;
        border-top: 2px solid #000000;
        border-radius: 6px !important;
        padding: 12px 16px 10px 16px;
        margin-bottom: 10px;
        text-align: left;
    }
    .gephi-tag {
        font-size: 11.2px;
        font-weight: 800;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #004E89;
        font-variant-numeric: tabular-nums;
    }
    .gephi-title {
        font-size: 16.8px;
        font-weight: 700;
        color: #000000;
        margin: 3px 0 4px 0;
        line-height: 1.3;
    }
    .gephi-meta {
        font-size: 13.5px;
        color: #71717A;
        line-height: 1.45;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 22px;
        border-bottom: 2px solid #000000;
        padding-bottom: 0px;
        overflow-x: auto;
        flex-wrap: nowrap;
    }
    .stTabs [data-baseweb="tab"] {
        font-size: 12.9px !important;
        font-weight: 700 !important;
        letter-spacing: 0.08em !important;
        text-transform: uppercase !important;
        color: #71717A !important;
        padding: 12px 0px !important;
        background: transparent !important;
        white-space: nowrap !important;
    }
    .stTabs [aria-selected="true"] {
        color: #004E89 !important;
        border-bottom: 3px solid #004E89 !important;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        background-color: #004E89 !important;
        height: 3px !important;
    }
    .stTabs [data-baseweb="tab-panel"] {
        padding-top: 24px !important;
    }

    /* Controls */
    .stButton > button,
    .stDownloadButton > button {
        border-radius: 6px !important;
        border: 1px solid #000000 !important;
        background-color: #FFFFFF !important;
        color: #000000 !important;
        font-size: 12.3px !important;
        font-weight: 700 !important;
        letter-spacing: 0.07em !important;
        text-transform: uppercase !important;
        padding: 0.65rem 1rem !important;
    }
    .stButton > button:hover,
    .stDownloadButton > button:hover {
        border-color: #004E89 !important;
        color: #004E89 !important;
        background-color: #FFFFFF !important;
    }
    .stButton > button[kind="primary"] {
        background-color: #004E89 !important;
        border-color: #004E89 !important;
        color: #FFFFFF !important;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #000000 !important;
        border-color: #000000 !important;
        color: #FFFFFF !important;
    }

    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div,
    section[data-testid="stFileUploaderDropzone"],
    div[data-testid="stExpander"] {
        border-radius: 6px !important;
        border-color: #E4E4E7 !important;
        background-color: #FFFFFF !important;
    }
    div[data-testid="stExpander"] summary,
    div[data-testid="stExpander"] summary p {
        font-size: 12.9px !important;
        font-weight: 700 !important;
        letter-spacing: 0.07em !important;
        text-transform: uppercase !important;
        color: #000000 !important;
    }
    .stSelectbox label, .stSlider label, .stRadio label, .stMultiSelect label,
    .stTextInput label, .stFileUploader label, div[data-testid="stWidgetLabel"],
    div[data-testid="stWidgetLabel"] p {
        font-size: 11.8px !important;
        font-weight: 700 !important;
        letter-spacing: 0.09em !important;
        text-transform: uppercase !important;
        color: #71717A !important;
    }

    div[data-testid="stDataFrame"], table {
        font-variant-numeric: tabular-nums !important;
    }
    div[data-testid="stDataFrame"] {
        border: 1px solid #E4E4E7 !important;
        border-radius: 6px !important;
        margin-bottom: 16px !important;
        --gdg-base-font-style: 14.6px 'Helvetica Neue', 'Inter', Helvetica, Arial, sans-serif;
        --gdg-header-font-style: 700 14px 'Helvetica Neue', 'Inter', Helvetica, Arial, sans-serif;
    }

    /* Operational Alert & Easy Mode Cards (Strict Swiss Style) */
    .alert-card-grid {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 16px;
        margin: 14px 0 22px 0;
    }
    .alert-card {
        grid-column: span 4;
        background: #FFFFFF;
        border: 1px solid #E4E4E7;
        border-top: 3px solid #004E89;
        border-radius: 6px !important;
        padding: 18px 20px;
        text-align: left;
        display: flex;
        flex-direction: column;
        justify-content: flex-start;
    }
    .alert-card.high-alert {
        border-top: 3px solid #B91C1C;
    }
    .status-badge {
        display: inline-block;
        width: fit-content;
        font-size: 11.2px;
        font-weight: 800;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        padding: 3px 9px;
        border-radius: 4px !important;
        background: #FFFFFF;
        margin-bottom: 10px;
    }
    .status-badge.danger {
        border: 1.5px solid #B91C1C;
        color: #B91C1C;
    }
    .status-badge.action {
        border: 1.5px solid #004E89;
        color: #004E89;
    }
    .alert-card-stat {
        font-size: clamp(24px, 2.2vw, 32px);
        font-weight: 800;
        line-height: 1.08;
        letter-spacing: -0.025em;
        color: #000000;
        font-variant-numeric: tabular-nums;
        margin-bottom: 8px;
    }
    .alert-card.high-alert .alert-card-stat {
        color: #B91C1C;
    }
    .alert-card.action-card .alert-card-stat {
        color: #004E89;
    }
    .alert-card-title {
        font-size: 16.5px;
        font-weight: 700;
        color: #000000;
        line-height: 1.32;
        margin: 0 0 8px 0;
    }
    .alert-card-body {
        font-size: 14.8px;
        line-height: 1.6;
        color: #3F3F46;
        margin: 0;
    }

    /* Easy Mode Verified Reference Account Cards */
    .ref-account-grid {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 16px;
        margin: 12px 0 24px 0;
    }
    .ref-account-card {
        grid-column: span 6;
        background: #FFFFFF;
        border: 1px solid #E4E4E7;
        border-top: 2px solid #000000;
        border-radius: 6px !important;
        padding: 18px 20px;
        text-align: left;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        gap: 12px;
    }
    .ref-account-meta {
        font-size: 11.2px;
        font-weight: 800;
        letter-spacing: 0.11em;
        text-transform: uppercase;
        color: #004E89;
        margin-bottom: 4px;
    }
    .ref-account-name {
        font-size: 18px;
        font-weight: 800;
        color: #000000;
        line-height: 1.25;
        margin: 0 0 6px 0;
    }
    .ref-account-desc {
        font-size: 15px;
        line-height: 1.6;
        color: #3F3F46;
        margin: 0;
    }
    .ref-account-btn {
        display: inline-block;
        width: fit-content;
        border: 1.5px solid #004E89;
        border-radius: 6px !important;
        padding: 8px 14px;
        font-size: 12.3px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #004E89 !important;
        background: #FFFFFF;
        text-decoration: none !important;
    }
    .ref-account-btn:hover {
        background: #004E89 !important;
        color: #FFFFFF !important;
    }

    /* Easy Mode Hashtag Chips */
    .hashtag-chip-row {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        margin: 12px 0 14px 0;
    }
    .hashtag-chip {
        display: inline-block;
        border: 1.5px solid #000000;
        border-radius: 6px !important;
        padding: 6px 12px;
        background: #FFFFFF;
        color: #000000;
        font-size: 14.6px;
        font-weight: 700;
    }

    /* Responsive Breakpoints */
    @media (max-width: 960px) {
        .block-container {
            padding-left: 1.25rem !important;
            padding-right: 1.25rem !important;
        }
        .swiss-grid-12 {
            grid-template-columns: 1fr;
        }
        .swiss-col-8, .swiss-col-4 {
            grid-column: span 1;
            border-left: none;
            padding-left: 0;
        }
        .swiss-kpi {
            grid-column: span 6;
        }
        .swiss-benefit-card, .manual-step-card, .alert-card, .ref-account-card {
            grid-column: span 12;
        }
        .swiss-gloss-item {
            grid-column: span 6;
        }
    }
    @media (max-width: 640px) {
        .sec-head {
            grid-template-columns: 1fr;
            row-gap: 6px;
        }
        .swiss-kpi, .swiss-gloss-item {
            grid-column: span 12;
        }
    }
    @media print {
        section[data-testid="stSidebar"], header[data-testid="stHeader"] {
            display: none !important;
        }
        .block-container {
            max-width: 100% !important;
            padding: 0 !important;
        }
    }
    </style>
    """
)

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
GEPHI_DIR = os.path.join(os.path.dirname(__file__), "assets", "gephi")
LOGO_DIR = os.path.join(os.path.dirname(__file__), "assets", "logos")
TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")

# Strict DESIGN.md Color Tokens
WHITE = "#FFFFFF"
BLACK = "#000000"
INK_BODY = "#3F3F46"
INK_MUTED = "#71717A"
RULE_SUBTLE = "#E4E4E7"
ACCENT = "#004E89"

CHART_DARK = "#52525B"
CHART_MID = "#A1A1AA"
CHART_LIGHT = "#D4D4D8"

SWISS_SEQ_SCALE = [[0.0, WHITE], [0.4, CHART_LIGHT], [1.0, ACCENT]]
PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


@st.cache_data
def load_logo_b64(filename: str) -> str:
    path = os.path.join(LOGO_DIR, filename)
    if not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


UUM_B64 = load_logo_b64("logo_uum.png")
SULAM_B64 = load_logo_b64("logo_sulam.png")

# Bilingual human-readable network labels for public display (internal file keys preserved underneath)
NETWORK_PUBLIC_NAMES_EN = {
    "10_ALL_TT_FB": "All Platforms Combined (TikTok + Facebook)",
    "01_TT_Penternak": "TikTok — Farmers (Komuniti Penternak)",
    "02_TT_Industri": "TikTok — Industry & Culinary (Komuniti Industri)",
    "03_TT_Agensi": "TikTok — Agencies & Media (Komuniti Agensi)",
    "04_FB_Penternak": "Facebook — Farmer Groups (Komuniti Penternak)",
    "05_FB_Industri": "Facebook — Industry & Suppliers (Komuniti Industri)",
    "06_FB_Agensi": "Facebook — Agency Pages (Komuniti Agensi)",
    "07_MIX_Penternak_TT_FB": "Combined — Farmers (TikTok + Facebook)",
    "08_MIX_Industri_TT_FB": "Combined — Industry (TikTok + Facebook)",
    "09_MIX_Agensi_TT_FB": "Combined — Agencies (TikTok + Facebook)",
}

NETWORK_PUBLIC_NAMES_BM = {
    "10_ALL_TT_FB": "Semua Platform Digabungkan (TikTok + Facebook)",
    "01_TT_Penternak": "TikTok — Komuniti Penternak",
    "02_TT_Industri": "TikTok — Komuniti Industri & Kulinari",
    "03_TT_Agensi": "TikTok — Komuniti Agensi & Media",
    "04_FB_Penternak": "Facebook — Kumpulan Komuniti Penternak",
    "05_FB_Industri": "Facebook — Komuniti Industri & Pembekal",
    "06_FB_Agensi": "Facebook — Laman Komuniti Agensi",
    "07_MIX_Penternak_TT_FB": "Gabungan — Komuniti Penternak (TikTok + Facebook)",
    "08_MIX_Industri_TT_FB": "Gabungan — Komuniti Industri (TikTok + Facebook)",
    "09_MIX_Agensi_TT_FB": "Gabungan — Komuniti Agensi (TikTok + Facebook)",
}


def get_network_public_name(key: str, lang_code: str | None = None) -> str:
    active_lang = lang_code or st.session_state.get("lang", "BM")
    if active_lang == "BM":
        return NETWORK_PUBLIC_NAMES_BM.get(key, key)
    return NETWORK_PUBLIC_NAMES_EN.get(key, key)


GEPHI_CATALOG = {
    "10_ALL_TT_FB": {
        "deg_code": "MAP 19", "deg_file": "SNA19_ALL_degree.png",
        "btw_code": "MAP 20", "btw_file": "SNA19b_ALL_betweenness_bonus.png",
        "summary_en": "7,029 active accounts connected by 7,168 links across 158 communities. Nearly three-quarters (71.8%) belong to one connected web stitched together by 61 cross-role bridges.",
        "summary_bm": "7,029 akaun aktif dihubungkan oleh 7,168 pautan merentasi 158 kumpulan komuniti. Hampir tiga perempat (71.8%) terhubung dalam satu jaringan utama melalui 61 penghubung rentas peranan.",
    },
    "01_TT_Penternak": {
        "deg_code": "MAP 01", "deg_file": "SNA01_TT_peternak_degree.png",
        "btw_code": "MAP 07", "btw_file": "SNA07_TT_peternak_betweenness.png",
        "summary_en": "2,565 accounts in the farmer community split into 61 creator-led groups. Direct reach is led by @mr_asian12 (238 connections), while @three.ocean.fish bridges separate farming circles.",
        "summary_bm": "2,565 akaun dalam komuniti penternak terbahagi kepada 61 kumpulan pengisian. Jangkauan langsung diterajui @mr_asian12 (238 sambungan), manakala @three.ocean.fish menghubungkan kelompok penternak yang terpisah.",
    },
    "02_TT_Industri": {
        "deg_code": "MAP 02", "deg_file": "SNA02_TT_industri_degree.png",
        "btw_code": "MAP 08", "btw_file": "SNA08_TT_industri_betweenness.png",
        "summary_en": "2,976 industry and culinary accounts across 69 clusters. @chesayang_kitchen leads audience reach (215), while @dapurtiyah connects separate recipe and buyer audiences.",
        "summary_bm": "2,976 akaun komuniti industri dan kulinari merentasi 69 kluster. @chesayang_kitchen mendahului capaian audiens (215), manakala @dapurtiyah menyambungkan audiens resipi dan pembeli yang berbeza.",
    },
    "03_TT_Agensi": {
        "deg_code": "MAP 03", "deg_file": "SNA03_TT_agency_degree.png",
        "btw_code": "MAP 09", "btw_file": "SNA09_TT_agency_betweenness.png",
        "summary_en": "1,301 accounts with strong central cohesion (78.9% connected). @ganu_reel.tv (674 links) and extension channel @ppa.b.tinggi (134 links) anchor agency outreach on TikTok.",
        "summary_bm": "1,301 akaun dengan kesepaduan pusat yang tinggi (78.9% terhubung). @ganu_reel.tv (674 pautan) dan saluran pengembangan @ppa.b.tinggi (134 pautan) menjadi teras capaian komuniti agensi di TikTok.",
    },
    "04_FB_Penternak": {
        "deg_code": "MAP 04", "deg_file": "SNA04_FB_peternak_degree.png",
        "btw_code": "MAP 10", "btw_file": "SNA10_FB_peternak_betweenness.png",
        "summary_en": "52 active accounts in compact, high-density peer troubleshooting threads—led by an anonymous backyard-tank Q&A (19 participants) and Maar AquaSanctuary (7).",
        "summary_bm": "52 akaun aktif dalam perbincangan penyelesaian masalah rakan penternak berketumpatan tinggi—diketuai soal jawab tangki tanpa nama (19 peserta) dan Maar AquaSanctuary (7).",
    },
    "05_FB_Industri": {
        "deg_code": "MAP 05", "deg_file": "SNA05_FB_industri_degree.png",
        "btw_code": "MAP 11", "btw_file": "SNA11_FB_industri_betweenness.png",
        "summary_en": "49 accounts showing the tightest group density (0.03231), focused on fingerling supply, harvest pricing, and buyer-supplier matching.",
        "summary_bm": "49 akaun yang menunjukkan ketumpatan kumpulan paling rapat (0.03231), tertumpu pada bekalan benih, harga tuaian dan padanan pembeli-pembekal.",
    },
    "06_FB_Agensi": {
        "deg_code": "MAP 06", "deg_file": "SNA06_FB_agency_degree.png",
        "btw_code": "MAP 12", "btw_file": "SNA12_FB_agency_betweenness.png",
        "summary_en": "145 accounts with the highest two-way local dialogue (clustering 0.0740). Pejabat Perikanan Negeri Kedah is the #1 agency hub (68 active commenters).",
        "summary_bm": "145 akaun dengan dialog dua hala tertinggi (pengelompokan 0.0740). Laman komuniti agensi utama merekodkan 68 pengulas aktif dalam perbincangan awam.",
    },
    "07_MIX_Penternak_TT_FB": {
        "deg_code": "MAP 13", "deg_file": "SNA13_MIX_peternak_degree.png",
        "btw_code": "MAP 16", "btw_file": "SNA16_MIX_peternak_betweenness.png",
        "summary_en": "2,617 farmer community accounts across both platforms. TikTok and Facebook form distinct clusters because user privacy prevents matching accounts across platforms.",
        "summary_bm": "2,617 akaun komuniti penternak di kedua-dua platform. TikTok dan Facebook membentuk kluster berasingan kerana privasi pengguna menghalang pemadanan akaun merentas platform.",
    },
    "08_MIX_Industri_TT_FB": {
        "deg_code": "MAP 14", "deg_file": "SNA14_MIX_industri_degree.png",
        "btw_code": "MAP 17", "btw_file": "SNA17_MIX_industri_betweenness.png",
        "summary_en": "3,025 accounts juxtaposing wide consumer culinary reach on TikTok alongside localized wholesale/supplier threads on Facebook.",
        "summary_bm": "3,025 akaun yang membandingkan capaian kulinari pengguna yang luas di TikTok bersebelahan perbincangan borong dan pembekal di Facebook.",
    },
    "09_MIX_Agensi_TT_FB": {
        "deg_code": "MAP 15", "deg_file": "SNA15_MIX_agency_degree.png",
        "btw_code": "MAP 18", "btw_file": "SNA18_MIX_agency_betweenness.png",
        "summary_en": "1,446 accounts comparing TikTok media/extension hubs (@ganu_reel.tv, @ppa.b.tinggi) with official Facebook pages in the agency community.",
        "summary_bm": "1,446 akaun yang membandingkan hab media/pengembangan TikTok (@ganu_reel.tv, @ppa.b.tinggi) dengan laman rasmi komuniti agensi di Facebook.",
    },
}

NETWORK_OPTIONS = list(GEPHI_CATALOG.keys())

THEME_DISPLAY_BM = {
    "Feed & Input Costs": "Kos Makanan & Input",
    "Water Quality, Pond & RAS": "Kualiti Air, Kolam & RAS",
    "Disease, Mortality & Distress": "Penyakit, Kematian & Tekanan",
    "Seed, Trade & Pricing": "Benih, Jual Beli & Harga",
    "Culinary & Consumer Demand": "Kulinari & Permintaan Pengguna",
    "Agency & Extension Support": "Sokongan Agensi & Pengembangan",
}

DISTRESS_DISPLAY_BM = {
    "High Distress": "Tekanan Tinggi",
    "Moderate Distress": "Tekanan Sederhana",
    "Positive / Promotional": "Positif / Promosi",
    "Neutral / Informational": "Neutral / Maklumat",
}


def _translate_engine_err(err: str) -> str:
    """Translate known engine.py error strings for display when BM is active (without modifying engine.py)."""
    if st.session_state.get("lang", "BM") != "BM":
        return err
    if err.startswith("Missing required column(s):"):
        cols_part = err.replace("Missing required column(s):", "").split(".")[0].strip()
        return f"Lajur wajib tiada: {cols_part}. Muat turun templat CSV untuk memadankan skema lajur."
    if err.startswith("No valid interaction rows found"):
        return "Tiada baris interaksi yang sah ditemui di mana kedua-dua lajur 'author' dan 'target_author' berisi data."
    if err.startswith("All rows are self-loops"):
        return "Semua baris ialah gelung kendiri (author == target_author). Pastikan pengirim dan penerima berbeza."
    return err


def apply_swiss_plot(
    fig,
    title_text: str = "",
    height: int = 380,
    horizontal: bool = False,
    legend_position: str = "top",
):
    """Apply strict Swiss typography (+12% scale) and zero-overlap spacing to Plotly figures."""
    if legend_position == "bottom":
        legend_cfg = dict(
            orientation="h",
            yanchor="top",
            y=-0.22,
            x=0,
            xanchor="left",
            title_text="",
            font=dict(size=11.8, color=INK_BODY),
        )
        margin_cfg = dict(t=16, b=92, l=48, r=24)
    elif legend_position == "none":
        legend_cfg = dict(title_text="")
        margin_cfg = dict(t=18, b=48, l=48, r=36 if horizontal else 24)
    else:
        legend_cfg = dict(
            orientation="h",
            yanchor="bottom",
            y=1.04,
            x=0,
            xanchor="left",
            title_text="",
            font=dict(size=11.8, color=INK_BODY),
        )
        margin_cfg = dict(t=56, b=44, l=48, r=42 if horizontal else 24)

    fig.update_layout(
        title=dict(text=""),
        font=dict(family="Helvetica Neue, Inter, Helvetica, Arial, sans-serif", size=12.3, color=BLACK),
        plot_bgcolor=WHITE,
        paper_bgcolor=WHITE,
        height=height,
        margin=margin_cfg,
        showlegend=(legend_position != "none"),
        legend=legend_cfg,
        hoverlabel=dict(
            bgcolor=WHITE,
            bordercolor=BLACK,
            font=dict(family="Helvetica Neue, Inter, Helvetica, Arial, sans-serif", size=12.3, color=BLACK),
        ),
        xaxis=dict(
            showgrid=horizontal,
            gridcolor=RULE_SUBTLE,
            gridwidth=0.75,
            linecolor=BLACK,
            linewidth=1.0,
            ticks="outside",
            tickcolor=BLACK,
            automargin=True,
            tickfont=dict(color=INK_MUTED, size=11.8),
            title_font=dict(color=BLACK, size=12.3),
        ),
        yaxis=dict(
            showgrid=not horizontal,
            gridcolor=RULE_SUBTLE,
            gridwidth=0.75,
            linecolor=BLACK,
            linewidth=1.0,
            automargin=True,
            tickfont=dict(color=INK_MUTED, size=11.8),
            title_font=dict(color=BLACK, size=12.3),
        ),
    )
    return fig


def chart_header(title_text: str, subtitle_text: str = ""):
    sub_html = f'<div class="swiss-chart-sub">{subtitle_text}</div>' if subtitle_text else ""
    st.html(f'<div class="swiss-chart-title">{title_text.upper()}</div>{sub_html}')


def section_header(num: str, title: str, explain: str = ""):
    exp_html = f'<p class="swiss-explain">{explain}</p>' if explain else ""
    st.html(
        f'<div class="sec-head"><span class="sec-num">{num}</span><span class="sec-title">{title}</span></div>{exp_html}'
    )


def swiss_kpi_row(items):
    cards = []
    for code, num, sub, accent in items:
        cls = "swiss-kpi accent" if accent else "swiss-kpi"
        cards.append(
            f'<div class="{cls}">'
            f'<div class="swiss-kpi-code">{code}</div>'
            f'<div class="swiss-kpi-num">{num}</div>'
            f'<div class="swiss-kpi-sub">{sub}</div>'
            f'</div>'
        )
    st.html(f'<div class="swiss-kpi-grid-12">{"".join(cards)}</div>')


def render_user_manual():
    """Render a plain-language bilingual User Manual for older and first-time community users."""
    st.html(
        f'<div class="swiss-note"><strong>{t("SELAMAT DATANG KE PANDUAN PENGGUNA — ", "WELCOME TO THE USER MANUAL — ")}</strong>'
        f'{t("Panduan ini menerangkan langkah demi langkah cara membaca data komuniti akuakultur tilapia yang sedia ada, cara memuat naik fail CSV anda sendiri, dan maksud setiap ukuran dalam bahasa harian yang mudah difahami. Tiada pengetahuan teknikal diperlukan.", "This guide walks step by step through browsing the preloaded tilapia aquaculture community insights, uploading your own CSV file, and understanding every metric in plain, everyday language. No technical background is needed.")}</div>'
    )

    # M1: How to Browse Community Insights (Preloaded View)
    section_header(
        "M1",
        t(
            "Cara Melayari Wawasan Komuniti (Paparan Sedia Ada)",
            "How to Browse Community Insights (Preloaded View)",
        ),
        t(
            "Di ruang kerja 'Papan Pemuka Wawasan Komuniti', semua carta dan peta sudah siap dimuatkan. Klik mana-mana tab di bahagian atas untuk meneroka mengikut langkah di bawah.",
            "In the 'Community Insights Dashboard' workspace, all charts and maps are already loaded. Click any numbered tab across the top to explore using the steps below.",
        ),
    )
    st.html(
        f"""
        <div class="manual-step-grid">
            <div class="manual-step-card accent">
                <div class="manual-step-num">{t("LANGKAH 01 / TAB 01", "STEP 01 / TAB 01")}</div>
                <div class="manual-step-title">{t("Baca Kad Ringkasan & Tren Suku Tahun (Q1–Q4)", "Read Summary Cards & Quarterly Trends (Q1–Q4)")}</div>
                <p class="manual-step-body">{t("Mulakan dengan 4 kad nombor di bahagian atas untuk melihat jumlah perbincangan awam (10,699), akaun aktif (7,029), bilangan kumpulan (158), dan penghubung rentas peranan (61). Skrol ke bawah untuk melihat bagaimana perbualan dan isu komuniti berubah dari Suku 1 hingga Suku 4.", "Start with the 4 summary cards at the top to see total public posts (10,699), active accounts (7,029), distinct groups (158), and cross-role bridges (61). Scroll down to see how activity and community issues shift from Q1 to Q4.")}</p>
            </div>
            <div class="manual-step-card">
                <div class="manual-step-num">{t("LANGKAH 02 / TAB 02", "STEP 02 / TAB 02")}</div>
                <div class="manual-step-title">{t("Teroka 20 Peta Rangkaian (ForceAtlas2)", "Explore All 20 Visual Network Maps")}</div>
                <p class="manual-step-body">{t("Pilih kumpulan yang ingin dilihat—seperti Komuniti Penternak, Komuniti Industri, atau Komuniti Agensi—daripada senarai pilihan. Gunakan butang Mod Paparan untuk melihat peta Jangkauan (kiri) dan Penghubung (kanan) bersebelahan atau satu persatu, atau buka galeri untuk melihat kesemua 20 peta.", "Pick a stakeholder view—such as Farmers, Industry, or Agencies—from the dropdown menu. Use View Mode to compare Direct Reach (left) and Bridges (right) side-by-side or full-width, or open the gallery expander to browse all 20 maps.")}</p>
            </div>
            <div class="manual-step-card">
                <div class="manual-step-num">{t("LANGKAH 03 / TAB 03", "STEP 03 / TAB 03")}</div>
                <div class="manual-step-title">{t("Kenal Pasti Pempengaruh Utama & 61 Penghubung", "Inspect Top Influencers & 61 Cross-Role Bridges")}</div>
                <p class="manual-step-body">{t("Tapis jadual mengikut peranan praktikal atau susun mengikut Jangkauan, Skor Penghubung, atau Pengaruh Komuniti (CbC). Klik pautan 'Buka' pada mana-mana baris untuk melihat profil awam akaun tersebut. Di bahagian bawah, jadual 61 Penghubung menunjukkan akaun yang menyatukan komuniti penternak, industri dan agensi.", "Filter the table by practical role or sort by Reach, Bridge Score, or Community Influence (CbC). Click 'Open' on any row to view that public profile. Further down, the 61 Bridges directory lists accounts active across farmers, industry, and agencies.")}</p>
            </div>
            <div class="manual-step-card accent">
                <div class="manual-step-num">{t("LANGKAH 04 / TAB 04 & 05", "STEP 04 / TABS 04 & 05")}</div>
                <div class="manual-step-title">{t("Semak Topik, Tekanan Ternakan & Impak Komuniti", "Review Topics, Distress & Community Impact")}</div>
                <p class="manual-step-body">{t("Di Tab 04, bandingkan topik perbincangan antara TikTok dan Facebook, semak kadar tekanan ternakan (kematian ikan, penyakit, kualiti air), dan taip kata kunci seperti 'dedak' atau 'bioflok' dalam kotak carian makanan ikan. Di Tab 05, baca 4 manfaat praktikal serta jadual padanan keperluan komuniti akuakultur tilapia.", "In Tab 04, compare TikTok vs. Facebook topics, check farming distress rates, and type keywords such as 'dedak' or 'bioflok' into the feed search box. In Tab 05, review 4 practical community benefits and the field-needs table for the tilapia aquaculture community.")}</p>
            </div>
        </div>
        """
    )

    # M2: How to Use the CSV Upload & Column Mapper
    section_header(
        "M2",
        t(
            "Cara Menggunakan Muat Naik CSV & Pemeta Lajur",
            "How to Use the CSV Upload & Column Mapper",
        ),
        t(
            "Pilih 'Analisis Data Anda Sendiri (CSV)' di bar sisi kiri untuk menganalisis rekod komen atau mesej komuniti anda sendiri dengan serta-merta.",
            "Select 'Analyze Your Own Data (CSV)' in the left sidebar to analyze your own community comments or interaction export right away.",
        ),
    )
    st.html(
        f"""
        <div class="manual-step-grid">
            <div class="manual-step-card accent">
                <div class="manual-step-num">{t("LANGKAH 01 / SEDIAKAN FAIL", "STEP 01 / PREPARE FILE")}</div>
                <div class="manual-step-title">{t("Muat Turun Templat atau Cuba Demo 1-Klik", "Download Template or Try the 1-Click Live Demo")}</div>
                <p class="manual-step-body">{t("Jika anda ingin mencuba dahulu tanpa fail sendiri, tekan butang biru 'CUBA DEMO LANGSUNG 1-KLIK (250 BARIS)'. Untuk data anda sendiri, muat turun 'Templat CSV Kosong' atau 'CSV Sampel' sebagai rujukan format.", "To test the tool right away without preparing a file, click the blue 'TRY 1-CLICK LIVE DEMO (250 ROWS)' button. For your own data, download the blank CSV template or sample CSV as a guide.")}</p>
            </div>
            <div class="manual-step-card">
                <div class="manual-step-num">{t("LANGKAH 02 / MUAT NAIK", "STEP 02 / UPLOAD CSV")}</div>
                <div class="manual-step-title">{t("Pilih & Muat Naik Fail CSV Anda", "Select & Upload Your CSV File")}</div>
                <p class="manual-step-body">{t("Tekan kotak 'Muat Naik Fail CSV Anda' (atau seret fail .csv ke dalam kotak tersebut). Sistem memproses fail secara terus di papan pemuka dan memaparkan mesej pengesahan sebaik sahaja selesai.", "Click 'Upload Your CSV File' (or drag a .csv file into the box). The platform processes the rows automatically and displays a confirmation banner once ready.")}</p>
            </div>
            <div class="manual-step-card">
                <div class="manual-step-num">{t("LANGKAH 03 / PEMETA LAJUR", "STEP 03 / COLUMN MAPPER")}</div>
                <div class="manual-step-title">{t("Padankan Nama Lajur Anda (Pemeta Lajur)", "Match Your Columns With the Column Mapper")}</div>
                <p class="manual-step-body">{t("Jika fail CSV anda menggunakan nama lajur berbeza (contohnya dari eksport media sosial), Pembantu Pemetaan Lajur akan muncul secara automatik. Pilih lajur yang sepadan untuk 3 lajur wajib (<code>author</code> = pengirim, <code>target_author</code> = penerima/sasaran, <code>text</code> = teks komen/catatan) dan 3 lajur pilihan (<code>role</code>, <code>platform</code>, <code>quarter</code>).", "If your CSV uses different header names, the Column Mapping Helper opens automatically. Match the 3 required fields (<code>author</code> = sender, <code>target_author</code> = receiver/target, <code>text</code> = comment or post text) and optional fields (<code>role</code>, <code>platform</code>, <code>quarter</code>).")}</p>
            </div>
            <div class="manual-step-card accent">
                <div class="manual-step-num">{t("LANGKAH 04 / HASIL & EKSPORT", "STEP 04 / RESULTS & EXPORT")}</div>
                <div class="manual-step-title">{t("Semak 3 Tab Keputusan & Muat Turun CSV", "Explore the 3 Result Tabs & Download CSVs")}</div>
                <p class="manual-step-body">{t("Lihat peta rangkaian interaktif di Tab 01 (tukar saiz nod mengikut CbC, Jangkauan atau Penghubung), carta topik & tekanan ternakan di Tab 02, dan muat turun tiga fail keputusan CSV di Tab 03 untuk dibuka di Excel atau Gephi.", "Explore the interactive network map in Tab 01, topic & distress charts in Tab 02, and download three ready-to-use CSV result files in Tab 03 for Excel or Gephi.")}</p>
            </div>
        </div>
        """
    )

    # M3: Simple Metric Glossary (Plain Language)
    section_header(
        "M3",
        t(
            "Glosari Metrik Mudah (Bahasa Harian)",
            "Simple Metric Glossary (Plain Language)",
        ),
        t(
            "Anda tidak perlu menghafal istilah teknikal—rujuk penjelasan ringkas di bawah untuk memahami maksud setiap skor.",
            "You do not need to memorize technical terms—use these everyday explanations to see what each number tells you.",
        ),
    )
    st.html(
        f"""
        <div class="swiss-glossary">
            <div class="swiss-gloss-item">
                <div class="swiss-gloss-term">{t("Jangkauan (Degree)", "Reach (Degree)")}</div>
                <div class="swiss-gloss-def">{t("Mengira berapa ramai pengguna berbeza yang berinteraksi secara langsung dengan sesuatu akaun. Nilai tinggi bermakna akaun itu seperti pembesar suara yang ramai pengulas.", "Counts how many different people directly commented on or replied to an account. A high number means a wide, visible audience.")}</div>
            </div>
            <div class="swiss-gloss-item">
                <div class="swiss-gloss-term">{t("Peranan Penghubung (Betweenness)", "Bridge Role (Betweenness)")}</div>
                <div class="swiss-gloss-def">{t("Mengukur sejauh mana sesuatu akaun menjadi jambatan antara kumpulan yang jarang bercakap sesama sendiri—contohnya menyampaikan maklumat antara komuniti penternak, komuniti industri dan komuniti agensi.", "Shows how often an account acts as a bridge linking separate circles—for example carrying practical tips between farmers, industry, and agencies.")}</div>
            </div>
            <div class="swiss-gloss-item">
                <div class="swiss-gloss-term">{t("Pengaruh Komuniti (CbC)", "Community Influence (CbC)")}</div>
                <div class="swiss-gloss-def">{t("Memberi markah lebih tinggi kepada akaun yang sambungannya merangkumi kumpulan komuniti yang besar. Ini membantu mengenal pasti rakan kongsi komuniti yang benar-benar berpengaruh, bukan sekadar popular sementara.", "Weights an account's links by the size of the community groups they reach—highlighting steady, impactful partners beyond raw follower count.")}</div>
            </div>
            <div class="swiss-gloss-item">
                <div class="swiss-gloss-term">{t("Kedalaman Teras (K-Core)", "Core Depth (K-Core)")}</div>
                <div class="swiss-gloss-def">{t("Menunjukkan sama ada akaun berada di dalam kelompok teras yang saling berhubung rapat. Ahli teras lebih konsisten membantu rakan penternak berbanding pengulas sekali lalu.", "Shows how deeply an account sits inside the tightest, most active inner circle—separating trusted regulars from one-off commenters.")}</div>
            </div>
            <div class="swiss-gloss-item">
                <div class="swiss-gloss-term">{t("Pemisahan Kumpulan (Modulariti Q)", "Group Separation (Modularity Q)")}</div>
                <div class="swiss-gloss-def">{t("Skala 0 hingga 1 yang menunjukkan sama ada orang ramai berbual dalam kumpulan berasingan atau bercampur. Nilai melebihi 0.7 bermakna perbincangan terbahagi kepada banyak kelompok berbeza.", "A 0-to-1 score showing whether discussions happen in separate islands or one mixed room. Values above 0.7 mean many distinct clusters rarely mix.")}</div>
            </div>
            <div class="swiss-gloss-item">
                <div class="swiss-gloss-term">{t("Tekanan Akuakultur (Distress)", "Aquaculture Distress")}</div>
                <div class="swiss-gloss-def">{t("Mengesan luahan masalah mendesak dalam catatan awam seperti kematian ikan, penyakit, air keruh atau hanyir, kos dedak meningkat, dan keperluan bantuan teknikal.", "Flags urgent real-world challenges in public posts—such as fish mortality, disease, murky water, rising pellet costs, and requests for help.")}</div>
            </div>
        </div>
        """
    )

    # M4: Quick Tips for Older / First-Time Users
    section_header(
        "M4",
        t(
            "Tip Pantas untuk Pengguna Berusia & Kali Pertama",
            "Quick Tips for Older & First-Time Users",
        ),
        t(
            "Petua ringkas ini membantu anda membaca carta, jadual dan teks dengan lebih selesa pada komputer, tablet atau telefon.",
            "These simple tips make reading charts, tables, and controls easier on desktop computers, tablets, or phones.",
        ),
    )
    st.html(
        f"""
        <div class="manual-step-grid">
            <div class="manual-step-card">
                <div class="manual-step-num">{t("TIP 01 / KEBOLEHBACAAN", "TIP 01 / READABILITY")}</div>
                <div class="manual-step-title">{t("Aktifkan Teks Besar (A+) atau Besarkan Skrin", "Turn On Large Text (A+) or Zoom In Anytime")}</div>
                <p class="manual-step-body">{t("Aktifkan suis <strong>Teks Besar / Mesra Warga Emas (A+)</strong> di bar sisi kiri untuk membesarkan tulisan kepada 17–18px dengan kontras hitam pekat (#000000) di semua paparan. Jika anda mahu tulisan lebih besar lagi, tekan <strong>Ctrl +</strong> (Windows) atau <strong>Cmd +</strong> (Mac) pada pelayar web, dan tekan <strong>Ctrl 0</strong> untuk kembali ke saiz asal.", "Turn on the <strong>Large Text / Senior Friendly (A+)</strong> toggle in the left sidebar to enlarge text to 17–18px with high-contrast black ink (#000000) across all workspaces. For even larger text, press <strong>Ctrl +</strong> (Windows) or <strong>Cmd +</strong> (Mac) in your browser, and press <strong>Ctrl 0</strong> to reset.")}</p>
            </div>
            <div class="manual-step-card accent">
                <div class="manual-step-num">{t("TIP 02 / TUKAR BAHASA & BAR SISI", "TIP 02 / LANGUAGE & SIDEBAR")}</div>
                <div class="manual-step-title">{t("Tukar BM / EN Tanpa Kehilangan Data", "Switch BM / EN Without Losing Your Place")}</div>
                <p class="manual-step-body">{t("Gunakan suis bahasa di panel kiri untuk bertukar antara Bahasa Melayu dan Bahasa Inggeris pada bila-bila masa—tab aktif dan fail CSV anda kekal terpelihara. Jika skrin kecil menyembunyikan panel kiri, klik anak panah <strong>&gt;</strong> di penjuru kiri atas.", "Use the sidebar language toggle anytime to switch between Bahasa Melayu and English—your active tab and uploaded CSV stay intact. On smaller screens, click the <strong>&gt;</strong> arrow at the top-left corner to open or close the sidebar.")}</p>
            </div>
            <div class="manual-step-card accent">
                <div class="manual-step-num">{t("TIP 03 / CARTA INTERAKTIF", "TIP 03 / CHARTS")}</div>
                <div class="manual-step-title">{t("Arahkan Tetikus atau Ketik Carta", "Hover or Tap Charts for Exact Numbers")}</div>
                <p class="manual-step-body">{t("Gerakkan tetikus di atas mana-mana bar, titik, atau nod rangkaian (atau ketik di skrin sentuh) untuk memaparkan kotak maklumat dengan angka tepat dan nama akaun tanpa perlu membaca paksi yang kecil.", "Move your mouse over any bar, dot, or network node (or tap it on a touchscreen) to pop up a crisp tooltip with exact counts and account names.")}</p>
            </div>
            <div class="manual-step-card">
                <div class="manual-step-num">{t("TIP 04 / JADUAL & EKSPORT CSV", "TIP 04 / TABLES & EXPORTS")}</div>
                <div class="manual-step-title">{t("Susun Jadual & Simpan Salinan Excel", "Sort Tables & Save CSV Copies")}</div>
                <p class="manual-step-body">{t("Klik tajuk lajur pada mana-mana jadual untuk menyusun nilai dari tertinggi ke terendah. Jika jadual lebar, leret ke kiri atau kanan di dalam kotak jadual. Semua fail yang dimuat turun di bahagian Analisis CSV boleh dibuka terus menggunakan Microsoft Excel atau Google Sheets.", "Click any table column header to sort from highest to lowest, or scroll sideways inside wide tables. All CSV downloads from the CSV Analyzer open directly in Microsoft Excel or Google Sheets.")}</p>
            </div>
        </div>
        """
    )


def render_easy_mode(data: dict, lang: str):
    """Guided 4-step Easy Mode workspace for farmers, suppliers, agency officers, and seniors."""
    intro_head = t("MOD MUDAH (4 LANGKAH PANTAS) — ", "EASY MODE (4 QUICK STEPS) — ")
    intro_body = t(
        "Paparan ini meringkaskan dapatan utama dalam bahasa harian tanpa istilah teknikal. Pilih peranan anda untuk melihat amaran penting, akaun rujukan yang disahkan, tanda pagar berguna dan ringkasan topik dalam 30 saat. Anda boleh bertukar ke Papan Pemuka Penuh bila-bila masa melalui panel kiri.",
        "This view summarizes the main findings in plain everyday language without technical jargon. Choose your role to see urgent alerts, verified reference accounts, helpful hashtags, and a 30-second topic summary. Switch to the Full Dashboard anytime from the left sidebar.",
    )
    st.html(f'<div class="swiss-note"><strong>{intro_head}</strong>{intro_body}</div>')

    # Step 1: Role Selector
    section_header(
        "01",
        t("Pilih Peranan Anda", "Choose Your Role"),
        t(
            "Tekan satu pilihan di bawah supaya maklumat dan akaun rujukan disesuaikan dengan keperluan anda.",
            "Tap one option below so the alerts, accounts, and hashtags match your day-to-day needs.",
        ),
    )
    role = st.segmented_control(
        t("SAYA IALAH...", "I AM..."),
        options=["farmer", "supplier", "agency"],
        default="farmer",
        required=True,
        key="easy_role",
        width="stretch",
        format_func=lambda r, _l=lang: {
            "farmer": tl(_l, "Saya Penternak Ikan", "I am a Fish Farmer"),
            "supplier": tl(_l, "Saya Pembekal / Penjual", "I am a Supplier / Seller"),
            "agency": tl(_l, "Saya Pegawai Agensi / DOF", "I am an Agency / DOF Officer"),
        }[r],
    ) or "farmer"

    # Step 2: 3 High-Contrast Alert & Opportunity Cards
    section_header(
        "02",
        t("Amaran Utama & Peluang Untuk Anda", "Key Alerts & Opportunities For You"),
        t(
            "Tiga maklumat paling penting berdasarkan 10,699 catatan dan komen awam komuniti tilapia Malaysia sepanjang Q1–Q4 2026.",
            "The three most important takeaways drawn from 10,699 public posts and comments in Malaysia's tilapia community across Q1–Q4 2026.",
        ),
    )
    alert_cards_by_role = {
        "farmer": [
            (
                "high-alert",
                "danger",
                t("AMARAN TINGGI", "HIGH ALERT"),
                "6.09%",
                t("Puncak Masalah Ternakan Pada Q3", "Q3 Seasonal Distress Peak"),
                t(
                    "Kematian ikan, penyakit dan masalah air meningkat paling tinggi pada Q3 (6.09%). Periksa oksigen, pH dan kualiti air kolam sebelum masuk Q3.",
                    "Fish mortality, disease, and water issues peak in Q3 (6.09%). Check pond oxygen, pH, and biosecurity before Q3 begins.",
                ),
            ),
            (
                "high-alert",
                "danger",
                t("AMARAN TINGGI", "HIGH ALERT"),
                "10.90% vs. 3.82%",
                t("Facebook Hampir 3x Lebih Banyak Aduan", "Facebook Has ~3x More Distress"),
                t(
                    "Kadar masalah di Facebook (10.90%) hampir 3 kali ganda berbanding TikTok (3.82%). Gunakan kumpulan Facebook penternak dan laman agensi untuk bantuan lebih pantas.",
                    "Urgent farming problems appear on Facebook (10.90%) nearly 3x more often than TikTok (3.82%). Use Facebook farmer groups and agency pages for faster troubleshooting.",
                ),
            ),
            (
                "action-card",
                "action",
                t("TINDAKAN", "ACTION"),
                t("0 Sumber", "0 Sources"),
                t("Tiada Panduan Bahan Mentah Pelet (Bahan Mentah)", "No Public Raw-Material Feed Guides (Bahan Mentah)"),
                t(
                    "Walaupun ada 96 perbincangan makanan ikan, 0 sumber awam menyenaraikan tempat membeli bahan mentah pelet. Rancang hasil juga untuk lonjakan permintaan Q3–Q4 (4x–7x, 79.1%).",
                    "Despite 96 feed threads, 0 public sources explain where to buy pellet raw materials (bahan mentah). Follow trusted feed-saving accounts below and plan harvests for the Q3–Q4 4x–7x demand surge (79.1%).",
                ),
            ),
        ],
        "supplier": [
            (
                "action-card",
                "action",
                t("PELUANG JUALAN", "SALES WINDOW"),
                "79.1% (4x–7x)",
                t("Lonjakan Permintaan Besar Pada Q3–Q4", "Q3–Q4 Demand Surge Window"),
                t(
                    "Sebanyak 79.1% perbincangan tahunan berlaku pada Q3–Q4 (4x–7x lebih tinggi berbanding Q1). Sediakan stok benih, tilapia saiz tuaian dan promosi sebelum Q3 bermula.",
                    "Q3–Q4 hold 79.1% of yearly posts (4x–7x higher than Q1 volume). Prepare fingerlings, harvest-size tilapia, and promotional posts ahead of Q3.",
                ),
            ),
            (
                "action-card",
                "action",
                t("TINDAKAN", "ACTION"),
                t("0 Direktori", "0 Directories"),
                t("Peluang Terbuka: Bahan Mentah Pelet (Bahan Mentah)", "Unmet Market Gap: Pellet Raw Materials (Bahan Mentah)"),
                t(
                    "Tiada (0) direktori awam menyenaraikan pembekal bahan mentah pelet walaupun penternak kerap mengadu kos tinggi. Kongsikan harga dan saluran bekalan jelas untuk menarik pembeli.",
                    "Zero (0) public directories list pellet raw-material (bahan mentah) suppliers even as farmers cite high feed costs. Publishing clear prices and supply options meets urgent demand.",
                ),
            ),
            (
                "high-alert",
                "danger",
                t("AMARAN TINGGI", "HIGH ALERT"),
                "10.90% vs. 3.82%",
                t("Masalah Tertumpu Di Facebook, Resipi Di TikTok", "Problems On Facebook, Recipes On TikTok"),
                t(
                    "Facebook merekodkan hampir 3x kadar tekanan (10.90% berbanding 3.82% di TikTok) dan memuncak pada Q3 (6.09%). Padankan promosi resipi TikTok dengan jualan terus B2B di Facebook.",
                    "Facebook carries nearly 3x more urgent problem threads (10.90% vs. 3.82% on TikTok) peaking at 6.09% in Q3. Pair TikTok culinary reach with Facebook B2B supply support.",
                ),
            ),
        ],
        "agency": [
            (
                "high-alert",
                "danger",
                t("AMARAN TINGGI", "HIGH ALERT"),
                "7.44%",
                t("Kadar Tekanan Tinggi Di Bebenang Agensi", "Elevated Distress In Agency Threads"),
                t(
                    "Perbincangan berkaitan agensi mencatatkan tekanan 7.44%, manakala Facebook hampir 3x lebih tinggi (10.90% berbanding 3.82% di TikTok). Utamakan balasan dua hala di laman Facebook DOF negeri.",
                    "Agency-linked threads show 7.44% distress, and Facebook distress is nearly 3x TikTok (10.90% vs. 3.82%). Prioritize rapid two-way replies on state DOF Facebook pages.",
                ),
            ),
            (
                "high-alert",
                "danger",
                t("AMARAN TINGGI", "HIGH ALERT"),
                "6.09% (Q3)",
                t("Puncak Tekanan Q3 Seiring Lonjakan 4x–7x", "Q3 Distress Peak Meets 4x–7x Surge"),
                t(
                    "Masalah ternakan memuncak pada Q3 (6.09%) ketika aktiviti Q3–Q4 mencapai 79.1% jumlah setahun. Edarkan nasihat pencegahan penyakit dan kualiti air sebelum Q3 melalui Facebook dan rakan TikTok.",
                    "Distress peaks in Q3 (6.09%) right as Q3–Q4 reach 79.1% of yearly chatter. Push preventive disease and water-quality advisories before Q3 via both Facebook and TikTok partner hubs.",
                ),
            ),
            (
                "action-card",
                "action",
                t("TINDAKAN", "ACTION"),
                t("0 Panduan", "0 Guides"),
                t("Tutup Jurang Bahan Mentah Pelet (Bahan Mentah)", "Close The Raw-Material Feed Gap (Bahan Mentah)"),
                t(
                    "Terdapat 0 panduan awam yang menyenaraikan sumber bahan mentah pelet yang sah. Menerbitkan direktori pembekal dan panduan makanan alternatif yang disahkan akan membantu penternak kecil.",
                    "Zero (0) public guides list where to source raw pellet ingredients (bahan mentah). Publishing a verified DOF supplier and alternative-feed directory closes the community's top input gap.",
                ),
            ),
        ],
    }

    card_html_parts = []
    for card_cls, badge_cls, badge_txt, stat_txt, title_txt, body_txt in alert_cards_by_role[role]:
        card_html_parts.append(
            f'<div class="alert-card {card_cls}">'
            f'<span class="status-badge {badge_cls}">{badge_txt}</span>'
            f'<div class="alert-card-stat">{stat_txt}</div>'
            f'<div class="alert-card-title">{title_txt}</div>'
            f'<p class="alert-card-body">{body_txt}</p>'
            f'</div>'
        )
    st.html(f'<div class="alert-card-grid">{"".join(card_html_parts)}</div>')

    # Step 3: 2-Column Grid of 4 Verified Reference Account Cards
    section_header(
        "03",
        t("Akaun Rujukan Awam yang Disahkan", "Verified Public Reference Accounts"),
        t(
            "Empat profil awam daripada data kajian ini untuk diikuti, dirujuk atau dihubungi mengikut peranan anda.",
            "Four real public profiles from this study to follow, consult, or reach out to based on your role.",
        ),
    )
    top_df = data["top_accounts"]
    acct_lookup = {str(r["Account"]): r for _, r in top_df.iterrows()}

    ref_specs_by_role = {
        "farmer": [
            (
                "@roqisaif",
                t(
                    "Berkongsi panduan praktikal sistem tangki RAS, pengurusan air dan tip memulakan ternakan tilapia dari rumah.",
                    "Shares practical RAS tank setup guides, water-quality care, and tips for starting tilapia farming at home.",
                ),
            ),
            (
                "@mr_asian12",
                t(
                    "Penternak berjangkauan luas yang kerap berkongsi pengalaman lapangan, musim ikan dan perbincangan harga pasaran.",
                    "High-reach practitioner sharing hands-on pond experience, seasonal fish trends, and market pricing chatter.",
                ),
            ),
            (
                "@demiseekortilapia",
                t(
                    "Membincangkan cara memulakan ternakan tilapia merah secara kecil-kecilan, pilihan benih dan potensi keuntungan.",
                    "Discusses starting small-scale red tilapia farming, fingerling choices, and practical profit expectations.",
                ),
            ),
            (
                "Pejabat Perikanan Negeri Kedah",
                t(
                    "Laman rasmi hab agensi Facebook #1 dengan makluman kursus teknikal, latihan ternakan dan balasan awam aktif.",
                    "Top Facebook agency hub sharing technical training courses, aquaculture programs, and active public replies.",
                ),
            ),
        ],
        "supplier": [
            (
                "@chesayang_kitchen",
                t(
                    "Hab resipi utama di TikTok yang memacu minat masakan ikan harian—sesuai untuk memahami permintaan pengguna akhir.",
                    "Leading TikTok recipe hub driving daily fish cooking interest—ideal for tracking end-consumer demand.",
                ),
            ),
            (
                "@dapurtiyah",
                t(
                    "Menghubungkan penonton resipi ringkas dengan bahan masakan rumah—saluran baik untuk promosi tilapia segar.",
                    "Connects everyday simple-recipe viewers with home-cooking ingredients—useful for promoting fresh tilapia.",
                ),
            ),
            (
                "Maar AquaSanctuary",
                t(
                    "Akaun komuniti Facebook yang tertumpu pada jual beli benih, perbincangan peralatan kolam dan sokongan terus.",
                    "Active Facebook community account focused on fingerling trade, pond setup discussions, and direct buyer inquiries.",
                ),
            ),
            (
                "@juneythefoodie",
                t(
                    "Hab ulasan makanan dan restoran yang menonjolkan permintaan hidangan ikan segar serta harga pasaran setempat.",
                    "Food and restaurant review hub highlighting local fresh-fish dining demand and regional market pricing.",
                ),
            ),
        ],
        "agency": [
            (
                "Pejabat Perikanan Negeri Kedah",
                t(
                    "Contoh terbaik hab agensi Facebook dua hala (68 pengulas aktif) untuk program pengembangan dan maklum balas penternak.",
                    "Benchmark two-way Facebook agency hub (68 active commenters) for extension outreach and farmer feedback.",
                ),
            ),
            (
                "@ppa.b.tinggi",
                t(
                    "Saluran rasmi pengembangan akuakultur di TikTok yang berkongsi teknik pembenihan dan panduan kualiti air.",
                    "Active TikTok aquaculture extension channel sharing hatchery breeding techniques and water-quality guidance.",
                ),
            ),
            (
                "@ganu_reel.tv",
                t(
                    "Akaun berjangkauan tertinggi dalam rangkaian agensi TikTok (674 pautan)—berkesan untuk hebahan kesedaran pantas.",
                    "Highest-reach account in the TikTok agency network (674 links)—effective for rapid public awareness campaigns.",
                ),
            ),
            (
                "@roqisaif",
                t(
                    "Penghubung penternak muda yang sesuai dijadikan rakan kongsi hebahan nasihat RAS, benih dan makanan ikan.",
                    "Trusted young-farmer bridge ideal for co-sharing verified RAS, fingerling, and feed-management advisories.",
                ),
            ),
        ],
    }

    btn_label = t("BUKA PROFIL AWAM →", "OPEN PUBLIC PROFILE →")
    ref_parts = []
    for acc_name, desc_txt in ref_specs_by_role[role]:
        row = acct_lookup.get(acc_name)
        plat_raw = str(row["Platform"]) if row is not None else "Public"
        direct_url = str(row["Direct_Link"]) if row is not None else "#"
        acc_esc = html.escape(acc_name)
        plat_esc = html.escape(plat_raw.upper())
        url_esc = html.escape(direct_url, quote=True)
        role_meta = t("AKAUN DISAHKAN", "VERIFIED ACCOUNT")
        ref_parts.append(
            f'<div class="ref-account-card">'
            f'<div>'
            f'<div class="ref-account-meta">{plat_esc} / {role_meta}</div>'
            f'<div class="ref-account-name">{acc_esc}</div>'
            f'<p class="ref-account-desc">{desc_txt}</p>'
            f'</div>'
            f'<a class="ref-account-btn" href="{url_esc}" target="_blank" rel="noopener noreferrer">{btn_label}</a>'
            f'</div>'
        )
    st.html(f'<div class="ref-account-grid">{"".join(ref_parts)}</div>')

    # Step 4: Recommended Hashtags + 30-Second Visual Summary
    section_header(
        "04",
        t("Tanda Pagar Disyorkan & Ringkasan Visual 30 Saat", "Recommended Hashtags & 30-Second Visual Summary"),
        t(
            "Salin tanda pagar ini untuk carian atau hantaran anda, dan lihat carta ringkas 6 topik yang paling banyak dibincangkan.",
            "Copy these hashtags for your searches or posts, and scan the 6 most discussed aquaculture topics at a glance.",
        ),
    )

    hashtags_by_role = {
        "farmer": ["#tilapia", "#tilapiamerah", "#kolamkanvas", "#sistemras", "#benihikan", "#penternakmuda", "#dedakikan"],
        "supplier": ["#tilapiamerah", "#ikansegar", "#ikanborong", "#pembekalikan", "#bekalrestoran", "#masakansimple", "#makananikan"],
        "agency": ["#akuakultur", "#perikanan", "#mydof", "#benihikanairtawar", "#ppabukittinggi", "#ikanairtawar", "#cukupdanterjamin"],
    }
    role_tags = hashtags_by_role[role]

    c_ht, c_chart = st.columns([5, 7])
    with c_ht:
        chart_header(
            t("Tanda Pagar Disyorkan Untuk Peranan Anda", "Recommended Hashtags For Your Role"),
            t("Klik ikon salin pada kotak teks di bawah untuk menyalin semua tanda pagar serentak.", "Use the copy button in the box below to copy all hashtags in one click."),
        )
        chips_html = "".join(f'<span class="hashtag-chip">{html.escape(tag)}</span>' for tag in role_tags)
        st.html(f'<div class="hashtag-chip-row">{chips_html}</div>')
        st.code(" ".join(role_tags), language=None)
        ht_tip = t(
            "Gunakan 2–3 tanda pagar di atas semasa memuat naik video atau mencari pembekal dan bantuan teknikal tempatan.",
            "Include 2–3 of these hashtags when posting updates or searching for trusted local suppliers and technical tips.",
        )
        st.html(f'<p class="swiss-caption">{ht_tip}</p>')

    with c_chart:
        chart_header(
            t("6 Topik Utama Komuniti Tilapia (% Catatan)", "Top 6 Tilapia Community Topics (% of Posts)"),
            t("Ringkasan pantas 10,699 catatan awam: benih & jual beli paling tinggi, manakala panduan makanan ikan paling rendah.", "Quick snapshot of 10,699 public posts: fingerlings & trade lead, while fish feed advice lags behind."),
        )
        corpus_easy = data["corpus"]
        topic_specs = [
            ("T4_Seed_Trade_Pricing", t("Benih, Jual Beli & Harga", "Fingerlings, Trade & Prices")),
            ("T5_Culinary_Consumer_Demand", t("Resipi & Permintaan Pengguna", "Recipes & Consumer Demand")),
            ("T2_Water_Pond_RAS_Setup", t("Kualiti Air, Kolam & Tangki", "Water Quality, Ponds & Tanks")),
            ("T3_Disease_Mortality_Distress", t("Penyakit, Kematian & Masalah", "Disease, Mortality & Problems")),
            ("T6_Agency_Extension_Support", t("Bantuan Agensi & Kursus DOF", "Agency Help & DOF Courses")),
            ("T1_Feed_Input_Costs", t("Makanan Ikan (Pelet) & Kos", "Fish Feed (Pellets) & Costs")),
        ]
        t_rows = []
        for col_k, label_txt in topic_specs:
            pct_val = round(100.0 * float(corpus_easy[col_k].mean()), 2)
            cnt_val = int(corpus_easy[col_k].sum())
            t_rows.append({"Topic": label_txt, "Pct": pct_val, "Count": cnt_val})
        t_df = pd.DataFrame(t_rows).sort_values("Pct", ascending=True).reset_index(drop=True)
        n_rows = len(t_df)
        bar_colors = [ACCENT if i >= n_rows - 2 else CHART_DARK for i in range(n_rows)]
        unit_lbl = t("catatan", "posts")
        hover_lbls = [f"{r.Topic}: {r.Pct:.1f}% ({r.Count:,} {unit_lbl})" for r in t_df.itertuples()]

        fig_easy = go.Figure(
            go.Bar(
                x=t_df["Pct"],
                y=t_df["Topic"],
                orientation="h",
                marker_color=bar_colors,
                text=[f"{v:.1f}%" for v in t_df["Pct"]],
                textposition="outside",
                cliponaxis=False,
                hovertext=hover_lbls,
                hoverinfo="text",
            )
        )
        apply_swiss_plot(fig_easy, height=340, horizontal=True, legend_position="none")
        max_pct = float(t_df["Pct"].max()) if len(t_df) else 20.0
        fig_easy.update_xaxes(range=[0, max_pct * 1.28], title_text=t("% Catatan Awam", "% of Public Posts"), automargin=True)
        fig_easy.update_yaxes(title_text="", automargin=True)
        fig_easy.update_layout(margin=dict(t=16, b=44, l=10, r=42))
        st.plotly_chart(
            fig_easy,
            width="stretch",
            theme=None,
            config=PLOTLY_CONFIG,
            alt=t(
                "Carta bar mendatar 6 topik akuakultur tilapia mengikut peratusan catatan awam",
                "Horizontal bar chart of the 6 tilapia aquaculture topics by percentage of public posts",
            ),
        )


@st.cache_data
def load_preloaded():
    d = {}
    d["master"] = pd.read_csv(f"{DATA_DIR}/master_metrics.csv")
    d["base_net"] = pd.read_csv(f"{DATA_DIR}/base_network_metrics.csv")
    d["cbc_cov"] = pd.read_csv(f"{DATA_DIR}/cbc_coverage.csv")
    d["spearman"] = pd.read_csv(f"{DATA_DIR}/spearman_correlations.csv")
    d["hub_topics"] = pd.read_csv(f"{DATA_DIR}/top_hubs_topic_distress.csv")
    d["quarterly"] = pd.read_csv(f"{DATA_DIR}/quarterly_breakdown.csv")
    d["bridges61"] = pd.read_csv(f"{DATA_DIR}/multirole_bridges_61.csv")
    d["top_accounts"] = pd.read_csv(f"{DATA_DIR}/top_accounts_deep_dive.csv")
    d["hashtags"] = pd.read_csv(f"{DATA_DIR}/hashtags_role_quarter.csv")
    d["clustering"] = pd.read_csv(f"{DATA_DIR}/sna_clustering_coefficients.csv")
    d["silhouette"] = pd.read_csv(f"{DATA_DIR}/nlp_silhouette_index.csv")
    d["feed_audit"] = pd.read_csv(f"{DATA_DIR}/bahan_mentah_pellet_audit.csv")
    d["fb_anon"] = pd.read_csv(f"{DATA_DIR}/fb_anonymous_breakdown.csv")
    d["kedah"] = pd.read_csv(f"{DATA_DIR}/kedah_dof_spotlight.csv")
    d["corpus"] = pd.read_csv(f"{DATA_DIR}/tagged_corpus_slim.csv", dtype=str)
    for col in THEME_PATTERNS.keys():
        d["corpus"][col] = d["corpus"][col].astype(str).str.lower() == "true"
    d["corpus"]["is_distress"] = d["corpus"]["is_distress"].astype(str).str.lower() == "true"
    return d


@st.cache_data
def load_network_nodes(network_name: str):
    return pd.read_csv(f"{DATA_DIR}/enriched_nodes/{network_name}_nodes_proposal_enriched.csv")


# --- Sidebar (Public Institutional Navigation + Language Switcher) ---
with st.sidebar:
    if UUM_B64 and SULAM_B64:
        st.html(
            f'<div class="sb-logos">'
            f'<img class="logo-uum-sb" src="data:image/png;base64,{UUM_B64}" alt="Universiti Utara Malaysia logo">'
            f'<div class="sb-logo-sep"></div>'
            f'<img class="logo-sulam-sb" src="data:image/png;base64,{SULAM_B64}" alt="SULAM Service Learning Malaysia logo">'
            f'</div>'
        )
    st.html(
        f'<div class="swiss-kicker">{t("STISK3123 ANALITIK DATA MEDIA SOSIAL", "STISK3123 SOCIAL MEDIA DATA ANALYTICS")}</div>'
        f'<div class="sb-brand">{t("WAWASAN KOMUNITI TILAPIA", "TILAPIA COMMUNITY INSIGHTS")}</div>'
        '<hr class="rule-thick" style="margin: 14px 0 12px 0;">'
    )
    lang = st.segmented_control(
        t("BAHASA / LANGUAGE", "LANGUAGE / BAHASA"),
        options=["BM", "EN"],
        format_func=lambda x: "Bahasa Melayu (BM)" if x == "BM" else "English (EN)",
        required=True,
        key="lang",
        on_change=_on_lang_change,
        width="stretch",
    )
    mode = st.radio(
        t("RUANG KERJA", "WORKSPACE"),
        ["dashboard", "simple", "upload", "manual"],
        format_func=lambda m, _l=lang: {
            "dashboard": tl(_l, "Papan Pemuka Wawasan Komuniti", "Community Insights Dashboard"),
            "simple": tl(_l, "Mod Mudah: Penternak & Warga Emas", "Easy Mode: Farmers & Seniors"),
            "upload": tl(_l, "Analisis Data Anda Sendiri (CSV)", "Analyze Your Own Data (CSV)"),
            "manual": tl(_l, "Panduan Pengguna (BM / EN)", "User Manual (BM / EN)"),
        }[m],
        key="operating_mode",
    )
    large_text = st.toggle(
        t("Teks Besar / Mesra Warga Emas (A+)", "Large Text / Senior Friendly (A+)"),
        value=False,
        key="large_text",
        help=t(
            "Besarkan teks kepada 17–18px dengan kontras hitam pekat (#000000) dan jarak baris lebih luas di semua paparan.",
            "Enlarge text to 17–18px with high-contrast black ink (#000000) and generous line spacing across all workspaces.",
        ),
    )
    st.html(
        f"""
        <div class="sb-spec-head">{t("TENTANG PLATFORM INI", "ABOUT THIS PLATFORM")}</div>
        <div class="sb-spec">
            <strong>{t("Liputan:", "Coverage:")}</strong> {t("10,699 catatan &amp; komen awam", "10,699 public posts &amp; comments")}<br>
            <strong>{t("Platform:", "Platforms:")}</strong> TikTok (9,837) &amp; Facebook (862)<br>
            <strong>{t("Tempoh:", "Timeframe:")}</strong> Q1–Q4 2026<br>
            <strong>{t("Komuniti:", "Stakeholders:")}</strong> {t("Penternak, Industri &amp; Agensi", "Farmers, Industry &amp; Agencies")}<br>
            <strong>{t("Peta Visual:", "Visual Maps:")}</strong> {t("20 Paparan Rangkaian ForceAtlas2", "20 ForceAtlas2 Network Views")}
        </div>
        <div class="sb-spec-head">{t("INSTITUSI", "INSTITUTION")}</div>
        <div class="sb-spec">
            {t("Pusat Pengajian Pengkomputeran", "School of Computing")}<br>
            <strong>Universiti Utara Malaysia (UUM)</strong><br>
            Service Learning Malaysia (SULAM)
        </div>
        """
    )

# --- Global Large Text / Senior Accessibility CSS Override (A+) ---
if large_text:
    st.html(
        """
        <style>
        html, body, [class*="css"], .stApp {
            font-size: 18px !important;
            color: #000000 !important;
            line-height: 1.65 !important;
        }
        .stMarkdown, .stMarkdown p, .stMarkdown li,
        div[data-testid="stMarkdownContainer"] p,
        div[data-testid="stMarkdownContainer"] li,
        .swiss-lead, .swiss-explain, .swiss-note,
        .swiss-benefit-body, .manual-step-body, .manual-list, .manual-list li,
        .swiss-gloss-def, .alert-card-body, .ref-account-desc {
            font-size: 18px !important;
            line-height: 1.65 !important;
            color: #000000 !important;
        }
        .swiss-caption, .swiss-chart-sub, .swiss-kpi-sub,
        .swiss-benefit-meta, .gephi-meta, .sb-spec, .swiss-meta-row,
        .swiss-meta-k, .swiss-meta-v {
            font-size: 17px !important;
            line-height: 1.65 !important;
            color: #000000 !important;
        }
        .swiss-benefit-title, .manual-step-title, .alert-card-title,
        .ref-account-name, .gephi-title {
            font-size: 20px !important;
            line-height: 1.35 !important;
            color: #000000 !important;
        }
        .swiss-chart-title, .swiss-table-label, .swiss-kpi-code,
        .sb-spec-head, .swiss-brand-tag {
            font-size: 15px !important;
            color: #000000 !important;
        }
        .stMarkdown table, .stMarkdown th, .stMarkdown td,
        div[data-testid="stMarkdownContainer"] table {
            font-size: 17px !important;
            line-height: 1.65 !important;
            color: #000000 !important;
        }
        div[data-testid="stDataFrame"] {
            --gdg-base-font-style: 17px 'Helvetica Neue', 'Inter', Helvetica, Arial, sans-serif !important;
            --gdg-header-font-style: 700 16px 'Helvetica Neue', 'Inter', Helvetica, Arial, sans-serif !important;
        }
        .stTabs [data-baseweb="tab"],
        .stTabs [role="tab"],
        .stTabs [data-testid="stTab"],
        .stTabs [role="tab"] p,
        .stTabs [data-testid="stTab"] p {
            font-size: 16px !important;
            color: #000000 !important;
        }
        .stTabs [aria-selected="true"],
        .stTabs [aria-selected="true"] p {
            color: #004E89 !important;
        }
        div[role="radiogroup"] label p,
        div[data-baseweb="select"],
        div[data-baseweb="input"] input,
        div[data-testid="stSegmentedControl"] button,
        div[data-testid="stButtonGroup"] button,
        div[data-testid="stButtonGroup"] button p,
        button[data-variant="segmented_control"],
        button[data-variant="segmented_control"] p,
        .stButton > button,
        .stDownloadButton > button,
        div[data-testid="stExpander"] summary,
        div[data-testid="stExpander"] summary p,
        section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] p,
        section[data-testid="stSidebar"] div[role="radiogroup"] label p,
        section[data-testid="stSidebar"] label p,
        .stSelectbox label, .stSlider label, .stRadio label, .stMultiSelect label,
        .stTextInput label, .stFileUploader label, div[data-testid="stWidgetLabel"],
        div[data-testid="stWidgetLabel"] p,
        .hashtag-chip {
            font-size: 17px !important;
            line-height: 1.55 !important;
            color: #000000 !important;
        }
        .stButton > button[kind="primary"],
        .stButton > button[kind="primary"] p {
            color: #FFFFFF !important;
        }
        .ref-account-btn {
            font-size: 16.5px !important;
            color: #004E89 !important;
        }
        .ref-account-btn:hover {
            color: #FFFFFF !important;
        }
        .status-badge.danger {
            font-size: 14px !important;
            color: #B91C1C !important;
        }
        .status-badge.action {
            font-size: 14px !important;
            color: #004E89 !important;
        }
        </style>
        """
    )

# --- Top Institutional Logo Lockup + 12-Column Swiss Masthead ---
if UUM_B64 and SULAM_B64:
    st.html(
        f"""
        <div class="swiss-brand-bar">
            <div class="swiss-brand-logos">
                <img class="logo-uum-hdr" src="data:image/png;base64,{UUM_B64}" alt="Universiti Utara Malaysia">
                <div class="swiss-brand-sep"></div>
                <img class="logo-sulam-hdr" src="data:image/png;base64,{SULAM_B64}" alt="SULAM Service Learning Malaysia">
            </div>
            <div class="swiss-brand-tag">
                <strong>UNIVERSITI UTARA MALAYSIA</strong> / {t("PUSAT PENGAJIAN PENGKOMPUTERAN", "SCHOOL OF COMPUTING")}<br>
                SERVICE LEARNING MALAYSIA — UNIVERSITY FOR SOCIETY (SULAM)
            </div>
        </div>
        """
    )

st.html(
    f"""
    <div class="swiss-grid-12">
        <div class="swiss-col-8">
            <div class="swiss-kicker">{t("STISK3123 ANALITIK DATA MEDIA SOSIAL / INISIATIF UUM SULAM", "STISK3123 SOCIAL MEDIA DATA ANALYTICS / UUM SULAM INITIATIVE")}</div>
            <h1 class="swiss-h1" style="font-size: clamp(30px, 3.2vw, 46px); line-height: 1.06;">{t("PENGENALPASTIAN PEMPENGARUH BERASASKAN KOMUNITI DAN PENGLIBATAN PEMEGANG TARUH DALAM RANGKAIAN SOSIAL INDUSTRI TILAPIA", "COMMUNITY-BASED INFLUENCER IDENTIFICATION AND STAKEHOLDER ENGAGEMENT IN TILAPIA INDUSTRY SOCIAL NETWORKS")}</h1>
            <p class="swiss-lead">{t("Memetakan pihak yang berkongsi ilmu ternakan yang dipercayai, akaun yang menghubungkan komuniti penternak, komuniti industri dan komuniti agensi, serta cabaran praktikal—kualiti air, kematian ikan, harga dan kos makanan—yang dibincangkan oleh komuniti akuakultur tilapia di TikTok dan Facebook.", "Mapping who shares trusted farming knowledge, who connects separate stakeholder circles, and what practical challenges—water quality, fish mortality, pricing, and feed costs—the tilapia aquaculture community discusses across TikTok and Facebook.")}</p>
        </div>
        <div class="swiss-col-4">
            <div class="swiss-meta-row"><span class="swiss-meta-k">{t("Data Awam", "Public Data")}</span><span class="swiss-meta-v">{t("10,699 Catatan &amp; Komen (2026)", "10,699 Posts &amp; Comments (2026)")}</span></div>
            <div class="swiss-meta-row"><span class="swiss-meta-k">{t("Web Komuniti", "Community Web")}</span><span class="swiss-meta-v">{t("7,029 Akaun Aktif / 7,168 Pautan", "7,029 Active Accounts / 7,168 Links")}</span></div>
            <div class="swiss-meta-row"><span class="swiss-meta-k">{t("Atlas Rangkaian", "Network Atlas")}</span><span class="swiss-meta-v">{t("20 Peta Visual ForceAtlas2", "20 ForceAtlas2 Visual Maps")}</span></div>
            <div class="swiss-meta-row"><span class="swiss-meta-k">{t("Kaedah Teras", "Core Method")}</span><span class="swiss-meta-v">Community-Based Centrality (CbC)</span></div>
            <div class="swiss-meta-row"><span class="swiss-meta-k">{t("Inisiatif", "Initiative")}</span><span class="swiss-meta-v">{t("Projek Komuniti UUM SULAM", "UUM SULAM Community Project")}</span></div>
        </div>
    </div>
    <hr class="rule-thick">
    """
)

# ==============================================================================
# WORKSPACE 1: COMMUNITY INSIGHTS DASHBOARD (PRELOADED)
# ==============================================================================
if mode == "dashboard":
    data = load_preloaded()

    main_tab_labels = get_main_tab_labels(lang)
    if st.session_state.get("main_tabs") not in main_tab_labels:
        idx_m = min(max(0, int(st.session_state.get("active_main_tab_idx", 0))), len(main_tab_labels) - 1)
        st.session_state["main_tabs"] = main_tab_labels[idx_m]

    t1, t2, t3, t4, t5, t6 = st.tabs(
        main_tab_labels,
        key="main_tabs",
        on_change=_on_main_tab_change,
    )

    # ------------------------------------------------------------------
    # TAB 01: OVERVIEW & Q1-Q4 TEMPORAL DYNAMICS
    # ------------------------------------------------------------------
    with t1:
        swiss_kpi_row([
            (t("PERBINCANGAN AWAM", "PUBLIC DISCUSSIONS"), "10,699", "TikTok 9,837 | Facebook 862 (Q1–Q4)", True),
            (t("AKAUN AKTIF", "ACTIVE ACCOUNTS"), "7,029", t("7,168 pautan interaksi | 71.8% terhubung", "7,168 interaction links | 71.8% connected"), False),
            (t("KUMPULAN BERBEZA", "DISTINCT GROUPS"), "158", t("Pemisahan komuniti Q = 0.952", "Community separation Q = 0.952"), False),
            (t("PENGHUBUNG RENTAS PERANAN", "CROSS-ROLE BRIDGES"), "61", t("Akaun menghubungkan penternak, industri & agensi", "Accounts connecting farmers, industry & agencies"), True),
        ])

        st.html(
            f'<div class="swiss-note"><strong>{t("MAKSUDNYA UNTUK KOMUNITI — ", "WHAT THIS MEANS FOR THE COMMUNITY — ")}</strong>'
            f'{t("TikTok berfungsi seperti saluran siaran luas di mana ribuan penonton mengikuti pencipta kandungan individu, manakala Facebook berfungsi seperti bilik nasihat yang rapat (ketumpatan kumpulan 10x–45x lebih tinggi) di mana komuniti penternak menyelesaikan masalah kolam dan berjual beli benih. Merentasi kedua-dua platform, <strong>71.8%</strong> akaun aktif bersambung dalam satu jaringan yang disatukan oleh hanya <strong>61 akaun penghubung rentas peranan</strong>.", "TikTok works like a wide broadcast channel where thousands of viewers follow individual creators, while Facebook works like small, tightly knit advisory rooms (10x–45x higher group density) where farmers troubleshoot pond problems and trade fingerlings. Across both platforms, <strong>71.8%</strong> of active accounts link into one connected web held together by just <strong>61 cross-role bridge accounts</strong>.")}</div>'
        )

        with st.expander(t("PANDUAN: CARA MEMBACA METRIK DALAM PAPAN PEMUKA INI", "GUIDE: HOW TO READ THE METRICS IN THIS DASHBOARD"), key="glossary_expander"):
            st.html(
                f"""
                <div class="swiss-glossary">
                    <div class="swiss-gloss-item">
                        <div class="swiss-gloss-term">{t("Jangkauan Langsung (Degree)", "Direct Reach (Degree)")}</div>
                        <div class="swiss-gloss-def">{t("Mengira berapa banyak akaun berbeza yang mengulas atau membalas terus kepada sesuatu akaun. Mengenal pasti penyebar maklumat berkebolehlihatan tinggi.", "Counts how many different accounts directly commented on or replied to an account. Identifies high-visibility megaphones.")}</div>
                    </div>
                    <div class="swiss-gloss-item">
                        <div class="swiss-gloss-term">{t("Skor Penghubung (Betweenness)", "Bridge Score (Betweenness)")}</div>
                        <div class="swiss-gloss-def">{t("Mengukur kekerapan sesuatu akaun berada di laluan yang menyambungkan komuniti berbeza. Mengenal pasti penghubung penting antara kelompok terasing.", "Measures how often an account sits on the pathway linking separate communities. Identifies vital connectors between silos.")}</div>
                    </div>
                    <div class="swiss-gloss-item">
                        <div class="swiss-gloss-term">{t("Pengaruh Komuniti (CbC)", "Community Influence (CbC)")}</div>
                        <div class="swiss-gloss-def">{t("Community-Based Centrality menimbang pautan akaun mengikut saiz kumpulan yang dicapainya—menonjolkan rakan komuniti berimpak melebihi jumlah pengikut semata-mata.", "Community-Based Centrality weights an account's links by the size of the groups it reaches—surfacing impactful partners beyond raw follower count.")}</div>
                    </div>
                    <div class="swiss-gloss-item">
                        <div class="swiss-gloss-term">{t("Kedalaman Teras (K-Core)", "Core Depth (K-Core)")}</div>
                        <div class="swiss-gloss-def">{t("Menunjukkan sejauh mana akaun bertapak dalam kelompok teras yang paling aktif, membezakan pemimpin dipercayai rakan sejawat daripada catatan tular sementara.", "Shows how deeply embedded an account is in the tightest active inner circle, separating peer-trusted leaders from one-off viral posters.")}</div>
                    </div>
                    <div class="swiss-gloss-item">
                        <div class="swiss-gloss-term">{t("Pemisahan Kumpulan (Modulariti Q)", "Group Separation (Modularity Q)")}</div>
                        <div class="swiss-gloss-def">{t("Berjulat dari 0 hingga 1. Nilai melebihi 0.7 menunjukkan pulau perbincangan yang sangat terpisah di mana audiens kebanyakannya kekal dalam satu lingkaran sahaja.", "Ranges from 0 to 1. Values above 0.7 indicate strongly separated discussion islands where audiences mostly stay inside one creator's circle.")}</div>
                    </div>
                    <div class="swiss-gloss-item">
                        <div class="swiss-gloss-term">{t("Tekanan Akuakultur (Distress)", "Aquaculture Distress")}</div>
                        <div class="swiss-gloss-def">{t("Mengesan masalah ternakan mendesak dalam catatan awam—termasuk kematian ikan, penyakit, air keruh atau hanyir, serta kenaikan kos makanan pelet.", "Tracks urgent farming problems mentioned in public posts—including fish mortality, disease, murky/muddy water (hanyir), and rising pellet costs.")}</div>
                    </div>
                </div>
                """
            )

        section_header(
            "01",
            t(
                "Tren Suku Tahun — Bagaimana Aktiviti & Isu Berubah Merentasi Q1–Q4 2026",
                "Quarterly Trends — How Activity & Issues Shift Across Q1–Q4 2026",
            ),
            t(
                "Pemisahan data mengikut suku tahun menunjukkan aktiviti dalam talian berkembang lebih 6x dari Q1 ke Q4, manakala tekanan akuakultur memuncak ketara pada Q3 (6.09%).",
                "Separating the data by quarter shows that online activity grows more than 6x from Q1 to Q4, while urgent aquaculture distress peaks sharply in Q3 (6.09%).",
            ),
        )
        q_df = data["quarterly"]
        c_left, c_right = st.columns([6, 6])

        with c_left:
            chart_header(
                t("Pertumbuhan Rangkaian Suku Tahun (Akaun Aktif lwn. Pautan)", "Quarterly Network Growth (Active Accounts vs. Links)"),
                t("Akaun aktif berkembang daripada 508 pada Q1 kepada 3,242 pada Q4.", "Active accounts expand from 508 in Q1 to 3,242 in Q4."),
            )
            fig_q = go.Figure()
            fig_q.add_trace(go.Bar(x=q_df["Quarter"], y=q_df["SNA_Nodes"], name=t("Akaun Aktif", "Active Accounts"), marker_color=BLACK))
            fig_q.add_trace(go.Bar(x=q_df["Quarter"], y=q_df["SNA_Edges"], name=t("Pautan Interaksi", "Interaction Links"), marker_color=ACCENT))
            apply_swiss_plot(fig_q, height=340, legend_position="top")
            fig_q.update_layout(barmode="group", margin=dict(t=42, b=36, l=48, r=16))
            st.plotly_chart(
                fig_q,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt=t(
                    "Akaun aktif dan pautan interaksi suku tahun berkembang dari Q1 hingga Q4 2026",
                    "Quarterly active accounts and interaction links expanding from Q1 to Q4 2026",
                ),
            )

        with c_right:
            chart_header(
                t("Trajektori Topik & Tekanan Suku Tahun (% Catatan)", "Quarterly Topics & Distress Trajectory (% of Posts)"),
                t("Perbincangan kulinari mendahului Q1, benih/jualan mendahului Q2–Q4, dan tekanan memuncak pada Q3.", "Culinary chatter leads Q1, seed/trade leads Q2–Q4, and distress spikes in Q3."),
            )
            fig_qt = go.Figure()
            fig_qt.add_trace(go.Scatter(x=q_df["Quarter"], y=q_df["Seed_Trade_Pct"], mode="lines+markers", name=t("Benih/Jualan/Harga %", "Seed/Trade/Price %"), line=dict(color=ACCENT, width=2.6), marker=dict(symbol="circle", size=7)))
            fig_qt.add_trace(go.Scatter(x=q_df["Quarter"], y=q_df["Culinary_Pct"], mode="lines+markers", name=t("Kulinari/Permintaan %", "Culinary/Demand %"), line=dict(color=BLACK, width=2.2), marker=dict(symbol="square", size=7)))
            fig_qt.add_trace(go.Scatter(x=q_df["Quarter"], y=q_df["Water_RAS_Pct"], mode="lines+markers", name=t("Air/Kolam/RAS %", "Water/Pond/RAS %"), line=dict(color=CHART_DARK, width=2.0), marker=dict(symbol="diamond", size=7)))
            fig_qt.add_trace(go.Scatter(x=q_df["Quarter"], y=q_df["Distress_Pct"], mode="lines+markers", name=t("Tekanan Akuakultur %", "Aquaculture Distress %"), line=dict(color=ACCENT, width=2.4, dash="dot"), marker=dict(symbol="triangle-up", size=8)))
            apply_swiss_plot(fig_qt, height=340, legend_position="top")
            fig_qt.update_layout(margin=dict(t=64, b=36, l=44, r=16))
            st.plotly_chart(
                fig_qt,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt=t(
                    "Kekerapan suku tahun bagi jual beli benih, permintaan kulinari, kualiti air dan tekanan yang memuncak 6.09% pada Q3",
                    "Quarterly prevalence of seed trade, culinary demand, water quality, and distress peaking at 6.09% in Q3",
                ),
            )

        st.html(f'<div class="swiss-table-label">{t("JADUAL RINGKASAN SUKU TAHUN (Q1–Q4 2026)", "QUARTERLY SUMMARY TABLE (Q1–Q4 2026)")}</div>')
        q_disp = q_df[["Quarter", "Total_Items", "TT_Items", "FB_Items", "SNA_Nodes", "SNA_Edges", "Modularity_Q", "LCC_Pct", "Top_Degree_Hub", "Top_Betweenness_Bridge", "Distress_Pct", "Top_Domain_Theme"]].copy()
        q_disp.columns = [
            t("Suku", "Quarter"),
            t("Jumlah Item", "Total Items"),
            "TikTok",
            "Facebook",
            t("Akaun", "Accounts"),
            t("Pautan", "Links"),
            t("Pemisahan (Q)", "Separation (Q)"),
            t("Teras Terhubung %", "Connected Core %"),
            t("Hab Jangkauan Tertinggi", "Top Reach Hub"),
            t("Akaun Penghubung Tertinggi", "Top Bridge Account"),
            t("Tekanan %", "Distress %"),
            t("Topik Utama", "Leading Topic"),
        ]
        st.dataframe(q_disp, width="stretch", hide_index=True)

        section_header(
            "01B",
            t(
                "Ringkasan Rangkaian Merentasi Kesemua 10 Paparan Komuniti",
                "Network Summary Across All 10 Stakeholder Views",
            ),
            t(
                "Membandingkan skala, ketumpatan kumpulan, pemisahan komuniti dan pempengaruh komuniti teratas merentasi TikTok, Facebook dan paparan gabungan.",
                "Compares scale, group density, community separation, and top community influencers across TikTok, Facebook, and combined views.",
            ),
        )
        merged_master = data["master"].merge(
            data["clustering"][["network", "avg_clustering_coeff"]], on="network", how="left"
        ).merge(
            data["base_net"][["network", "largest_component_pct", "bridges_multi_role"]], on="network", how="left"
        )
        merged_master["Network View"] = merged_master["network"].map(get_network_public_name)
        m_disp = merged_master[["Network View", "nodes", "edges", "density", "modularity_Q", "avg_clustering_coeff", "largest_component_pct", "max_k_core", "bridges_multi_role", "top_cbc_account", "max_cbc"]].copy()
        m_disp.columns = [
            t("Paparan Rangkaian", "Network View"),
            t("Akaun", "Accounts"),
            t("Pautan", "Links"),
            t("Ketumpatan", "Density"),
            t("Pemisahan (Q)", "Separation (Q)"),
            t("Pengelompokan Setempat", "Local Clustering"),
            t("Teras Terhubung %", "Connected Core %"),
            t("Kedalaman Teras Maks", "Max Core Depth"),
            t("Penghubung Rentas Peranan", "Cross-Role Bridges"),
            t("Akaun CbC Tertinggi", "Top CbC Account"),
            t("Skor CbC Tertinggi", "Top CbC Score"),
        ]
        st.dataframe(m_disp, width="stretch", hide_index=True)

    # ------------------------------------------------------------------
    # TAB 02: GEPHI FORCEATLAS2 NETWORK MAPS
    # ------------------------------------------------------------------
    with t2:
        section_header(
            "02",
            t(
                "Peta Rangkaian Visual (Susun Atur ForceAtlas2)",
                "Visual Network Maps (ForceAtlas2 Layout)",
            ),
            t(
                "Setiap titik mewakili satu akaun dan setiap garis mewakili komen atau balasan. Kelompok berwarna sama menunjukkan komuniti yang berinteraksi rapat; label lebih besar menandakan akaun dengan jangkauan terluas (kiri) atau peranan penghubung terkuat antara kumpulan (kanan).",
                "Each dot represents an account and each line represents comments or replies. Clusters of the same color show communities that interact closely; larger labels highlight accounts with the widest reach (left) or strongest bridging role between groups (right).",
            ),
        )

        g_ctrl1, g_ctrl2 = st.columns([7, 5], vertical_alignment="bottom")
        sel_atlas = g_ctrl1.selectbox(
            t("PILIH PETA RANGKAIAN KOMUNITI", "SELECT STAKEHOLDER NETWORK MAP"),
            NETWORK_OPTIONS,
            index=0,
            key="atlas_network",
            format_func=lambda k, _l=lang: get_network_public_name(k, _l),
        )
        view_mode = g_ctrl2.segmented_control(
            t("MOD PAPARAN", "VIEW MODE"),
            ["side_by_side", "reach_only", "bridges_only"],
            format_func=lambda v, _l=lang: {
                "side_by_side": tl(_l, "Bersebelahan", "Side-by-Side"),
                "reach_only": tl(_l, "Jangkauan Sahaja", "Reach Only"),
                "bridges_only": tl(_l, "Penghubung Sahaja", "Bridges Only"),
            }[v],
            default="side_by_side",
            required=True,
            key="atlas_view_mode",
            width="stretch",
        ) or "side_by_side"

        info = GEPHI_CATALOG[sel_atlas]
        atlas_label = get_network_public_name(sel_atlas)
        atlas_summary = info["summary_bm"] if lang == "BM" else info["summary_en"]
        row_m = data["master"][data["master"]["network"] == sel_atlas].iloc[0]
        row_b = data["base_net"][data["base_net"]["network"] == sel_atlas].iloc[0]
        row_c = data["clustering"][data["clustering"]["network"] == sel_atlas].iloc[0]

        swiss_kpi_row([
            (t("AKAUN AKTIF", "ACTIVE ACCOUNTS"), f"{int(row_m['nodes']):,}", t(f"{int(row_m['edges']):,} pautan interaksi", f"{int(row_m['edges']):,} interaction links"), True),
            (t("PEMISAHAN KOMUNITI", "COMMUNITY SEPARATION"), f"{row_m['modularity_Q']:.3f}", t(f"{int(row_b['communities'])} kumpulan | Pengelompokan {row_c['avg_clustering_coeff']:.4f}", f"{int(row_b['communities'])} groups | Clustering {row_c['avg_clustering_coeff']:.4f}"), False),
            (t("TERAS TERHUBUNG", "CONNECTED CORE"), f"{row_b['largest_component_pct']}%", t(f"Lapisan teras terdalam (K-Core) = {int(row_m['max_k_core'])}", f"Deepest core layer (K-Core) = {int(row_m['max_k_core'])}"), False),
            (t("PEMPENGARUH UTAMA (CbC)", "TOP INFLUENCER (CbC)"), f"{row_m['max_cbc']:.2f}", f"{row_m['top_cbc_account']}", True),
        ])

        st.html(f'<p class="swiss-caption"><strong>{t("PEMERHATIAN UTAMA —", "KEY OBSERVATION —")}</strong> {atlas_summary}</p>')

        deg_path = os.path.join(GEPHI_DIR, info["deg_file"])
        btw_path = os.path.join(GEPHI_DIR, info["btw_file"])
        deg_code_disp = info["deg_code"].replace("MAP", "PETA") if lang == "BM" else info["deg_code"]
        btw_code_disp = info["btw_code"].replace("MAP", "PETA") if lang == "BM" else info["btw_code"]

        if view_mode == "side_by_side":
            gc1, gc2 = st.columns([6, 6])
            with gc1:
                st.html(
                    f'<div class="gephi-plate"><div class="gephi-tag">{deg_code_disp} / {t("PAPARAN JANGKAUAN LANGSUNG", "DIRECT REACH VIEW")}</div>'
                    f'<div class="gephi-title">{t("Saiz Mengikut Sambungan Langsung (Degree)", "Sized by Direct Connections (Degree)")}</div>'
                    f'<div class="gephi-meta">{t("Menunjukkan pihak yang menarik audiens pengulas langsung terbesar.", "Shows who attracts the largest direct audience of commenters.")}</div></div>'
                )
                st.image(deg_path, width="stretch", alt=t(f"Peta rangkaian {atlas_label} mengikut jangkauan langsung", f"{atlas_label} network map sized by direct reach"))
            with gc2:
                st.html(
                    f'<div class="gephi-plate"><div class="gephi-tag">{btw_code_disp} / {t("PAPARAN PENGHUBUNG STRUKTUR", "STRUCTURAL BRIDGE VIEW")}</div>'
                    f'<div class="gephi-title">{t("Saiz Mengikut Peranan Penghubung (Betweenness)", "Sized by Cross-Group Brokerage (Betweenness)")}</div>'
                    f'<div class="gephi-meta">{t("Menunjukkan pihak yang menyambungkan kluster berbeza yang jarang berinteraksi terus.", "Shows who connects separate clusters that rarely talk directly.")}</div></div>'
                )
                st.image(btw_path, width="stretch", alt=t(f"Peta rangkaian {atlas_label} mengikut peranan penghubung", f"{atlas_label} network map sized by bridging role"))
        elif view_mode == "reach_only":
            st.html(
                f'<div class="gephi-plate"><div class="gephi-tag">{deg_code_disp} / {t("PAPARAN LEBAR PENUH", "FULL-WIDTH VIEW")}</div>'
                f'<div class="gephi-title">{atlas_label} — {t("Jangkauan Langsung (Degree)", "Direct Reach (Degree)")}</div></div>'
            )
            st.image(deg_path, width="stretch", alt=t(f"Peta jangkauan penuh {atlas_label}", f"{atlas_label} full-width reach network map"))
        else:
            st.html(
                f'<div class="gephi-plate"><div class="gephi-tag">{btw_code_disp} / {t("PAPARAN LEBAR PENUH", "FULL-WIDTH VIEW")}</div>'
                f'<div class="gephi-title">{atlas_label} — {t("Penghubung Struktur (Betweenness)", "Structural Bridges (Betweenness)")}</div></div>'
            )
            st.image(btw_path, width="stretch", alt=t(f"Peta penghubung penuh {atlas_label}", f"{atlas_label} full-width bridge network map"))

        contact_sheet = st.expander(
            t("LAYARI SEMUA 20 PETA RANGKAIAN (GALERI LENGKAP)", "BROWSE ALL 20 NETWORK MAPS (COMPLETE GALLERY)"),
            on_change="rerun",
            key="gephi_contact_sheet",
        )
        if contact_sheet.open:
            with contact_sheet:
                for nk in NETWORK_OPTIONS:
                    gmeta = GEPHI_CATALOG[nk]
                    g_lbl = get_network_public_name(nk)
                    g_deg_code = gmeta["deg_code"].replace("MAP", "PETA") if lang == "BM" else gmeta["deg_code"]
                    g_btw_code = gmeta["btw_code"].replace("MAP", "PETA") if lang == "BM" else gmeta["btw_code"]
                    col_deg, col_btw = st.columns([6, 6])
                    with col_deg:
                        st.html(
                            f'<div class="gephi-plate"><div class="gephi-tag">{g_deg_code} / {t("JANGKAUAN LANGSUNG", "DIRECT REACH")}</div>'
                            f'<div class="gephi-title">{g_lbl}</div></div>'
                        )
                        st.image(
                            os.path.join(GEPHI_DIR, gmeta["deg_file"]),
                            width="stretch",
                            alt=t(f"Peta jangkauan langsung bagi {g_lbl}", f"Direct reach network map for {g_lbl}"),
                        )
                    with col_btw:
                        st.html(
                            f'<div class="gephi-plate"><div class="gephi-tag">{g_btw_code} / {t("PENGHUBUNG", "BRIDGES")}</div>'
                            f'<div class="gephi-title">{g_lbl}</div></div>'
                        )
                        st.image(
                            os.path.join(GEPHI_DIR, gmeta["btw_file"]),
                            width="stretch",
                            alt=t(f"Peta penghubung bagi {g_lbl}", f"Bridge network map for {g_lbl}"),
                        )

    # ------------------------------------------------------------------
    # TAB 03: KEY INFLUENCERS, CbC & CROSS-ROLE BRIDGES
    # ------------------------------------------------------------------
    with t3:
        section_header(
            "03",
            t(
                "Pempengaruh Utama Komuniti & Peranan Operasi",
                "Key Community Influencers & Operational Roles",
            ),
            t(
                "Teroka akaun yang mendahului jangkauan berbanding peranan penghubung, tapis mengikut peranan praktikal dalam rantaian nilai tilapia, dan klik mana-mana pautan profil untuk melihat akaun awam secara terus.",
                "Explore which accounts lead reach versus brokerage, filter by their practical role in the tilapia value chain, and click any profile link to inspect the public account directly.",
            ),
        )
        f1, f2, f3 = st.columns([5, 5, 2], vertical_alignment="bottom")
        sel_net = f1.selectbox(
            t("RANGKAIAN KOMUNITI", "STAKEHOLDER NETWORK"),
            NETWORK_OPTIONS,
            index=0,
            key="tab3_net",
            format_func=lambda k, _l=lang: get_network_public_name(k, _l),
        )
        rank_metric = f2.selectbox(
            t("SUSUN AKAUN MENGIKUT", "RANK ACCOUNTS BY"),
            ["cbc", "degree", "betweenness", "k_core", "eigenvector"],
            key="tab3_metric",
            format_func=lambda x, _l=lang: {
                "cbc": tl(_l, "Pengaruh Komuniti (CbC)", "Community Influence (CbC)"),
                "degree": tl(_l, "Jangkauan Langsung (Degree)", "Direct Reach (Degree)"),
                "betweenness": tl(_l, "Skor Penghubung (Betweenness)", "Bridge Score (Betweenness)"),
                "k_core": tl(_l, "Kedalaman Teras (K-Core)", "Core Depth (K-Core)"),
                "eigenvector": tl(_l, "Pengaruh Berhubung (Eigenvector)", "Connected Influence (Eigenvector)"),
            }[x],
        )
        top_n = f3.slider(t("BARIS", "ROWS"), 5, 50, 15, key="tab3_top_n")

        ndf = load_network_nodes(sel_net)
        roles_avail = ["__ALL__"] + sorted(ndf["operational_role"].dropna().unique().tolist())
        f4, f5 = st.columns([6, 6], vertical_alignment="bottom")
        sel_op = f4.selectbox(
            t("TAPIS MENGIKUT PERANAN PRAKTIKAL", "FILTER BY PRACTICAL ROLE"),
            roles_avail,
            key="tab3_op_role",
            format_func=lambda x, _l=lang: tl(_l, "Semua Peranan Praktikal", "All Operational Roles") if x == "__ALL__" else x,
        )
        acct_search = f5.text_input(
            t("CARI AKAUN (CTH. ROQISAIF, KEDAH, CHESAYANG)", "SEARCH ACCOUNT (E.G. ROQISAIF, KEDAH, CHESAYANG)"),
            value="",
            placeholder=t("Taip nama akaun...", "Type account name..."),
            key="tab3_account_search",
        )
        ndf_view = ndf[ndf["operational_role"] == sel_op].copy() if sel_op != "__ALL__" else ndf.copy()
        q_acct = acct_search.strip()
        if q_acct:
            ndf_view = ndf_view[ndf_view["Label"].astype(str).str.contains(q_acct, case=False, na=False, regex=False)]
        ndf_sorted = ndf_view.sort_values([rank_metric, "weighted_degree"], ascending=False)
        top_view = ndf_sorted.head(top_n)

        col_sc, col_tb = st.columns([5, 7])
        with col_sc:
            chart_header(
                t(f"Jangkauan lwn. Peranan Penghubung — {get_network_public_name(sel_net)}", f"Reach vs. Brokerage — {get_network_public_name(sel_net)}"),
                t("Saiz gelembung mencerminkan Pengaruh Komuniti (CbC). Akaun di bahagian lebih atas bertindak sebagai penghubung lebih kuat antara kelompok terpisah.", "Bubble size reflects Community Influence (CbC). Accounts higher up act as stronger bridges between separate circles."),
            )
            if len(ndf_view) == 0:
                q_esc = html.escape(q_acct)
                no_match_msg = t(
                    f"Tiada akaun sepadan dengan carian \"<strong>{q_esc}</strong>\" dalam rangkaian dan peranan yang dipilih. Cuba kosongkan kotak carian atau pilih \"Semua Peranan Praktikal\".",
                    f"No accounts matched \"<strong>{q_esc}</strong>\" in the selected network and role. Try clearing the search box or choosing \"All Operational Roles\".",
                )
                st.html(f'<div class="swiss-note">{no_match_msg}</div>')
            else:
                scatter_df = ndf_sorted.head(60)
                scatter_kwargs = dict(
                    x="degree",
                    y="betweenness",
                    color="operational_role",
                    symbol="operational_role",
                    hover_name="Label",
                    hover_data=["k_core", "cbc", "weighted_degree"],
                    color_discrete_sequence=[ACCENT, BLACK, CHART_DARK, CHART_MID],
                )
                if (scatter_df["cbc"].fillna(0) > 0).any():
                    scatter_kwargs["size"] = "cbc"
                fig_sc = px.scatter(scatter_df, **scatter_kwargs)
                fig_sc.update_traces(marker=dict(line=dict(width=1, color=BLACK), opacity=0.9))
                apply_swiss_plot(fig_sc, height=430, legend_position="bottom")
                fig_sc.update_layout(
                    xaxis_title=t("Jangkauan Langsung (Degree)", "Direct Reach (Degree)"),
                    yaxis_title=t("Skor Penghubung (Betweenness)", "Bridge Score (Betweenness)"),
                    legend=dict(orientation="h", yanchor="top", y=-0.22, x=0, xanchor="left", font=dict(size=11.2, color=INK_BODY)),
                    margin=dict(t=16, b=118, l=52, r=18),
                )
                st.plotly_chart(
                    fig_sc,
                    width="stretch",
                    theme=None,
                    config=PLOTLY_CONFIG,
                    alt=t(
                        f"Carta serakan jangkauan berbanding skor penghubung bagi {get_network_public_name(sel_net)}",
                        f"Scatter plot of direct reach versus bridge score for {get_network_public_name(sel_net)}",
                    ),
                )

        with col_tb:
            if q_acct or sel_op != "__ALL__":
                tbl_hdr = t(
                    f"MEMAPARKAN {len(top_view)} DARIPADA {len(ndf_sorted):,} AKAUN DITAPIS",
                    f"SHOWING {len(top_view)} OF {len(ndf_sorted):,} FILTERED ACCOUNTS",
                )
            else:
                tbl_hdr = t(f"{len(top_view)} AKAUN TERATAS", f"TOP {len(top_view)} ACCOUNTS")
            st.html(f'<div class="swiss-table-label">{tbl_hdr} — {get_network_public_name(sel_net).upper()}</div>')
            export_cols = ["Label", "platform", "operational_role", "degree", "betweenness", "k_core", "cbc", "key_influencer", "direct_link"]
            st.dataframe(
                top_view[export_cols],
                width="stretch",
                hide_index=True,
                height=395,
                column_config={
                    "Label": t("Akaun", "Account"),
                    "platform": "Platform",
                    "operational_role": t("Peranan Praktikal", "Practical Role"),
                    "degree": t("Jangkauan", "Reach"),
                    "k_core": t("Kedalaman Teras", "Core Depth"),
                    "key_influencer": t("Pempengaruh Utama", "Key Influencer"),
                    "direct_link": st.column_config.LinkColumn(t("Profil", "Profile"), display_text=t("Buka", "Open")),
                    "cbc": st.column_config.NumberColumn("CbC", format="%.2f"),
                    "betweenness": st.column_config.NumberColumn(t("Skor Penghubung", "Bridge Score"), format="%.4f"),
                },
            )
            export_df = ndf_sorted[export_cols]
            st.download_button(
                t("MUAT TURUN SENARAI DITAPIS (CSV)", "DOWNLOAD FILTERED LIST (CSV)"),
                data=export_df.to_csv(index=False).encode("utf-8"),
                file_name=f"tilapia_filtered_accounts_{sel_net}.csv",
                mime="text/csv",
                key="tab3_export_filtered_csv",
                disabled=(len(export_df) == 0),
            )
            exp_cap = t(
                f"Mengeksport {len(export_df):,} akaun ditapis (termasuk pautan profil awam).",
                f"Exports {len(export_df):,} filtered accounts (including public profile links).",
            )
            st.html(f'<p class="swiss-caption" style="margin-top:6px;">{exp_cap}</p>')

        section_header(
            "03B",
            t(
                "Mengapa Community-Based Centrality (CbC) Penting",
                "Why Community-Based Centrality (CbC) Matters",
            ),
            t(
                "Penyiar popular tidak semestinya penghubung komuniti terbaik. Menggabungkan pelbagai metrik kesentralan dengan CbC mencapai lebih banyak komuniti berbeza berbanding bergantung pada saiz audiens semata-mata.",
                "Popular broadcasters are not always the best community connectors. Combining multiple centrality metrics with CbC reaches more distinct communities than relying on audience size alone.",
            ),
        )
        v1, v2 = st.columns([6, 6])
        with v1:
            all_n = load_network_nodes("10_ALL_TT_FB")
            c_cols = ["weighted_degree", "betweenness", "eigenvector", "k_core", "cbc"]
            c_lbls = [
                t("Jangkauan Berwajaran", "Weighted Reach"),
                t("Skor Penghubung", "Bridge Score"),
                "Eigenvector",
                t("Kedalaman Teras", "Core Depth"),
                "CbC",
            ]
            corr_m = all_n[c_cols].corr(method="spearman").round(3)
            corr_m.index = c_lbls
            corr_m.columns = c_lbls
            fig_sp = px.imshow(corr_m, text_auto=True, color_continuous_scale=SWISS_SEQ_SCALE, zmin=0, zmax=1)
            chart_header(
                t("Sejauh Mana Kebebasan Metrik Pengaruh? (Korelasi Spearman)", "How Independent Are the Influence Metrics? (Spearman Correlation)"),
                t("Korelasi rendah antara Jangkauan dan CbC (0.171) mengesahkan setiap metrik menangkap jenis pemimpin yang berbeza.", "Low correlation between Reach and CbC (0.171) confirms each metric captures a different type of leader."),
            )
            apply_swiss_plot(fig_sp, height=370, legend_position="none")
            fig_sp.update_layout(yaxis=dict(showgrid=False, automargin=True), xaxis=dict(automargin=True), margin=dict(t=16, b=40, l=16, r=16))
            st.plotly_chart(
                fig_sp,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt=t(
                    "Peta haba korelasi Spearman antara lima metrik pengaruh rangkaian",
                    "Spearman correlation heatmap across five network influence metrics",
                ),
            )

        with v2:
            cov20 = data["cbc_cov"][
                (data["cbc_cov"]["k"] == 20)
                & (data["cbc_cov"]["network"].isin(["01_TT_Penternak", "02_TT_Industri", "03_TT_Agensi", "06_FB_Agensi", "10_ALL_TT_FB"]))
            ].copy()
            cov20["Network"] = cov20["network"].map({
                "01_TT_Penternak": t("TT Penternak", "TT Farmers"),
                "02_TT_Industri": t("TT Industri", "TT Industry"),
                "03_TT_Agensi": t("TT Agensi", "TT Agencies"),
                "06_FB_Agensi": t("FB Agensi", "FB Agencies"),
                "10_ALL_TT_FB": t("Semua Digabungkan", "All Combined"),
            })
            lbl_reach = t("Jangkauan Global", "Global Reach")
            lbl_cbc = "CbC"
            lbl_btw = t("Skor Penghubung", "Bridge Score")
            lbl_method = t("Kaedah", "Method")
            lbl_reached = t("% Dicapai", "% Reached")
            cov20[lbl_reach] = (100 * cov20["deg_comms_1hop"] / cov20["total_communities"]).round(1)
            cov20[lbl_cbc] = (100 * cov20["cbc_comms_1hop"] / cov20["total_communities"]).round(1)
            cov20[lbl_btw] = (100 * cov20["btw_comms_1hop"] / cov20["total_communities"]).round(1)
            cov_melt = cov20.melt(
                id_vars="Network",
                value_vars=[lbl_reach, lbl_cbc, lbl_btw],
                var_name=lbl_method,
                value_name=lbl_reached,
            )
            fig_cov = px.bar(
                cov_melt,
                x="Network",
                y=lbl_reached,
                color=lbl_method,
                barmode="group",
                text=lbl_reached,
                color_discrete_sequence=[BLACK, ACCENT, CHART_MID],
            )
            fig_cov.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            chart_header(
                t("Perbandingan Capaian Komuniti — 20 Akaun Teratas (% Kumpulan Dicapai)", "Community Reach Comparison — Top-20 Seeds (% Groups Reached)"),
                t("Merentasi keseluruhan ekosistem, CbC mencapai 23.4% komuniti (37 kumpulan), mendahului Jangkauan Global (22.8%).", "Across the full ecosystem, CbC reaches 23.4% of communities (37 groups), ahead of Global Reach (22.8%)."),
            )
            apply_swiss_plot(fig_cov, height=370, legend_position="top")
            fig_cov.update_layout(yaxis_range=[0, 118], xaxis_title="", margin=dict(t=44, b=36, l=44, r=16))
            st.plotly_chart(
                fig_cov,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt=t(
                    "Perbandingan peratusan komuniti yang dicapai oleh Jangkauan Global, CbC dan Skor Penghubung",
                    "Comparison of percentage of communities reached by Global Reach, CbC, and Bridge Score",
                ),
            )

        section_header(
            "03C",
            t(
                "Direktori Kesemua 61 Akaun Penghubung Rentas Peranan",
                "Directory of All 61 Cross-Role Bridge Accounts",
            ),
            t(
                "Kesemua 61 akaun ini menyertai secara aktif dalam dua atau lebih lingkaran komuniti (penternak, industri dan agensi), membawa maklumat praktikal merentasi sempadan kumpulan.",
                "These 61 accounts actively participate across two or more stakeholder circles (farmers, industry, and agencies), carrying practical information across group boundaries.",
            ),
        )
        br_roles = sorted(data["bridges61"]["Roles_Bridged"].unique().tolist())
        br_filter = st.multiselect(
            t("TAPIS MENGIKUT PERANAN KOMUNITI YANG DISAMBUNGKAN", "FILTER BY STAKEHOLDER ROLES CONNECTED"),
            br_roles,
            default=br_roles,
            key="tab3_bridges_filter",
        )
        br_sub = data["bridges61"][data["bridges61"]["Roles_Bridged"].isin(br_filter)]
        st.dataframe(
            br_sub[["Rank", "Account", "Platform", "Account_Type", "Roles_Bridged", "Degree", "Betweenness", "Dominant_Theme", "Sample_Quote_What_They_Say", "Direct_Link"]],
            width="stretch",
            hide_index=True,
            column_config={
                "Rank": t("Kedudukan", "Rank"),
                "Account": t("Akaun", "Account"),
                "Account_Type": t("Jenis", "Type"),
                "Roles_Bridged": t("Peranan Disambungkan", "Roles Connected"),
                "Degree": t("Jangkauan", "Reach"),
                "Betweenness": st.column_config.NumberColumn(t("Skor Penghubung", "Bridge Score"), format="%.4f"),
                "Dominant_Theme": t("Topik Utama", "Primary Topic"),
                "Sample_Quote_What_They_Say": t("Contoh Komen / Catatan Awam", "Sample Public Comment / Post"),
                "Direct_Link": st.column_config.LinkColumn(t("Profil", "Profile"), display_text=t("Buka", "Open")),
            },
        )

        fb_anon_exp = st.expander(
            t("NOTA TENTANG PESERTA KUMPULAN FACEBOOK TANPA NAMA (6 CATATAN / BALASAN)", "NOTE ON ANONYMOUS FACEBOOK GROUP PARTICIPANTS (6 POSTS / REPLIES)"),
            on_change="rerun",
            key="fb_anon_expander",
        )
        if fb_anon_exp.open:
            with fb_anon_exp:
                fb_anon_note = t(
                    'Sebahagian penternak menggunakan ciri "Siaran Tanpa Nama" Facebook apabila bertanyakan soalan sensitif (seperti menghilangkan rasa <em>hanyir</em>) atau menyemak margin harga borong. Setiap peserta tanpa nama dinomborkan berasingan supaya individu berbeza tidak sekali-kali digabungkan.',
                    'Some farmers use Facebook\'s built-in "Anonymous Post" feature when asking sensitive troubleshooting questions (such as eliminating muddy <em>hanyir</em> taste) or checking wholesale pricing margins. Each anonymous poster is numbered separately so different people are never merged together.',
                )
                st.html(f'<p class="swiss-explain">{fb_anon_note}</p>')
                st.dataframe(
                    data["fb_anon"][["Anonymous_Label", "Stakeholder_Role", "Account_Type", "Degree", "Quarter", "Facebook_Group", "Comments_Received", "Exact_Text", "Direct_Post_URL"]],
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "Anonymous_Label": t("Label Tanpa Nama", "Anonymous Label"),
                        "Stakeholder_Role": t("Peranan Komuniti", "Stakeholder Role"),
                        "Account_Type": t("Jenis Akaun", "Account Type"),
                        "Degree": t("Jangkauan", "Degree"),
                        "Quarter": t("Suku", "Quarter"),
                        "Facebook_Group": t("Kumpulan Facebook", "Facebook Group"),
                        "Comments_Received": t("Komen Diterima", "Comments Received"),
                        "Exact_Text": t("Teks Sebenar", "Exact Text"),
                        "Direct_Post_URL": st.column_config.LinkColumn(t("Pautan Catatan", "Post Link"), display_text=t("Lihat Catatan", "View Post")),
                    },
                )

    # ------------------------------------------------------------------
    # TAB 04: TOPICS, CHALLENGES & FEED AUDIT
    # ------------------------------------------------------------------
    with t4:
        section_header(
            "04",
            t(
                "Perkara yang Dibincangkan Komuniti — Topik & Cabaran Mendesak",
                "What the Community Talks About — Topics & Urgent Challenges",
            ),
            t(
                "Analisis ke atas 10,699 catatan berbahasa Melayu dan Inggeris menunjukkan pembahagian tujuan yang jelas: Facebook membawa perbincangan teknikal ternakan dan pembekal, manakala TikTok memacu permintaan resipi pengguna.",
                "Analyzing 10,699 Malay and English posts reveals a clear division of purpose: Facebook carries technical farming and supplier trade, while TikTok drives consumer recipe demand.",
            ),
        )
        t4_badge_hi = t("AMARAN TINGGI", "HIGH ALERT")
        t4_badge_act = t("TINDAKAN", "ACTION")
        t4_c1_title = t("Tekanan Facebook (~3x TikTok 3.82%)", "Facebook Distress (~3x TikTok 3.82%)")
        t4_c1_body = t(
            "Kadar aduan kematian ikan, penyakit dan kualiti air jauh lebih tertumpu di Facebook (10.90%) berbanding TikTok (3.82%).",
            "Urgent reports of fish mortality, disease, and water-quality issues concentrate heavily on Facebook (10.90%) versus TikTok (3.82%).",
        )
        t4_c2_title = t("Puncak Tekanan Bermusim Q3", "Q3 Seasonal Distress Peak")
        t4_c2_body = t(
            "Tekanan akuakultur memuncak pada suku ketiga (Q3: 6.09%)—jadikan tempoh sebelum Q3 sebagai fasa hebahan pencegahan utama.",
            "Aquaculture distress peaks sharply in Q3 (6.09%)—making pre-Q3 outreach the critical window for preventive advisories.",
        )
        t4_c3_title = t("Bebenang Agensi &amp; Bahan Mentah Pelet", "Agency Threads &amp; Pellet Raw Materials (Bahan Mentah)")
        t4_c3_body = t(
            "Bebenang agensi merekodkan tekanan 7.44%, manakala 0 direktori awam menyenaraikan sumber bahan mentah pelet untuk penternak kecil.",
            "Agency-linked threads record 7.44% distress, while 0 public directories explain where smallholders can source pellet raw materials (bahan mentah).",
        )
        st.html(
            f"""
            <div class="alert-card-grid">
                <div class="alert-card high-alert">
                    <span class="status-badge danger">{t4_badge_hi}</span>
                    <div class="alert-card-stat">10.90%</div>
                    <div class="alert-card-title">{t4_c1_title}</div>
                    <p class="alert-card-body">{t4_c1_body}</p>
                </div>
                <div class="alert-card high-alert">
                    <span class="status-badge danger">{t4_badge_hi}</span>
                    <div class="alert-card-stat">6.09%</div>
                    <div class="alert-card-title">{t4_c2_title}</div>
                    <p class="alert-card-body">{t4_c2_body}</p>
                </div>
                <div class="alert-card action-card">
                    <span class="status-badge action">{t4_badge_act}</span>
                    <div class="alert-card-stat">7.44% | 0</div>
                    <div class="alert-card-title">{t4_c3_title}</div>
                    <p class="alert-card-body">{t4_c3_body}</p>
                </div>
            </div>
            """
        )
        corpus = data["corpus"]
        theme_keys = list(THEME_PATTERNS.keys())
        theme_labels = [
            THEME_DISPLAY_BM.get(THEME_PATTERNS[k][0], THEME_PATTERNS[k][0]) if lang == "BM" else THEME_PATTERNS[k][0]
            for k in theme_keys
        ]

        n1, n2 = st.columns([6, 6])
        with n1:
            plat_ct = corpus.groupby("platform")[theme_keys].mean() * 100
            plat_ct.columns = theme_labels
            lbl_theme = t("Topik", "Theme")
            lbl_pct = t("% Item", "% of Items")
            plat_m = plat_ct.reset_index().melt(id_vars="platform", var_name=lbl_theme, value_name=lbl_pct)
            fig_tp = px.bar(
                plat_m,
                y=lbl_theme,
                x=lbl_pct,
                color="platform",
                barmode="group",
                orientation="h",
                color_discrete_map={"Facebook": ACCENT, "TikTok": BLACK},
            )
            chart_header(
                t("Topik Perbincangan — Facebook lwn. TikTok (%)", "Discussion Topics — Facebook vs. TikTok (%)"),
                t("Hampir separuh catatan Facebook membincangkan benih & jual beli (47.1%); TikTok mendahului permintaan kulinari (15.1%).", "Nearly half of Facebook posts discuss fingerlings & trade (47.1%); TikTok leads in culinary demand (15.1%)."),
            )
            apply_swiss_plot(fig_tp, height=360, horizontal=True, legend_position="top")
            max_tp = float(plat_m[lbl_pct].max()) if len(plat_m) else 50.0
            fig_tp.update_layout(
                yaxis=dict(categoryorder="total ascending", automargin=True, title_text=""),
                xaxis=dict(range=[0, max_tp * 1.15], automargin=True),
                margin=dict(t=44, b=40, l=10, r=24),
            )
            st.plotly_chart(
                fig_tp,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt=t(
                    "Carta bar perbandingan topik perbincangan antara Facebook dan TikTok",
                    "Grouped bar chart comparing discussion topics between Facebook and TikTok",
                ),
            )

        with n2:
            dist_ct = pd.crosstab(corpus["platform"], corpus["distress_sentiment"], normalize="index") * 100
            lbl_lvl = t("Tahap", "Level")
            lbl_pct_d = t("% Item", "% of Items")
            dist_m = dist_ct[["High Distress", "Moderate Distress"]].reset_index().melt(
                id_vars="platform", var_name=lbl_lvl, value_name=lbl_pct_d
            )
            if lang == "BM":
                dist_m[lbl_lvl] = dist_m[lbl_lvl].map(lambda c: DISTRESS_DISPLAY_BM.get(c, c))
                dist_colors = {
                    DISTRESS_DISPLAY_BM["High Distress"]: ACCENT,
                    DISTRESS_DISPLAY_BM["Moderate Distress"]: CHART_LIGHT,
                }
            else:
                dist_colors = {
                    "High Distress": ACCENT,
                    "Moderate Distress": CHART_LIGHT,
                }
            fig_ds = px.bar(
                dist_m,
                x="platform",
                y=lbl_pct_d,
                color=lbl_lvl,
                barmode="stack",
                text=lbl_pct_d,
                color_discrete_map=dist_colors,
            )
            fig_ds.update_traces(texttemplate="%{text:.1f}%", textposition="inside")
            chart_header(
                t("Cabaran Ternakan Mendesak (Kadar Tekanan Mengikut Platform)", "Urgent Farming Challenges (Distress Rate by Platform)"),
                t("Tekanan ternakan hampir 3x lebih tinggi di Facebook (10.9%) berbanding di TikTok (3.8%).", "Farming distress is nearly 3x higher on Facebook (10.9%) than on TikTok (3.8%)."),
            )
            apply_swiss_plot(fig_ds, height=360, legend_position="top")
            fig_ds.update_layout(xaxis_title="", margin=dict(t=44, b=36, l=44, r=16))
            st.plotly_chart(
                fig_ds,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt=t(
                    "Kadar tekanan akuakultur mengikut platform yang menunjukkan Facebook hampir 3x lebih tinggi daripada TikTok",
                    "Aquaculture distress rate by platform showing Facebook nearly 3x higher than TikTok",
                ),
            )

        takeaway_head = t("APA MAKSUD INI? — ", "WHAT THIS MEANS — ")
        takeaway_body = t(
            "TikTok paling kuat untuk menarik minat resipi dan pengguna (15.1%), manakala Facebook menumpukan perbincangan teknikal, jual beli benih (47.1%) dan hampir 3x lebih banyak aduan masalah mendesak (10.90% berbanding 3.82% di TikTok). Bagi pegawai DOF dan pembekal, memantau kumpulan Facebook sebelum Q3 ialah cara terpantas mengesan risiko kematian ikan dan kekurangan bekalan lebih awal.",
            "TikTok excels at consumer recipe demand (15.1%), while Facebook carries technical trade (47.1%) and nearly 3x higher urgent distress (10.90% vs. 3.82% on TikTok). For DOF officers and suppliers, monitoring Facebook groups ahead of Q3 is the fastest early-warning channel for spotting fish mortality risks and input shortages.",
        )
        st.html(f'<div class="swiss-note"><strong>{takeaway_head}</strong>{takeaway_body}</div>')

        hm_df = data["hub_topics"].set_index("Account")[["Feed & Costs", "Water/Pond/RAS", "Disease/Distress", "Seed/Trade/Price", "Culinary/Demand", "Agency/Extension", "Distress_Pct"]].copy()
        if lang == "BM":
            hm_df.rename(
                columns={
                    "Feed & Costs": "Makanan & Kos",
                    "Water/Pond/RAS": "Air/Kolam/RAS",
                    "Disease/Distress": "Penyakit/Tekanan",
                    "Seed/Trade/Price": "Benih/Jualan/Harga",
                    "Culinary/Demand": "Kulinari/Permintaan",
                    "Agency/Extension": "Agensi/Pengembangan",
                    "Distress_Pct": "Tekanan %",
                },
                inplace=True,
            )
            hm_df.index.name = "Akaun"
        else:
            hm_df.rename(columns={"Distress_Pct": "Distress %"}, inplace=True)
        fig_hm = px.imshow(hm_df, text_auto=".1f", aspect="auto", color_continuous_scale=SWISS_SEQ_SCALE)
        chart_header(
            t("Perkara yang Dibincangkan oleh Hab Utama Komuniti (% Perbincangan Setiap Hab)", "What Top Community Hubs Actually Discuss (% of Each Hub's Threads)"),
            t("Petak biru lebih gelap menunjukkan pengkhususan setiap akaun—daripada permintaan kulinari (@chesayang_kitchen) hingga nasihat kolam/makanan (@roqisaif) dan pengembangan komuniti agensi.", "Darker blue cells show each account's specialty—from culinary demand (@chesayang_kitchen) to pond/feed advice (@roqisaif) and agency extension."),
        )
        apply_swiss_plot(fig_hm, height=420, legend_position="none")
        fig_hm.update_layout(yaxis=dict(showgrid=False, automargin=True), xaxis=dict(automargin=True), margin=dict(t=16, b=44, l=16, r=16))
        st.plotly_chart(
            fig_hm,
            width="stretch",
            theme=None,
            config=PLOTLY_CONFIG,
            alt=t(
                "Peta haba peratusan topik dan tekanan bagi hab utama komuniti",
                "Heatmap of topic and distress percentages for top community hubs",
            ),
        )

        c_sil, c_ht = st.columns([5, 7])
        with c_sil:
            fig_sil = go.Figure()
            fig_sil.add_trace(go.Scatter(x=data["silhouette"]["k_clusters"], y=data["silhouette"]["silhouette_euclidean"], mode="lines+markers", name=t("Skor Euclidean (Memuncak pada 6)", "Euclidean Score (Peaks at 6)"), line=dict(color=ACCENT, width=2.5), marker=dict(symbol="circle", size=7)))
            fig_sil.add_trace(go.Scatter(x=data["silhouette"]["k_clusters"], y=data["silhouette"]["silhouette_cosine"], mode="lines+markers", name=t("Skor Kosinus", "Cosine Score"), line=dict(color=BLACK, width=2.2), marker=dict(symbol="square", size=7)))
            chart_header(
                t("Semakan Kualiti Pengelompokan Topik (Indeks Siluet)", "Topic Grouping Quality Check (Silhouette Index)"),
                t("Puncak pada k = 6 mengesahkan enam kategori topik akuakultur kami padan dengan data.", "A peak at k = 6 confirms our six aquaculture topic categories fit the data cleanly."),
            )
            apply_swiss_plot(fig_sil, height=330, legend_position="top")
            fig_sil.update_layout(xaxis_title=t("Bilangan Kumpulan Topik (k)", "Number of Topic Groups (k)"), yaxis_title=t("Skor Siluet", "Silhouette Score"), margin=dict(t=52, b=42, l=48, r=16))
            st.plotly_chart(
                fig_sil,
                width="stretch",
                theme=None,
                config=PLOTLY_CONFIG,
                alt=t(
                    "Indeks siluet yang memuncak pada k sama dengan 6 kumpulan topik",
                    "Silhouette index peaking at k equals 6 topic groups",
                ),
            )

        with c_ht:
            st.html(f'<div class="swiss-table-label">{t("TANDA PAGAR PALING KERAP DIGUNAKAN MENGIKUT KUMPULAN &amp; SUKU TAHUN (TIKTOK)", "MOST USED HASHTAGS BY STAKEHOLDER GROUP &amp; QUARTER (TIKTOK)")}</div>')
            ht_disp = data["hashtags"].copy()
            ht_disp.columns = [
                t("Kumpulan Komuniti", "Stakeholder Group"),
                t("Suku", "Quarter"),
                t("Bilangan Tanda Pagar", "Hashtag Count"),
                t("5 Tanda Pagar Teratas", "Top 5 Hashtags"),
            ]
            st.dataframe(ht_disp, width="stretch", hide_index=True, height=300)

        st.html(f'<div class="swiss-table-label">{t("TANDA PAGAR YANG DIGUNAKAN OLEH PEMPENGARUH UTAMA KOMUNITI (DENGAN PAUTAN TERUS)", "HASHTAGS USED BY TOP COMMUNITY INFLUENCERS (WITH DIRECT LINKS)")}</div>')
        inf_ht = data["top_accounts"][["Account", "Platform", "Operational_Role", "CbC", "Top_Themes", "Top_Hashtags", "Direct_Link"]].copy()
        inf_ht["Top_Hashtags"] = inf_ht["Top_Hashtags"].fillna(t("Tiada tanda pagar dalam kapsyen (kapsyen sahaja / laman FB)", "No hashtags in captions (caption-only / FB page)"))
        st.dataframe(
            inf_ht,
            width="stretch",
            hide_index=True,
            height=340,
            column_config={
                "Account": t("Akaun", "Account"),
                "Operational_Role": t("Peranan Praktikal", "Practical Role"),
                "CbC": st.column_config.NumberColumn("CbC", format="%.2f"),
                "Top_Themes": t("Topik Utama", "Primary Topics"),
                "Top_Hashtags": t("Tanda Pagar Teratas", "Top Hashtags Used"),
                "Direct_Link": st.column_config.LinkColumn(t("Profil", "Profile"), display_text=t("Buka", "Open")),
            },
        )
        section_header(
            "04B",
            t(
                "Audit Bahan Mentah & Pelet Makanan Ikan (96 Perbincangan Berkaitan)",
                "Feed & Pellet Raw-Material Audit (96 Relevant Discussions)",
            ),
            t(
                "Komuniti penternak dan komuniti industri sering membangkitkan kenaikan kos pelet—audit ini menjejak setiap sebutan awam tentang pelet komersial, mesin DIY dan makanan alternatif.",
                "Farmers and industry stakeholders frequently raise rising pellet costs—this audit tracks every public mention of commercial pellets, DIY machines, and alternative feeds.",
            ),
        )
        st.html(
            f'<div class="swiss-note"><strong>{t("JURANG MAKLUMAT UTAMA KOMUNITI — ", "KEY COMMUNITY INFORMATION GAP — ")}</strong>'
            f'{t("Daripada 10,699 catatan dan komen awam, 96 membincangkan pelet komersial (<em>Pellet Dinding 7902, Seamaster, dedak, beg kuning</em>) atau alternatif (<em>bioflok, jagung, ulat, kangkung, azolla, BSF</em>), namun <strong>sifar catatan awam menerangkan di mana penternak kecil boleh mendapatkan bahan mentah pelet</strong>. Menerbitkan panduan terbuka pembekal bahan mentah dan makanan alternatif merupakan peluang berimpak tinggi.", "Across 10,699 public posts and comments, 96 discuss commercial pellets (<em>Pellet Dinding 7902, Seamaster, dedak, beg kuning</em>) or alternatives (<em>bioflok, jagung, ulat, kangkung, azolla, BSF</em>), yet <strong>zero public posts explain where smallholders can source raw pellet ingredients (bahan mentah)</strong>. Publishing an open supplier and feed-alternative guide is a high-impact opportunity.")}</div>'
        )
        feed_search = st.text_input(
            t("CARI PERBINCANGAN MAKANAN (CTH. DEDAK, PELLET, BIOFLOK, ULAT, JAGUNG)", "SEARCH FEED DISCUSSIONS (E.G. DEDAK, PELLET, BIOFLOK, ULAT, JAGUNG)"),
            "",
            key="feed_search",
        )
        f_view = data["feed_audit"]
        if feed_search.strip():
            f_view = f_view[f_view["raw_text"].str.contains(feed_search, case=False, na=False)]
        st.dataframe(
            f_view,
            width="stretch",
            hide_index=True,
            height=260,
            column_config={
                "item_id": t("ID Item", "Item ID"),
                "platform": "Platform",
                "stakeholder_role": t("Peranan Komuniti", "Stakeholder Role"),
                "quarter": t("Suku", "Quarter"),
                "kind": t("Jenis", "Type"),
                "account_label": t("Akaun", "Account"),
                "feed_subcat": t("Subkategori Makanan", "Feed Subcategory"),
                "distress_sentiment": t("Sentimen Tekanan", "Distress Sentiment"),
                "raw_text": t("Teks Catatan / Komen", "Post / Comment Text"),
            },
        )

    # ------------------------------------------------------------------
    # TAB 05: COMMUNITY IMPACT, AGENCY SPOTLIGHT & FIELD PERSPECTIVE
    # ------------------------------------------------------------------
    with t5:
        section_header(
            "05",
            t(
                "Manfaat Praktikal untuk Komuniti Akuakultur Tilapia",
                "Practical Benefits for the Tilapia Aquaculture Community",
            ),
            t(
                "Bagaimana wawasan rangkaian dan topik ini diterjemahkan kepada nilai tindakan terus bagi komuniti penternak, komuniti industri dan komuniti agensi.",
                "How these network and topic insights translate into direct, actionable value for farmers, industry partners, and extension agencies.",
            ),
        )
        st.html(
            f"""
            <div class="swiss-benefit-grid">
                <div class="swiss-benefit-card accent">
                    <div class="swiss-benefit-num">{t("MANFAAT 01 / AKSES ILMU RAKAN SEJAWAT", "BENEFIT 01 / PEER KNOWLEDGE ACCESS")}</div>
                    <div class="swiss-benefit-title">{t("Hubungkan Penternak Kecil kepada Penghubung Teknikal Dipercayai", "Connect Smallholder Farmers to Trusted Technical Bridges")}</div>
                    <p class="swiss-benefit-body">{t("Bekerjasama dengan penghubung pengamal teras (K-Core 3) yang aktif berkongsi persediaan air/RAS (13.2%–13.9%), sumber benih (15.6%–27.8%) dan nasihat makanan (5.7%–6.6%) menyebarkan ilmu ternakan yang boleh dipercayai dengan jauh lebih meluas berbanding pengumuman sehala.", "Partnering with core practitioner bridges (K-Core 3) who actively share water/RAS setup (13.2%–13.9%), fingerling sourcing (15.6%–27.8%), and feed advice (5.7%–6.6%) spreads reliable husbandry knowledge far wider than one-way announcements.")}</p>
                    <div class="swiss-benefit-meta"><strong>{t("Akaun Tumpuan:", "Accounts of Interest:")}</strong> @roqisaif, @demiseekortilapia, @house_of_tilapia, Hafidz Zainal Hatchery</div>
                </div>
                <div class="swiss-benefit-card">
                    <div class="swiss-benefit-num">{t("MANFAAT 02 / TINDAK BALAS KRISIS AWAL", "BENEFIT 02 / EARLY CRISIS RESPONSE")}</div>
                    <div class="swiss-benefit-title">{t("Kongsi Nasihat Penyakit &amp; Kualiti Air Sebelum Q3", "Share Disease &amp; Water-Quality Advisories Before Q3")}</div>
                    <p class="swiss-benefit-body">{t("Tekanan ternakan hampir 3x lebih tinggi di Facebook (10.9% berbanding 3.8% di TikTok), tertumpu pada laman komuniti agensi (7.4%), dan memuncak pada Q3 (6.09%). Mempercepatkan balasan dua hala sebelum Q3 membantu mengurangkan kematian ikan yang boleh dielakkan.", "Urgent farming distress is nearly 3x higher on Facebook (10.9% vs. 3.8% on TikTok), concentrates on agency pages (7.4%), and spikes in Q3 (6.09%). Scaling responsive two-way replies ahead of Q3 helps prevent avoidable fish mortality.")}</p>
                    <div class="swiss-benefit-meta"><strong>{t("Saluran Isyarat Tinggi:", "High-Signal Channels:")}</strong> {t("Laman Facebook komuniti agensi, @ppa.b.tinggi, @ganu_reel.tv", "Agency Facebook pages, @ppa.b.tinggi, @ganu_reel.tv")}</div>
                </div>
                <div class="swiss-benefit-card">
                    <div class="swiss-benefit-num">{t("MANFAAT 03 / KELEGAAN KOS INPUT", "BENEFIT 03 / INPUT COST RELIEF")}</div>
                    <div class="swiss-benefit-title">{t("Tutup Jurang Maklumat Bahan Mentah Pelet", "Close the Information Gap on Pellet Raw Materials (Bahan Mentah)")}</div>
                    <p class="swiss-benefit-body">{t("Walaupun 96 catatan menyebut pelet komersial atau alternatif (bioflok, jagung, ulat, azolla, BSF), sifar menerangkan tempat mendapatkan bahan mentah pelet. Direktori terbuka input makanan mentah dan alternatif tempatan menyokong margin penternak secara langsung.", "While 96 posts mention commercial pellets or alternatives (biofloc, corn, maggots, azolla, BSF), zero explain where to source raw pellet ingredients. Open directories for raw feed inputs and local alternatives directly support farmer margins.")}</p>
                    <div class="swiss-benefit-meta"><strong>{t("Keutamaan Komuniti:", "Community Priority:")}</strong> {t("Pembekal bahan mentah makanan disahkan &amp; panduan makanan alternatif jimat kos", "Verified feed raw-material suppliers &amp; cost-saving alternative feed guides")}</div>
                </div>
                <div class="swiss-benefit-card accent">
                    <div class="swiss-benefit-num">{t("MANFAAT 04 / PERMINTAAN &amp; ALAT GUNA SEMULA", "BENEFIT 04 / DEMAND &amp; REUSABLE TOOL")}</div>
                    <div class="swiss-benefit-title">{t("Padankan Permintaan TikTok Dengan Jualan Facebook &amp; Analitik Guna Semula", "Pair TikTok Demand With Facebook Trade &amp; Reusable Analytics")}</div>
                    <p class="swiss-benefit-body">{t("Menggabungkan hab kulinari TikTok (28.9%–40.9% fokus resipi) dengan kumpulan B2B Facebook membantu komuniti penternak memasarkan tilapia saiz tuaian dan menangani masalah bau hanyir—manakala ruang muat naik CSV membolehkan komuniti terus memantau data baharu bila-bila masa.", "Combining TikTok culinary hubs (28.9%–40.9% recipe focus) with Facebook B2B groups helps farmers market harvest-size tilapia and address muddy-taste (hanyir) purging—while the CSV analyzer tab lets the community keep tracking new data anytime.")}</p>
                    <div class="swiss-benefit-meta"><strong>{t("Saluran Permintaan &amp; Dagangan:", "Demand &amp; Trade Channels:")}</strong> @chesayang_kitchen, @juneythefoodie, {t("Kumpulan komuniti penternak &amp; pembekal FB", "FB Farmer &amp; Supplier groups")}</div>
                </div>
            </div>
            """
        )

        section_header(
            "05B",
            t(
                "Sorotan Komuniti Agensi — Hab Perkhidmatan Dua Hala Facebook",
                "Agency Spotlight — Pejabat Perikanan Negeri Kedah",
            ),
            t(
                "Contoh bagaimana penglibatan komen dua hala yang aktif di Facebook membina meja bantuan akuakultur yang kukuh—serta peluang jelas untuk meluaskan capaian ke TikTok.",
                "An example of how active two-way Facebook comment engagement builds a strong state-level aquaculture helpdesk—and a clear opportunity to expand onto TikTok.",
            ),
        )

        swiss_kpi_row([
            (t("KEDUDUKAN AGENSI FACEBOOK", "FACEBOOK AGENCY RANK"), "#1", t("Hab utama komuniti agensi Facebook", "Pejabat Perikanan Negeri Kedah"), True),
            (t("JANGKAUAN / SKOR PENGHUBUNG", "REACH / BRIDGE SCORE"), "68 / 0.282", t("Lebih 3x ganda berbanding halaman agensi lain (19 & 16)", "More than 3x other agency hubs (19 & 16)"), False),
            (t("PENGARUH KOMUNITI", "COMMUNITY INFLUENCE"), "21.58", t("100 item awam | 7 catatan, 93 komen/balasan", "100 public items | 7 posts, 93 comments/replies"), True),
            (t("KEHADIRAN TIKTOK", "TIKTOK PRESENCE"), t("Tiada Ditemui", "None Found"), t("Tiada akaun TikTok khusus (saluran induk melalui @dofmy)", "No dedicated TikTok (HQ via @dofmy)"), False),
        ])

        st.html(
            f'<div class="swiss-note"><strong>{t("LAMAN RASMI &amp; JURANG DIGITAL — ", "OFFICIAL PAGE &amp; DIGITAL GAP — ")}</strong>'
            f'{t("Laman Facebook disahkan dalam set data sedia ada: ", "Verified Facebook Page: ")}'
            f'<a href="https://www.facebook.com/profile.php?id=100014994135077" target="_blank" style="color:#004E89; font-weight:700;">'
            f'{t("Laman Hab Komuniti Agensi #1", "Pejabat Perikanan Negeri Kedah")}</a> '
            f'{t("(dihubungkan oleh pengulas aktif komuniti penternak <strong>Azwan Salleh</strong> dan <strong>Mad Krie</strong>). Semakan merentas platform kami mendapati <strong>tiada akaun TikTok khusus</strong> bagi hab ini—kini kemas kini perikanan di TikTok bergantung pada akaun ibu pejabat nasional (<code>@dofmy</code>) atau media pihak ketiga. Melancarkan atau berganding dengan penghubung penternak TikTok akan memperluas penglibatan Facebook mereka yang kukuh kepada penternak muda.", "(linked across participants by active farmer commenters <strong>Azwan Salleh</strong> and <strong>Mad Krie</strong>). Our cross-platform check found <strong>no dedicated TikTok account</strong> for this agency hub—currently, fisheries updates on TikTok rely on the national headquarters account (<code>@dofmy</code>) or third-party media. Launching or partnering with local TikTok farmer bridges would extend their strong Facebook engagement to younger farmers.")}</div>'
        )

        kd_left, kd_right = st.columns([5, 7])
        with kd_left:
            st.html(f'<div class="gephi-plate"><div class="gephi-tag">{t("PETA 06 / FORCEATLAS2", "MAP 06 / FORCEATLAS2")}</div><div class="gephi-title">{t("Rangkaian Komuniti Agensi Facebook — Hab Utama", "Facebook Agency Network — Anchor Hub")}</div></div>')
            st.image(
                os.path.join(GEPHI_DIR, "SNA06_FB_agency_degree.png"),
                width="stretch",
                alt=t("Peta rangkaian ForceAtlas2 bagi hab utama komuniti agensi di Facebook", "ForceAtlas2 network map of the anchor agency hub on Facebook"),
            )
        with kd_right:
            st.html(f'<div class="swiss-table-label">{t("CATATAN AWAM &amp; INTERAKSI KOMUNITI (HAB AGENSI FACEBOOK)", "PUBLIC POSTS &amp; COMMUNITY INTERACTIONS (FACEBOOK AGENCY HUB)")}</div>')
            kd_disp = data["kedah"][["kind", "quarter", "author_name", "likes", "text"]].copy()
            kd_disp.columns = [
                t("Jenis", "Type"),
                t("Suku", "Quarter"),
                t("Peserta", "Participant"),
                t("Suka", "Likes"),
                t("Catatan / Komen Awam", "Public Post / Comment"),
            ]
            st.dataframe(kd_disp, width="stretch", hide_index=True, height=430)

        section_header(
            "05C",
            t(
                "Perspektif Lapangan Penternak Kecil (Ahli Komuniti)",
                "Smallholder Farmer Field Perspective (Community Member)",
            ),
            t(
                "Butiran individu dirahsiakan demi privasi awam. Perbincangan lapangan menjelaskan mengapa penonton media sosial yang pasif tidak kelihatan dalam graf komen—dan bagaimana papan pemuka ini menyambungkan keperluan sebenar mereka ke hab awam yang membantu.",
                "Individual farmer details are anonymized for public privacy. Field discussions highlight why passive social media viewers do not appear in comment graphs—and how this dashboard connects their real needs to helpful public hubs.",
            ),
        )
        silent_head = t('MERAPATKAN JURANG "PEMERHATI SENYAP" — ', 'BRIDGING THE "SILENT OBSERVER" GAP — ')
        silent_body = t(
            "Ramai ahli komuniti penternak kecil menonton video kolam kanvas dan bioflok di TikTok secara pasif tanpa meninggalkan komen awam dan belum menyertai kumpulan akuakultur awam di Facebook, sebaliknya menghubungi komuniti agensi secara luar talian semasa kecemasan. Jadual di bawah memadankan lima keperluan sebenar di lapangan terus kepada hab dan perbincangan awam paling relevan dalam analisis kami.",
            "Many smallholder farmers watch TikTok canvas-tank and biofloc videos passively without posting public comments and have not yet joined public Facebook aquaculture groups, instead contacting local fisheries offices offline during emergencies. The table below maps five real on-the-ground community needs directly to the most relevant public hubs and discussions identified in our analysis.",
        )
        st.html(f'<div class="swiss-note"><strong>{silent_head}</strong>{silent_body}</div>')

        community_map = pd.DataFrame([
            {
                t("Keperluan Komuniti (Maklum Balas Lapangan)", "Community Need (Field Feedback)"): t(
                    "Persediaan ternakan kolam kanvas & bioflok",
                    "Canvas-tank & biofloc farming setups",
                ),
                t("Bukti dalam Data Awam", "Evidence in Public Data"): t(
                    "73 catatan kanvas & 40 catatan bioflok di TikTok & Facebook",
                    "73 canvas ('kanvas') & 40 biofloc ('bioflok') posts across TikTok & Facebook",
                ),
                t("Akaun / Sumber Awam Disyorkan", "Recommended Public Accounts / Resources"): t(
                    "@house_of_tilapia (panduan tangki/kanvas), @roqisaif (13.9% Air/RAS), perbincangan nyah-hanyir FB",
                    "@house_of_tilapia (tank/canvas guides), @roqisaif (13.9% Water/RAS), FB purging advice threads",
                ),
            },
            {
                t("Keperluan Komuniti (Maklum Balas Lapangan)", "Community Need (Field Feedback)"): t(
                    "Mengurangkan kos pelet (RM50–80/20kg) melalui daun tempatan & mesin pelet DIY",
                    "Reducing pellet cost (RM50–80/20kg) via local leaves & DIY pellet machines",
                ),
                t("Bukti dalam Data Awam", "Evidence in Public Data"): t(
                    "96 sebutan makanan/pelet; 0 panduan awam tentang sumber bahan mentah",
                    "96 feed/pellet mentions; 0 public guides on raw-material ('bahan mentah') sourcing",
                ),
                t("Akaun / Sumber Awam Disyorkan", "Recommended Public Accounts / Resources"): t(
                    "@roqisaif (6.6% Makanan), @demiseekortilapia (5.7% Makanan), @jaikumpaw (5.5% Makanan) + pengembangan komuniti agensi",
                    "@roqisaif (6.6% Feed), @demiseekortilapia (5.7% Feed), @jaikumpaw (5.5% Feed) + agency feed extension",
                ),
            },
            {
                t("Keperluan Komuniti (Maklum Balas Lapangan)", "Community Need (Field Feedback)"): t(
                    "Kecemasan kematian ikan & oksigen/kualiti air",
                    "Fish mortality & oxygen/water-quality emergencies",
                ),
                t("Bukti dalam Data Awam", "Evidence in Public Data"): t(
                    "10.9% tekanan di Facebook (~3x TikTok); puncak tekanan Q3 (6.09%)",
                    "10.9% Facebook distress (~3x TikTok); Q3 distress peak (6.09%)",
                ),
                t("Akaun / Sumber Awam Disyorkan", "Recommended Public Accounts / Resources"): t(
                    "Hab utama Facebook komuniti agensi (#1), @ppa.b.tinggi (hab pengembangan TikTok)",
                    "Agency Facebook #1 hub, @ppa.b.tinggi (TikTok extension hub)",
                ),
            },
            {
                t("Keperluan Komuniti (Maklum Balas Lapangan)", "Community Need (Field Feedback)"): t(
                    "Menjimatkan kos elektrik pengudaraan kolam (pam solar / kincir air DIY)",
                    "Reducing pond aeration electricity costs (solar / DIY waterwheels)",
                ),
                t("Bukti dalam Data Awam", "Evidence in Public Data"): t(
                    "16 sebutan pam/tenaga solar (7 TikTok, 9 Facebook)",
                    "16 solar pump/energy mentions (7 TikTok, 9 Facebook)",
                ),
                t("Akaun / Sumber Awam Disyorkan", "Recommended Public Accounts / Resources"): t(
                    "Kumpulan penyelesaian masalah rakan komuniti penternak Facebook (ketumpatan dialog 10x–45x lebih tinggi)",
                    "Facebook Farmer peer troubleshooting groups (10x–45x higher dialogue density)",
                ),
            },
            {
                t("Keperluan Komuniti (Maklum Balas Lapangan)", "Community Need (Field Feedback)"): t(
                    "Memasarkan tilapia saiz tuaian (4–5 ekor sekilogram)",
                    "Marketing harvest-size tilapia (4–5 fish per kg)",
                ),
                t("Bukti dalam Data Awam", "Evidence in Public Data"): t(
                    "1,708 catatan Benih/Jualan/Harga (15.96%) + 1,547 catatan Kulinari/Permintaan (14.46%)",
                    "1,708 Seed/Trade/Pricing posts (15.96%) + 1,547 Culinary/Demand posts (14.46%)",
                ),
                t("Akaun / Sumber Awam Disyorkan", "Recommended Public Accounts / Resources"): t(
                    "Penghubung benih/jualan FB (Hafidz Zainal Hatchery, Hijjaz Hizzazi) + hab kulinari TikTok (@chesayang_kitchen, @juneythefoodie)",
                    "FB hatchery/trade bridges (Hafidz Zainal Hatchery, Hijjaz Hizzazi) + TikTok culinary hubs (@chesayang_kitchen, @juneythefoodie)",
                ),
            },
        ])
        st.dataframe(community_map, width="stretch", hide_index=True)

    # ------------------------------------------------------------------
    # TAB 06: USER MANUAL (BM & ENGLISH)
    # ------------------------------------------------------------------
    with t6:
        render_user_manual()

# ==============================================================================
# WORKSPACE 2: EASY MODE (GUIDED 4-STEP VIEW FOR FARMERS & SENIORS)
# ==============================================================================
elif mode == "simple":
    render_easy_mode(load_preloaded(), lang)

# ==============================================================================
# WORKSPACE 3: REUSABLE UPLOAD YOUR OWN DATA ENGINE
# ==============================================================================
elif mode == "upload":
    section_header(
        "06",
        t(
            "Analisis Set Data Komuniti Anda Sendiri (Muat Naik CSV)",
            "Analyze Your Own Community Dataset (CSV Upload)",
        ),
        t(
            "Muat turun templat CSV 3-lajur di bawah—atau cuba sampel 250 baris dengan 1 klik—untuk memetakan hab komuniti, penghubung rentas peranan, topik perbincangan Melayu/Inggeris, dan tekanan akuakultur secara automatik.",
            "Download the 3-column CSV template below—or try the 1-click 250-row sample—to automatically map community hubs, cross-role bridges, Malay/English discussion topics, and aquaculture distress.",
        ),
    )

    dl1, dl2, dl3 = st.columns([4, 4, 4])
    with open(f"{TEMPLATE_DIR}/upload_template.csv", "rb") as f:
        dl1.download_button(
            t("MUAT TURUN TEMPLAT CSV KOSONG", "DOWNLOAD BLANK CSV TEMPLATE"),
            f,
            file_name="tilapia_sna_upload_template.csv",
            mime="text/csv",
            key="dl_blank_template",
            width="stretch",
        )
    with open(f"{TEMPLATE_DIR}/sample_demo_upload.csv", "rb") as f:
        dl2.download_button(
            t("MUAT TURUN CSV SAMPEL 250 BARIS", "DOWNLOAD 250-ROW SAMPLE CSV"),
            f,
            file_name="sample_demo_upload.csv",
            mime="text/csv",
            key="dl_demo_csv",
            width="stretch",
        )
    use_demo = dl3.button(
        t("CUBA DEMO LANGSUNG 1-KLIK (250 BARIS)", "TRY 1-CLICK LIVE DEMO (250 ROWS)"),
        type="primary",
        key="run_live_demo",
        width="stretch",
    )

    with st.expander(t("CARA MENYEDIAKAN FAIL CSV ANDA (PANDUAN LAJUR)", "HOW TO PREPARE YOUR CSV FILE (COLUMN GUIDE)"), key="schema_expander"):
        if lang == "BM":
            st.markdown(
                """
                | Lajur | Keperluan | Apa yang Perlu Diisi |
                | :--- | :--- | :--- |
                | `author` | Wajib | Akaun yang menghantar komen, balasan, atau mesej |
                | `target_author` | Wajib | Akaun yang menerima interaksi (pemilik catatan atau pengulas asal) |
                | `text` | Wajib | Teks catatan, kapsyen, atau komen (Bahasa Melayu / Inggeris / campuran) |
                | `item_id` | Pilihan | ID baris unik (dijana secara automatik jika tiada) |
                | `platform` | Pilihan | Nama platform (contoh: `TikTok`, `Facebook`) |
                | `role` | Pilihan | Kumpulan komuniti (contoh: `Penternak`, `Industri`, `Agensi`) — mengaktifkan pengesanan penghubung rentas peranan |
                | `quarter` | Pilihan | Tempoh masa (`Q1`–`Q4`) |
                """
            )
        else:
            st.markdown(
                """
                | Column | Requirement | What to Put |
                | :--- | :--- | :--- |
                | `author` | Required | Account posting the comment, reply, or message |
                | `target_author` | Required | Account receiving the interaction (post owner or parent commenter) |
                | `text` | Required | Post, caption, or comment text (Malay / English / mixed) |
                | `item_id` | Optional | Unique row ID (auto-generated if omitted) |
                | `platform` | Optional | Platform name (e.g., `TikTok`, `Facebook`) |
                | `role` | Optional | Stakeholder group (e.g., `Penternak`, `Industri`, `Agensi`) — enables cross-role bridge detection |
                | `quarter` | Optional | Time period (`Q1`–`Q4`) |
                """
            )

    uploaded_file = st.file_uploader(t("MUAT NAIK FAIL CSV ANDA", "UPLOAD YOUR CSV FILE"), type=["csv"], key="mode_b_uploader")

    if use_demo:
        st.session_state["demo_loaded"] = True
        st.session_state.pop("saved_upload_bytes", None)
        st.session_state.pop("saved_upload_name", None)
    if uploaded_file is not None:
        st.session_state["demo_loaded"] = False
        st.session_state["saved_upload_bytes"] = uploaded_file.getvalue()
        st.session_state["saved_upload_name"] = uploaded_file.name
    elif (
        st.session_state.get("_prev_mode") == "upload"
        and st.session_state.get("_prev_lang") == lang
        and st.session_state.get("_had_uploader_file", False)
    ):
        # User explicitly clicked clear (×) on the file uploader while staying on this view
        st.session_state.pop("saved_upload_bytes", None)
        st.session_state.pop("saved_upload_name", None)

    st.session_state["_had_uploader_file"] = uploaded_file is not None

    raw_df = None
    source_label = ""
    if uploaded_file is not None:
        try:
            raw_df = pd.read_csv(uploaded_file)
            source_label = uploaded_file.name
        except Exception as e:
            st.error(t(f"Tidak dapat membaca fail CSV: {e}", f"Could not read CSV file: {e}"))
    elif st.session_state.get("demo_loaded", False):
        raw_df = pd.read_csv(f"{TEMPLATE_DIR}/sample_demo_upload.csv")
        source_label = t("Sampel Interaksi Komuniti (250 Baris)", "Sample Community Interactions (250 Rows)")
    elif st.session_state.get("saved_upload_bytes") is not None:
        try:
            raw_df = pd.read_csv(io.BytesIO(st.session_state["saved_upload_bytes"]))
            source_label = st.session_state.get("saved_upload_name", "uploaded.csv")
            if st.button(t("KOSONGKAN FAIL DIMUAT NAIK", "CLEAR UPLOADED FILE"), key="clear_saved_upload"):
                st.session_state.pop("saved_upload_bytes", None)
                st.session_state.pop("saved_upload_name", None)
                st.rerun()
        except Exception as e:
            st.error(t(f"Tidak dapat membaca fail CSV tersimpan: {e}", f"Could not read saved CSV file: {e}"))

    if raw_df is not None:
        lower_cols = {str(c).strip().lower() for c in raw_df.columns}
        has_standard_cols = {"author", "target_author", "text"}.issubset(lower_cols)

        if not has_standard_cols:
            st.html(
                f'<div class="swiss-note"><strong>{t("PEMBANTU PEMETAAN LAJUR — ", "COLUMN MAPPING HELPER — ")}</strong>'
                f'{t("Fail CSV ini menggunakan nama lajur tersuai atau mentah dan bukannya templat piawai (<code>author</code>, <code>target_author</code>, <code>text</code>). Padankan lajur anda di bawah untuk menjalankan analisis.", "This CSV uses custom or raw scraper column headers instead of the standard template (<code>author</code>, <code>target_author</code>, <code>text</code>). Map your columns below to run the analysis.")}</div>'
            )
            cols_list = [str(c) for c in raw_df.columns]
            low_lookup = {c.strip().lower(): c for c in cols_list}

            def _guess_idx(candidates, fallback=0):
                for cand in candidates:
                    if cand.lower() in low_lookup:
                        return cols_list.index(low_lookup[cand.lower()])
                return min(fallback, max(0, len(cols_list) - 1))

            m1, m2, m3 = st.columns([4, 4, 4])
            map_author = m1.selectbox(
                t("PADANKAN KE: AUTHOR (PENGIRIM)", "MAP TO: AUTHOR (SENDER)"),
                cols_list,
                index=_guess_idx(["author", "authorMeta/name", "username", "user", "sender", "from"], 0),
                key="map_col_author",
            )
            map_target = m2.selectbox(
                t("PADANKAN KE: TARGET_AUTHOR (PENERIMA / TOPIK)", "MAP TO: TARGET_AUTHOR (RECEIVER / TOPIC)"),
                cols_list,
                index=_guess_idx(["target_author", "target", "reply_to", "parent_author", "owner", "mentions/0", "searchHashtag/name", "input"], 1),
                key="map_col_target",
            )
            map_text = m3.selectbox(
                t("PADANKAN KE: TEXT (CATATAN / KOMEN)", "MAP TO: TEXT (POST / COMMENT)"),
                cols_list,
                index=_guess_idx(["text", "comment", "caption", "content", "message", "body"], 2),
                key="map_col_text",
            )

            opt_cols = ["(None)"] + cols_list
            o1, o2, o3 = st.columns([4, 4, 4])
            role_default = next((i for i, c in enumerate(opt_cols) if c.lower() in {"role", "stakeholder_role", "group_role", "category", "input"}), 0)
            plat_default = next((i for i, c in enumerate(opt_cols) if c.lower() in {"platform", "source"}), 0)
            qtr_default = next((i for i, c in enumerate(opt_cols) if c.lower() in {"quarter", "period", "time_phase"}), 0)

            map_role = o1.selectbox(
                t("PILIHAN: PERANAN KOMUNITI", "OPTIONAL: STAKEHOLDER ROLE"),
                opt_cols,
                index=role_default,
                key="map_col_role",
                format_func=lambda x, _l=lang: tl(_l, "(Tiada)", "(None)") if x == "(None)" else x,
            )
            map_plat = o2.selectbox(
                t("PILIHAN: PLATFORM", "OPTIONAL: PLATFORM"),
                opt_cols,
                index=plat_default,
                key="map_col_plat",
                format_func=lambda x, _l=lang: tl(_l, "(Tiada)", "(None)") if x == "(None)" else x,
            )
            map_qtr = o3.selectbox(
                t("PILIHAN: SUKU TAHUN", "OPTIONAL: QUARTER"),
                opt_cols,
                index=qtr_default,
                key="map_col_qtr",
                format_func=lambda x, _l=lang: tl(_l, "(Tiada)", "(None)") if x == "(None)" else x,
            )

            mapped_df = pd.DataFrame({
                "author": raw_df[map_author],
                "target_author": raw_df[map_target],
                "text": raw_df[map_text],
            })
            if map_role != "(None)":
                mapped_df["role"] = raw_df[map_role]
            if map_plat != "(None)":
                mapped_df["platform"] = raw_df[map_plat]
            if map_qtr != "(None)":
                mapped_df["quarter"] = raw_df[map_qtr]
            elif "createTimeISO" in raw_df.columns:
                dt = pd.to_datetime(raw_df["createTimeISO"], errors="coerce")
                mapped_df["quarter"] = "Q" + dt.dt.quarter.fillna(1).astype(int).astype(str)

            raw_df = mapped_df

        clean_df, err = validate_uploaded_df(raw_df)
        if err:
            st.error(_translate_engine_err(err))
        else:
            n_auth = clean_df["author"].nunique()
            n_targ = clean_df["target_author"].nunique()
            if n_auth >= 20 and n_targ <= max(5, int(0.05 * n_auth)):
                st.html(
                    f'<div class="swiss-note"><strong>{t("NOTIS STRUKTUR RANGKAIAN — ", "NETWORK STRUCTURE NOTICE — ")}</strong>'
                    f'{t(f"Dikesan <strong>{n_auth:,}</strong> pengirim unik yang menunjuk kepada hanya <strong>{n_targ}</strong> sasaran unik. Jika anda memetakan lajur tanda pagar carian atau kategori ke <code>target_author</code>, graf memaparkan pengelompokan pencipta kepada topik dan bukannya balasan antara pengguna.", f"Detected <strong>{n_auth:,}</strong> unique authors pointing to only <strong>{n_targ}</strong> unique targets. If you mapped a search hashtag or category column to <code>target_author</code>, the graph shows creator-to-topic clustering rather than user-to-user replies.")}</div>'
                )
            st.html(f'<div class="swiss-note"><strong>{t("FAIL AKTIF:", "ACTIVE FILE:")}</strong> {source_label} — <strong>{len(clean_df):,}</strong> {t("baris interaksi sah dianalisis.", "valid interaction rows analyzed.")}</div>')
            with st.spinner(t("Memetakan sambungan rangkaian, pengaruh komuniti (CbC), dan topik perbincangan...", "Mapping network connections, community influence (CbC), and discussion topics...")):
                nlp_df = run_nlp_pipeline(clean_df)
                G, nodes_df, edges_df, extra, sna_err = run_sna_pipeline(nlp_df)

            if sna_err:
                st.error(_translate_engine_err(sna_err))
            else:
                summary, corr_df = extra
                swiss_kpi_row([
                    (t("AKAUN AKTIF", "ACTIVE ACCOUNTS"), f"{summary['nodes']:,}", t(f"{summary['edges']:,} pautan interaksi unik", f"{summary['edges']:,} unique interaction links"), True),
                    (t("PEMISAHAN KUMPULAN (Q)", "GROUP SEPARATION (Q)"), f"{summary['modularity_Q']:.3f}", t(f"{summary['communities']} komuniti | Teras {summary['lcc_pct']}%", f"{summary['communities']} communities | Core {summary['lcc_pct']}%"), False),
                    (t("PEMPENGARUH UTAMA", "KEY INFLUENCERS"), f"{summary['key_influencers']}", t(f"{summary['multirole_bridges']} Penghubung Rentas Peranan", f"{summary['multirole_bridges']} Cross-Role Bridges"), False),
                    (t("KADAR TEKANAN", "DISTRESS RATE"), f"{100*nlp_df['is_distress'].mean():.1f}%", t(f"Pengelompokan Setempat {summary['avg_clustering']:.4f}", f"Local Clustering {summary['avg_clustering']:.4f}"), True),
                ])

                upload_tab_labels = get_upload_tab_labels(lang)
                if st.session_state.get("upload_tabs") not in upload_tab_labels:
                    idx_u = min(max(0, int(st.session_state.get("active_upload_tab_idx", 0))), len(upload_tab_labels) - 1)
                    st.session_state["upload_tabs"] = upload_tab_labels[idx_u]

                u1, u2, u3 = st.tabs(
                    upload_tab_labels,
                    key="upload_tabs",
                    on_change=_on_upload_tab_change,
                )

                with u1:
                    c_sz, c_mx = st.columns([7, 5], vertical_alignment="bottom")
                    sz_metric = c_sz.selectbox(
                        t("SAIZ NOD MENGIKUT", "SIZE NODES BY"),
                        ["CbC", "Degree", "Betweenness", "K_Core"],
                        index=0,
                        key="mode_b_size_by",
                        format_func=lambda m, _l=lang: {
                            "CbC": tl(_l, "Pengaruh Komuniti (CbC)", "CbC"),
                            "Degree": tl(_l, "Jangkauan Langsung (Degree)", "Degree"),
                            "Betweenness": tl(_l, "Skor Penghubung (Betweenness)", "Betweenness"),
                            "K_Core": tl(_l, "Kedalaman Teras (K-Core)", "K-Core"),
                        }[m],
                    )
                    max_slider = min(200, max(25, summary["nodes"]))
                    default_slider = min(100, summary["nodes"])
                    max_n = c_mx.slider(t("MAKSIMUM AKAUN DIPAPARKAN", "MAX ACCOUNTS SHOWN"), 20, max_slider, max(20, default_slider), key="mode_b_max_nodes")
                    sz_display = {
                        "CbC": "CbC",
                        "Degree": t("Jangkauan (Degree)", "Degree"),
                        "Betweenness": t("Penghubung (Betweenness)", "Betweenness"),
                        "K_Core": "K-Core",
                    }[sz_metric]
                    chart_header(
                        t(f"Peta Rangkaian Interaktif {min(max_n, summary['nodes'])} Teratas — Saiz Mengikut {sz_display}", f"Interactive Top-{min(max_n, summary['nodes'])} Network Map — Sized by {sz_display}"),
                        t("Nod biru menandakan 10 pempengaruh teratas atau penghubung rentas peranan; arahkan tetikus pada mana-mana nod untuk melihat metrik.", "Blue nodes mark Top-10 influencers or cross-role bridges; hover any node to inspect metrics."),
                    )
                    fig_net = build_plotly_network(G, nodes_df, size_by=sz_metric, max_nodes=max_n)
                    fig_net.update_layout(
                        title=dict(text=""),
                        margin=dict(b=10, l=10, r=10, t=14),
                        font=dict(size=12.3),
                        hoverlabel=dict(font=dict(size=12.3)),
                    )
                    fig_net.update_traces(
                        selector=dict(mode="markers+text"),
                        textfont=dict(size=11.2),
                    )
                    st.plotly_chart(
                        fig_net,
                        width="stretch",
                        theme=None,
                        config=PLOTLY_CONFIG,
                        alt=t(
                            f"Graf rangkaian interaktif {min(max_n, summary['nodes'])} akaun teratas mengikut {sz_display}",
                            f"Interactive network graph of top {min(max_n, summary['nodes'])} accounts sized by {sz_display}",
                        ),
                    )

                    cl, cr = st.columns([7, 5])
                    with cl:
                        st.html(f'<div class="swiss-table-label">{t("PEMPENGARUH &amp; PENGHUBUNG TERATAS (DISUSUN MENGIKUT CbC)", "TOP INFLUENCERS &amp; BRIDGES (SORTED BY CbC)")}</div>')
                        st.dataframe(
                            nodes_df.head(25),
                            width="stretch",
                            hide_index=True,
                            height=360,
                            column_config={
                                "Account": t("Akaun", "Account"),
                                "Platform": "Platform",
                                "Roles_Active": t("Peranan Aktif", "Roles Active"),
                                "Is_MultiRole_Bridge": t("Penghubung Pelbagai Peranan", "Multi-Role Bridge"),
                                "Community_ID": t("ID Komuniti", "Community ID"),
                                "Degree": t("Jangkauan", "Degree"),
                                "Weighted_Degree": t("Jangkauan Berwajaran", "Weighted Degree"),
                                "Betweenness": t("Skor Penghubung", "Betweenness"),
                                "Eigenvector": "Eigenvector",
                                "K_Core": "K-Core",
                                "CbC": "CbC",
                                "Key_Influencer": t("Pempengaruh Utama", "Key Influencer"),
                            },
                        )
                    with cr:
                        corr_disp = corr_df.copy()
                        if lang == "BM":
                            corr_lbls = [
                                t("Jangkauan Berwajaran", "Weighted_Degree"),
                                t("Penghubung", "Betweenness"),
                                "Eigenvector",
                                "K-Core",
                                "CbC",
                            ]
                            corr_disp.index = corr_lbls
                            corr_disp.columns = corr_lbls
                        fig_c = px.imshow(corr_disp, text_auto=True, color_continuous_scale=SWISS_SEQ_SCALE, zmin=0, zmax=1)
                        chart_header(t("Korelasi Metrik Pengaruh (Spearman)", "Influence Metric Correlation (Spearman)"))
                        apply_swiss_plot(fig_c, height=370, legend_position="none")
                        fig_c.update_layout(yaxis=dict(showgrid=False, automargin=True), xaxis=dict(automargin=True), margin=dict(t=16, b=40, l=16, r=16))
                        st.plotly_chart(
                            fig_c,
                            width="stretch",
                            theme=None,
                            config=PLOTLY_CONFIG,
                            alt=t(
                                "Peta haba korelasi Spearman bagi metrik pengaruh data dimuat naik",
                                "Spearman correlation heatmap of influence metrics for uploaded dataset",
                            ),
                        )

                with u2:
                    t_keys = list(THEME_PATTERNS.keys())
                    t_names = [
                        THEME_DISPLAY_BM.get(THEME_PATTERNS[k][0], THEME_PATTERNS[k][0]) if lang == "BM" else THEME_PATTERNS[k][0]
                        for k in t_keys
                    ]
                    t_pcts = [round(100 * nlp_df[k].mean(), 2) for k in t_keys]
                    lbl_u_theme = t("Topik", "Theme")
                    lbl_u_pct = t("% Item", "% of Items")
                    t_summary = pd.DataFrame({lbl_u_theme: t_names, lbl_u_pct: t_pcts}).sort_values(lbl_u_pct, ascending=True)

                    ct1, ct2 = st.columns([6, 6])
                    with ct1:
                        chart_header(t("Topik Akuakultur Dikesan (%)", "Detected Aquaculture Topics (%)"))
                        fig_ut = px.bar(t_summary, x=lbl_u_pct, y=lbl_u_theme, orientation="h", text=lbl_u_pct, color_discrete_sequence=[ACCENT])
                        fig_ut.update_traces(texttemplate="%{text:.1f}%", textposition="outside", cliponaxis=False)
                        apply_swiss_plot(fig_ut, height=360, horizontal=True, legend_position="none")
                        max_ut = float(t_summary[lbl_u_pct].max()) if len(t_summary) and float(t_summary[lbl_u_pct].max()) > 0 else 10.0
                        fig_ut.update_layout(
                            yaxis=dict(automargin=True, title_text=""),
                            xaxis=dict(range=[0, max_ut * 1.28], automargin=True, title_text=lbl_u_pct),
                            margin=dict(t=16, b=44, l=10, r=42),
                        )
                        st.plotly_chart(
                            fig_ut,
                            width="stretch",
                            theme=None,
                            config=PLOTLY_CONFIG,
                            alt=t(
                                "Carta bar peratusan topik akuakultur yang dikesan dalam data CSV",
                                "Bar chart of aquaculture topic percentages detected in uploaded CSV",
                            ),
                        )

                    with ct2:
                        chart_header(t("Taburan Tekanan & Sentimen", "Distress & Sentiment Distribution"))
                        ds_counts = nlp_df["distress_sentiment"].value_counts().reset_index()
                        ds_counts.columns = ["Category", "Items"]
                        if lang == "BM":
                            wrap_map = {
                                "Neutral / Informational": "Neutral /<br>Maklumat",
                                "Positive / Promotional": "Positif /<br>Promosi",
                                "Moderate Distress": "Tekanan<br>Sederhana",
                                "High Distress": "Tekanan<br>Tinggi",
                            }
                        else:
                            wrap_map = {
                                "Neutral / Informational": "Neutral /<br>Informational",
                                "Positive / Promotional": "Positive /<br>Promotional",
                                "Moderate Distress": "Moderate<br>Distress",
                                "High Distress": "High<br>Distress",
                            }
                        ds_counts["Display_Category"] = ds_counts["Category"].map(lambda c: wrap_map.get(c, c))
                        fig_ud = px.bar(
                            ds_counts,
                            x="Display_Category",
                            y="Items",
                            text="Items",
                            color="Category",
                            color_discrete_map={
                                "High Distress": ACCENT,
                                "Moderate Distress": BLACK,
                                "Positive / Promotional": CHART_DARK,
                                "Neutral / Informational": CHART_MID,
                            },
                        )
                        fig_ud.update_traces(textposition="outside", cliponaxis=False)
                        apply_swiss_plot(fig_ud, height=360, legend_position="none")
                        max_ud = float(ds_counts["Items"].max()) if len(ds_counts) and float(ds_counts["Items"].max()) > 0 else 10.0
                        fig_ud.update_layout(
                            xaxis=dict(tickangle=0, automargin=True, title_text=""),
                            yaxis=dict(range=[0, max_ud * 1.18], automargin=True, title_text=t("Bilangan Item", "Items")),
                            margin=dict(t=18, b=52, l=48, r=16),
                        )
                        st.plotly_chart(
                            fig_ud,
                            width="stretch",
                            theme=None,
                            config=PLOTLY_CONFIG,
                            alt=t(
                                "Carta bar taburan tekanan dan sentimen bagi catatan yang dianalisis",
                                "Bar chart of distress and sentiment distribution for analyzed posts",
                            ),
                        )

                    ht_col, fl_col = st.columns([5, 7])
                    with ht_col:
                        st.html(f'<div class="swiss-table-label">{t("TANDA PAGAR TERATAS", "TOP HASHTAGS")}</div>')
                        ht_df = extract_top_hashtags(nlp_df["text"], top_n=12)
                        if len(ht_df) > 0:
                            st.dataframe(
                                ht_df,
                                width="stretch",
                                hide_index=True,
                                column_config={
                                    "Hashtag": t("Tanda Pagar", "Hashtag"),
                                    "Count": t("Bilangan", "Count"),
                                },
                            )
                        else:
                            st.write(t("Tiada tanda pagar dikesan dalam set data ini.", "No hashtags detected in this dataset."))
                    with fl_col:
                        st.html(f'<div class="swiss-table-label">{t("CATATAN TEKANAN &amp; PENYELESAIAN MASALAH YANG DITANDA", "FLAGGED DISTRESS &amp; TROUBLESHOOTING POSTS")}</div>')
                        flagged = nlp_df[nlp_df["is_distress"]][["author", "target_author", "role", "distress_sentiment", "text"]].head(15)
                        if len(flagged) > 0:
                            st.dataframe(
                                flagged,
                                width="stretch",
                                hide_index=True,
                                column_config={
                                    "author": t("Pengirim", "Author"),
                                    "target_author": t("Penerima", "Target"),
                                    "role": t("Peranan", "Role"),
                                    "distress_sentiment": t("Tahap Tekanan", "Distress Level"),
                                    "text": t("Teks", "Text"),
                                },
                            )
                        else:
                            st.write(t("Tiada item tekanan ditanda dalam set data ini.", "No distress items flagged in this dataset."))

                with u3:
                    st.markdown(t("Muat turun kedudukan pengaruh akaun yang diperkaya, jadual pautan sedia Gephi, dan catatan bertanda topik:", "Download enriched account influence rankings, Gephi-ready edge tables, and topic-tagged posts:"))
                    e1, e2, e3 = st.columns([4, 4, 4])
                    e1.download_button(
                        t("MUAT TURUN KEDUDUKAN AKAUN (CbC)", "DOWNLOAD ACCOUNT RANKINGS (CbC)"),
                        nodes_df.to_csv(index=False).encode("utf-8"),
                        file_name="uploaded_sna_nodes_cbc.csv",
                        mime="text/csv",
                        key="export_nodes_csv",
                        width="stretch",
                    )
                    e2.download_button(
                        t("MUAT TURUN SENARAI PAUTAN GEPHI", "DOWNLOAD GEPHI EDGE LIST"),
                        edges_df.to_csv(index=False).encode("utf-8"),
                        file_name="uploaded_sna_edges.csv",
                        mime="text/csv",
                        key="export_edges_csv",
                        width="stretch",
                    )
                    e3.download_button(
                        t("MUAT TURUN DATA TEKS BERTANDA", "DOWNLOAD TAGGED TEXT DATA"),
                        nlp_df.to_csv(index=False).encode("utf-8"),
                        file_name="uploaded_nlp_tagged.csv",
                        mime="text/csv",
                        key="export_nlp_csv",
                        width="stretch",
                    )

# ==============================================================================
# WORKSPACE 3: DEDICATED USER MANUAL VIEW
# ==============================================================================
else:
    render_user_manual()

st.session_state["_prev_mode"] = mode
st.session_state["_prev_lang"] = lang
