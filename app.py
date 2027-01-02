"""
Tilapia Aquaculture Community — Social Network & Malay NLP Insights Platform
Universiti Utara Malaysia (UUM) | Service Learning Malaysia – University for Society (SULAM)
Apple Human Interface Guidelines (HIG) Edition
  - Clean white canvas (#FFFFFF), soft neutral navigation rail (#F5F5F7), primary ink (#1D1D1F), cobalt accent (#004E89)
  - Connected inverted-notch sidebar cutout with inline vector icons & 220ms fluid transitions
  - Official UUM & SULAM institutional branding, bilingual (BM/EN) parity, Large Text (A+) accessibility
  - All 20 ForceAtlas2 Gephi graphs, Easy Mode, Community Spotlight, Reusable CSV Analyzer, & User Manual modal
"""
import base64
import glob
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
st.session_state.setdefault("operating_mode", "simple")
st.session_state.setdefault("active_main_tab_idx", 0)
st.session_state.setdefault("active_upload_tab_idx", 0)
st.session_state.setdefault("demo_loaded", False)
st.session_state.setdefault("tab3_account_search", "")
st.session_state.setdefault("feed_search", "")


def t(bm_text: str, en_text: str) -> str:
    """Return Bahasa Melayu or English string based on active session language."""
    return bm_text if st.session_state.get("lang", "BM") == "BM" else en_text


def tl(lang_code: str, bm_text: str, en_text: str) -> str:
    """Pure language selector for widget format_func closures."""
    return bm_text if lang_code == "BM" else en_text


def get_main_tab_labels(lang: str) -> list[str]:
    if lang == "BM":
        return [
            "01 Ringkasan",
            "02 Peta Rangkaian",
            "03 Pempengaruh",
            "04 Topik & Tekanan",
            "05 Impak SULAM",
        ]
    return [
        "01 Overview",
        "02 Network Maps",
        "03 Influencers",
        "04 Topics & Distress",
        "05 SULAM Impact",
    ]


def get_upload_tab_labels(lang: str) -> list[str]:
    if lang == "BM":
        return [
            "01 Rangkaian & CbC",
            "02 Topik & Tekanan",
            "03 Muat Turun CSV",
        ]
    return [
        "01 Network & CbC",
        "02 Topics & Distress",
        "03 Download CSV",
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


# --- Apple Human Interface Guidelines (HIG) Global Stylesheet ---
st.html(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root {
        --bg: #FFFFFF;
        --bg-sidebar: #F5F5F7;
        --ink: #1D1D1F;
        --ink-body: #3A3A3C;
        --ink-muted: #6E6E73;
        --rule-primary: #1D1D1F;
        --rule-subtle: #E5E5EA;
        --accent: #004E89;
        --danger: #B91C1C;
        --radius: 10px;
        --ease-hig: cubic-bezier(0.22, 1, 0.36, 1);
    }

    *:focus-visible {
        outline: 2px solid #004E89 !important;
        outline-offset: 2px !important;
    }

    html, body, [class*="css"], .stApp {
        font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Inter', 'Helvetica Neue', Helvetica, Arial, sans-serif !important;
        background-color: #FFFFFF !important;
        color: #1D1D1F !important;
        font-size: 15.5px;
        -webkit-font-smoothing: antialiased;
    }

    /* Native Markdown, Bullets, Tables & Controls */
    .stMarkdown, .stMarkdown p, .stMarkdown li,
    div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stMarkdownContainer"] li {
        font-size: 15.5px !important;
        line-height: 1.58 !important;
        color: #3A3A3C;
    }
    .stMarkdown table, .stMarkdown th, .stMarkdown td,
    div[data-testid="stMarkdownContainer"] table {
        font-size: 14.5px !important;
        line-height: 1.5 !important;
    }
    div[data-baseweb="select"],
    div[data-baseweb="input"] input,
    button[data-variant="segmented_control"] {
        font-size: 14.5px !important;
    }

    /* Chrome Cleanup — Transparent Top Bar so Slim Header Is Never Occluded */
    #MainMenu, footer, [data-testid="stDecoration"], [data-testid="stAppDeployButton"] {
        display: none !important;
    }
    header[data-testid="stHeader"] {
        background-color: transparent !important;
        backdrop-filter: none !important;
        border-bottom: none !important;
        height: 2.2rem !important;
        pointer-events: none !important;
    }
    header[data-testid="stHeader"] button,
    header[data-testid="stHeader"] a {
        pointer-events: auto !important;
    }

    /* Main Content Container — Clean Clearance & Above-the-Fold Hierarchy */
    .block-container {
        padding-top: 2.2rem !important;
        padding-bottom: 2.5rem !important;
        padding-left: 2.25rem !important;
        padding-right: 2.25rem !important;
        max-width: 1420px !important;
    }

    /* =====================================================================
       SIDEBAR — Apple HIG Soft Neutral Rail (#F5F5F7) + Connected Cutout
       ===================================================================== */
    section[data-testid="stSidebar"] {
        background-color: #F5F5F7 !important;
        border-right: none !important;
        box-shadow: none !important;
    }
    section[data-testid="stSidebar"] > div,
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        background-color: #F5F5F7 !important;
        padding-left: 1.15rem !important;
        padding-right: 1.25rem !important;
        scrollbar-gutter: auto !important;
        scrollbar-width: none !important;
        overflow-x: hidden !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"]::-webkit-scrollbar {
        width: 0px !important;
        height: 0px !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        padding-top: 1.1rem !important;
        padding-bottom: 1.25rem !important;
        padding-left: 0 !important;
        padding-right: 0 !important;
        width: 100% !important;
        overflow: visible !important;
    }
    section[data-testid="stSidebar"] [data-testid="stVerticalBlock"],
    section[data-testid="stSidebar"] [data-testid="stElementContainer"],
    section[data-testid="stSidebar"] [data-testid="stRadio"],
    section[data-testid="stSidebar"] div[data-testid="stRadioGroup"],
    section[data-testid="stSidebar"] div[data-testid="stRadioGroup"] > div {
        width: 100% !important;
        overflow: visible !important;
    }

    /* Sidebar Brand Header */
    .sb-header-wrap {
        padding-bottom: 12px;
        margin-bottom: 8px;
        border-bottom: 1px solid #E5E5EA;
    }
    .sb-logos {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 8px;
    }
    .sb-logos img.logo-uum-sb {
        height: 26px;
        width: auto;
        display: block;
    }
    .sb-logos img.logo-sulam-sb {
        height: 30px;
        width: auto;
        display: block;
    }
    .sb-logo-sep {
        width: 1px;
        height: 22px;
        background: #D2D2D7;
    }
    .sb-kicker {
        font-size: 10.5px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #004E89;
        margin-bottom: 2px;
    }
    .sb-brand {
        font-size: 16.5px;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #1D1D1F;
        line-height: 1.22;
        margin: 0;
    }

    /* Connected Inverted-Notch Workspace Navigation (Scoped to stRadioGroup) */
    section[data-testid="stSidebar"] div[data-testid="stRadioGroup"] {
        display: flex !important;
        flex-direction: column !important;
        gap: 6px !important;
        padding: 8px 0 !important;
        width: 100% !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stRadioGroup"] > div {
        width: 100% !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] {
        position: relative !important;
        display: flex !important;
        align-items: center !important;
        width: 100% !important;
        box-sizing: border-box !important;
        margin: 0 !important;
        padding: 11px 14px 11px 42px !important;
        border-radius: 14px !important;
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
        cursor: pointer !important;
        overflow: visible !important;
        z-index: 1;
        transition:
            background-color 220ms var(--ease-hig),
            color 220ms var(--ease-hig),
            width 220ms var(--ease-hig),
            margin-right 220ms var(--ease-hig),
            padding-right 220ms var(--ease-hig) !important;
    }
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover {
        background-color: rgba(29, 29, 31, 0.05) !important;
    }

    /* Hide decorative default radio circle while keeping hidden native input accessible */
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div {
        position: static !important;
        width: 100% !important;
        display: flex !important;
        align-items: center !important;
    }
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]) {
        display: none !important;
    }

    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] div[data-testid="stMarkdownContainer"] {
        position: static !important;
        width: 100% !important;
    }
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] div[data-testid="stMarkdownContainer"] p {
        font-size: 13.8px !important;
        font-weight: 500 !important;
        line-height: 1.32 !important;
        color: #3A3A3C !important;
        margin: 0 !important;
        transition: color 220ms var(--ease-hig), font-weight 220ms var(--ease-hig) !important;
    }

    /* Left Cobalt Accent Indicator Pill */
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] div[data-testid="stMarkdownContainer"]::before {
        content: "";
        position: absolute;
        left: 7px;
        top: 50%;
        width: 3.5px;
        height: 20px;
        border-radius: 999px;
        background-color: #004E89;
        opacity: 0;
        transform: translateY(-50%) scaleY(0.3);
        transition: transform 220ms var(--ease-hig), opacity 220ms var(--ease-hig);
        pointer-events: none;
    }

    /* Inline Vector SVG Icons (SF-Symbols / Lucide Style — Zero Emojis) */
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] div[data-testid="stMarkdownContainer"]::after {
        content: "";
        position: absolute;
        left: 16px;
        top: 50%;
        width: 18px;
        height: 18px;
        background-color: #6E6E73;
        transform: translateY(-50%) scale(1);
        -webkit-mask-size: contain;
        mask-size: contain;
        -webkit-mask-repeat: no-repeat;
        mask-repeat: no-repeat;
        -webkit-mask-position: center;
        mask-position: center;
        transition: background-color 220ms var(--ease-hig), transform 220ms var(--ease-hig);
        pointer-events: none;
    }
    /* Icon 1: Easy Mode (Compass) */
    section[data-testid="stSidebar"] div[data-testid="stRadioGroup"] > div:nth-child(1) label[data-testid="stRadioOption"] div[data-testid="stMarkdownContainer"]::after {
        -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='10'/%3E%3Cpolygon points='16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76'/%3E%3C/svg%3E");
        mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='10'/%3E%3Cpolygon points='16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76'/%3E%3C/svg%3E");
    }
    /* Icon 2: Full Dashboard SNA & NLP (Analytics Bar Chart) */
    section[data-testid="stSidebar"] div[data-testid="stRadioGroup"] > div:nth-child(2) label[data-testid="stRadioOption"] div[data-testid="stMarkdownContainer"]::after {
        -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3 3v18h18'/%3E%3Cpath d='M18 17V9'/%3E%3Cpath d='M13 17V5'/%3E%3Cpath d='M8 17v-3'/%3E%3C/svg%3E");
        mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3 3v18h18'/%3E%3Cpath d='M18 17V9'/%3E%3Cpath d='M13 17V5'/%3E%3Cpath d='M8 17v-3'/%3E%3C/svg%3E");
    }
    /* Icon 3: Analyze Your Data CSV (Upload Cloud/Tray) */
    section[data-testid="stSidebar"] div[data-testid="stRadioGroup"] > div:nth-child(3) label[data-testid="stRadioOption"] div[data-testid="stMarkdownContainer"]::after {
        -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/%3E%3Cpolyline points='17 8 12 3 7 8'/%3E%3Cline x1='12' y1='3' x2='12' y2='15'/%3E%3C/svg%3E");
        mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/%3E%3Cpolyline points='17 8 12 3 7 8'/%3E%3Cline x1='12' y1='3' x2='12' y2='15'/%3E%3C/svg%3E");
    }
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover div[data-testid="stMarkdownContainer"]::after {
        background-color: #1D1D1F;
        transform: translateY(-50%) scale(1.06);
    }

    /* Top-Right & Bottom-Right Inverted Curved Fillets (::before & ::after on label) */
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]::before,
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]::after {
        content: "";
        position: absolute;
        right: 0;
        width: 14px;
        height: 14px;
        opacity: 0;
        pointer-events: none;
        transition: opacity 220ms var(--ease-hig);
    }
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]::before {
        top: -14px;
        background-image: radial-gradient(circle at 0 0, transparent 14px, #FFFFFF 14.4px) !important;
    }
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]::after {
        bottom: -14px;
        background-image: radial-gradient(circle at 0 100%, transparent 14px, #FFFFFF 14.4px) !important;
    }

    /* Active Connected Cutout State — Flush to Right Sidebar Edge */
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"],
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:has(input:checked) {
        background-color: #FFFFFF !important;
        width: calc(100% + 1.25rem) !important;
        margin-right: -1.25rem !important;
        padding-right: 1.65rem !important;
        border-radius: 14px 0 0 14px !important;
        z-index: 3;
    }
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"]::before,
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"]::after,
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:has(input:checked)::before,
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:has(input:checked)::after {
        opacity: 1;
    }
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] div[data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:has(input:checked) div[data-testid="stMarkdownContainer"] p {
        color: #004E89 !important;
        font-weight: 700 !important;
    }
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] div[data-testid="stMarkdownContainer"]::before,
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:has(input:checked) div[data-testid="stMarkdownContainer"]::before {
        opacity: 1;
        transform: translateY(-50%) scaleY(1);
    }
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] div[data-testid="stMarkdownContainer"]::after,
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:has(input:checked) div[data-testid="stMarkdownContainer"]::after {
        background-color: #004E89 !important;
        transform: translateY(-50%) scale(1.12);
    }

    /* Sidebar Footer Credit & Manual Button */
    .sb-footer-divider {
        border: none;
        border-top: 1px solid #E5E5EA;
        margin: 12px 0 10px 0;
    }
    .sb-credit {
        font-size: 12.2px;
        line-height: 1.45;
        color: #6E6E73;
        margin-top: 10px;
        text-align: left;
    }
    .sb-credit strong {
        color: #1D1D1F;
        font-weight: 600;
    }
    .sb-team-credit {
        font-size: 11.5px;
        line-height: 1.44;
        color: #71717A;
        margin-top: 6px;
        text-align: left;
    }
    .sb-team-credit span.sb-team-lbl {
        font-weight: 600;
        color: #71717A;
    }

    /* =====================================================================
       COMPACT TOP HEADER BAR WITH FULL OFFICIAL PROJECT TITLE (MAX 2 LINES)
       ===================================================================== */
    .hig-slim-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        padding: 4px 0 12px 0;
        margin-bottom: 14px;
        border-bottom: 1px solid #E5E5EA;
        flex-wrap: nowrap;
    }
    .hig-header-left {
        display: flex;
        align-items: center;
        gap: 10px;
        min-width: 0;
        flex: 1 1 auto;
    }
    .hig-header-logos {
        display: flex;
        align-items: center;
        gap: 7px;
        flex-shrink: 0;
    }
    .hig-header-logos img.logo-uum-hdr {
        height: 28px;
        width: auto;
        display: block;
    }
    .hig-header-logos img.logo-sulam-hdr {
        height: 32px;
        width: auto;
        display: block;
    }
    .hig-logo-sep {
        width: 1px;
        height: 22px;
        background-color: #D2D2D7;
    }
    .hig-title-block {
        min-width: 0;
        flex: 1 1 auto;
        max-width: 860px;
    }
    .hig-header-title {
        font-size: clamp(18px, 1.2vw, 19.5px) !important;
        font-weight: 700 !important;
        letter-spacing: -0.026em !important;
        color: #1D1D1F !important;
        line-height: 1.25 !important;
        margin: 0 !important;
        text-align: left !important;
        white-space: normal !important;
    }
    .hig-meta-pills {
        display: flex;
        align-items: center;
        gap: 6px;
        flex-wrap: nowrap;
        flex-shrink: 0;
    }
    .hig-pill {
        display: inline-flex;
        align-items: center;
        background-color: #F5F5F7;
        border: 1px solid #E5E5EA;
        border-radius: 999px;
        padding: 4px 10px;
        font-size: 11.5px;
        font-weight: 600;
        color: #1D1D1F;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
    }
    .hig-pill.accent {
        color: #004E89;
        border-color: rgba(0, 78, 137, 0.22);
        background-color: rgba(0, 78, 137, 0.05);
    }

    /* Structural Rules */
    .rule-thick {
        border: none;
        border-top: 1.5px solid #1D1D1F;
        margin: 0 0 18px 0;
    }
    .rule-thin {
        border: none;
        border-top: 1px solid #E5E5EA;
        margin: 14px 0;
    }

    /* Section Designations — Compact Above-the-Fold Rhythm */
    .sec-head {
        display: grid;
        grid-template-columns: auto minmax(0, 1fr);
        column-gap: 14px;
        align-items: baseline;
        border-top: 1px solid #E5E5EA;
        padding-top: 14px;
        margin: 22px 0 8px 0;
        text-align: left;
    }
    .sec-head.compact-top {
        border-top: none;
        padding-top: 2px;
        margin: 6px 0 6px 0;
    }
    .sec-num {
        font-size: clamp(24px, 2.2vw, 32px);
        font-weight: 800;
        line-height: 1;
        color: #004E89;
        font-variant-numeric: tabular-nums;
        letter-spacing: -0.03em;
    }
    .sec-title {
        font-size: 18px;
        font-weight: 700;
        letter-spacing: -0.015em;
        color: #1D1D1F;
        line-height: 1.26;
        text-align: left;
    }

    /* Plain-Language Reader Explanation Strip (Full-Width Justified Prose) */
    .swiss-explain {
        font-size: 14.5px;
        line-height: 1.56;
        color: #3A3A3C;
        margin: 0 0 12px 0;
        text-align: justify;
        text-justify: inter-word;
        -webkit-hyphens: auto;
        hyphens: auto;
        max-width: 960px;
    }
    .swiss-explain strong {
        color: #1D1D1F;
    }

    /* Metric Glossary Grid (inside User Manual dialog — narrow 3-col stays left-aligned) */
    .swiss-glossary {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 16px;
        margin: 6px 0 8px 0;
    }
    .swiss-gloss-item {
        grid-column: span 4;
        border-top: 1.5px solid #1D1D1F;
        padding-top: 10px;
        text-align: left;
    }
    .swiss-gloss-term {
        font-size: 12.2px;
        font-weight: 700;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: #004E89;
        margin-bottom: 5px;
        text-align: left;
    }
    .swiss-gloss-def {
        font-size: 14px;
        line-height: 1.55;
        color: #3A3A3C;
        text-align: left;
    }

    /* 12-Column KPI Strip (Left-Aligned) */
    .swiss-kpi-grid-12 {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 14px;
        margin-bottom: 16px;
    }
    .swiss-kpi {
        grid-column: span 3;
        background: #FFFFFF;
        border: 1px solid #E5E5EA;
        border-top: 2.5px solid #1D1D1F;
        border-radius: 10px !important;
        padding: 14px 16px;
        text-align: left;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        transition: border-color 220ms var(--ease-hig);
    }
    .swiss-kpi.accent {
        border-top: 2.5px solid #004E89;
    }
    .swiss-kpi-code {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #6E6E73;
        margin-bottom: 6px;
        text-align: left;
    }
    .swiss-kpi-num {
        font-size: clamp(24px, 2.1vw, 32px);
        font-weight: 800;
        line-height: 1.06;
        letter-spacing: -0.025em;
        color: #1D1D1F;
        font-variant-numeric: tabular-nums;
        text-align: left;
        overflow-wrap: break-word;
    }
    .swiss-kpi.accent .swiss-kpi-num {
        color: #004E89;
    }
    .swiss-kpi-sub {
        font-size: 13px;
        color: #6E6E73;
        margin-top: 8px;
        line-height: 1.42;
        font-variant-numeric: tabular-nums;
        text-align: left;
    }

    /* Editorial Callout Block (Full-Width Justified) */
    .swiss-note {
        background: #F5F5F7;
        border: 1px solid #E5E5EA;
        border-left: 3.5px solid #004E89;
        border-radius: 10px !important;
        padding: 12px 16px;
        margin: 10px 0 16px 0;
        text-align: justify;
        text-justify: inter-word;
        -webkit-hyphens: auto;
        hyphens: auto;
        font-size: 14.8px;
        line-height: 1.56;
        color: #3A3A3C;
    }
    .swiss-note strong {
        color: #1D1D1F;
        font-weight: 700;
    }
    .swiss-caption {
        font-size: 14px;
        color: #6E6E73;
        line-height: 1.52;
        margin: 8px 0 14px 0;
        text-align: justify;
        text-justify: inter-word;
        -webkit-hyphens: auto;
        hyphens: auto;
        font-variant-numeric: tabular-nums;
    }
    .swiss-caption strong {
        color: #1D1D1F;
    }
    .swiss-table-label {
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #1D1D1F;
        border-bottom: 1px solid #D2D2D7;
        padding-bottom: 6px;
        margin: 12px 0 8px 0;
        text-align: left;
    }
    .swiss-chart-title {
        font-size: 13.5px;
        font-weight: 700;
        letter-spacing: -0.01em;
        color: #1D1D1F;
        border-top: 1px solid #E5E5EA;
        padding-top: 10px;
        margin: 10px 0 3px 0;
        text-align: left;
        line-height: 1.35;
    }
    .swiss-chart-sub {
        font-size: 13.2px;
        color: #6E6E73;
        margin: 0 0 8px 0;
        text-align: left;
        line-height: 1.45;
    }

    /* Community Benefit Cards */
    .swiss-benefit-grid {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 16px;
        margin: 12px 0 22px 0;
    }
    .swiss-benefit-card {
        grid-column: span 6;
        background: #FFFFFF;
        border: 1px solid #E5E5EA;
        border-top: 3px solid #1D1D1F;
        border-radius: 10px !important;
        padding: 16px 18px;
        text-align: left;
    }
    .swiss-benefit-card.accent {
        border-top: 3px solid #004E89;
    }
    .swiss-benefit-num {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #004E89;
        margin-bottom: 5px;
        text-align: left;
    }
    .swiss-benefit-title {
        font-size: 16.5px;
        font-weight: 700;
        color: #1D1D1F;
        margin-bottom: 6px;
        line-height: 1.32;
        text-align: left;
    }
    .swiss-benefit-body {
        font-size: 14.5px;
        line-height: 1.58;
        color: #3A3A3C;
        margin: 0;
        text-align: justify;
        text-justify: inter-word;
        -webkit-hyphens: auto;
        hyphens: auto;
    }
    .swiss-benefit-meta {
        font-size: 12.8px;
        color: #6E6E73;
        margin-top: 10px;
        padding-top: 8px;
        border-top: 1px solid #E5E5EA;
        line-height: 1.45;
        text-align: left;
    }

    /* SULAM Optional Photo Showcase Card */
    .sulam-showcase-empty {
        background: #F5F5F7;
        border: 1px dashed #C7C7CC;
        border-radius: 12px;
        padding: 18px 20px;
        margin: 10px 0 18px 0;
        text-align: left;
    }
    .sulam-showcase-tag {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #004E89;
        margin-bottom: 4px;
    }
    .sulam-showcase-title {
        font-size: 15.8px;
        font-weight: 700;
        color: #1D1D1F;
        margin-bottom: 4px;
    }
    .sulam-showcase-desc {
        font-size: 14.2px;
        line-height: 1.55;
        color: #3A3A3C;
        margin: 0;
    }

    /* User Manual Step & Tip Cards */
    .manual-step-grid {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 14px;
        margin: 10px 0 20px 0;
    }
    .manual-step-card {
        grid-column: span 6;
        background: #FFFFFF;
        border: 1px solid #E5E5EA;
        border-top: 2.5px solid #1D1D1F;
        border-radius: 10px !important;
        padding: 16px 18px;
        text-align: left;
    }
    .manual-step-card.accent {
        border-top: 2.5px solid #004E89;
    }
    .manual-step-num {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #004E89;
        margin-bottom: 5px;
        text-align: left;
    }
    .manual-step-title {
        font-size: 16px;
        font-weight: 700;
        color: #1D1D1F;
        margin-bottom: 6px;
        line-height: 1.32;
        text-align: left;
    }
    .manual-step-body {
        font-size: 14.8px;
        line-height: 1.58;
        color: #3A3A3C;
        margin: 0;
        text-align: justify;
        text-justify: inter-word;
        -webkit-hyphens: auto;
        hyphens: auto;
    }

    /* Gephi Plate Frame */
    .gephi-plate {
        background: #FFFFFF;
        border: 1px solid #E5E5EA;
        border-top: 2.5px solid #1D1D1F;
        border-radius: 10px !important;
        padding: 12px 16px 10px 16px;
        margin-bottom: 10px;
        text-align: left;
    }
    .gephi-tag {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #004E89;
        font-variant-numeric: tabular-nums;
    }
    .gephi-title {
        font-size: 16px;
        font-weight: 700;
        color: #1D1D1F;
        margin: 3px 0 4px 0;
        line-height: 1.3;
    }
    .gephi-meta {
        font-size: 13.2px;
        color: #6E6E73;
        line-height: 1.45;
    }

    /* =====================================================================
       TABS — Concise 5-Tab Bar (Zero Horizontal Clipping on 1366px Screens)
       ===================================================================== */
    .stTabs [data-baseweb="tab-list"],
    .stTabs [role="tablist"] {
        gap: 18px !important;
        border-bottom: 1px solid #E5E5EA !important;
        padding-bottom: 0px !important;
        overflow-x: auto !important;
        flex-wrap: nowrap !important;
    }
    .stTabs [data-baseweb="tab"],
    .stTabs [role="tab"],
    .stTabs [data-testid="stTab"] {
        font-size: 14px !important;
        font-weight: 600 !important;
        letter-spacing: -0.01em !important;
        text-transform: none !important;
        color: #6E6E73 !important;
        padding: 9px 4px !important;
        background: transparent !important;
        white-space: nowrap !important;
        transition: color 220ms var(--ease-hig), border-color 220ms var(--ease-hig) !important;
    }
    .stTabs [role="tab"] p,
    .stTabs [data-testid="stTab"] p {
        font-size: 14px !important;
        font-weight: 600 !important;
        letter-spacing: -0.01em !important;
        text-transform: none !important;
        color: inherit !important;
        margin: 0 !important;
    }
    .stTabs [role="tab"]:hover,
    .stTabs [data-testid="stTab"]:hover {
        color: #1D1D1F !important;
    }
    .stTabs [aria-selected="true"] {
        color: #004E89 !important;
        border-bottom: 2.5px solid #004E89 !important;
    }
    .stTabs [aria-selected="true"] p {
        color: #004E89 !important;
        font-weight: 700 !important;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        background-color: #004E89 !important;
        height: 2.5px !important;
    }
    .stTabs [data-baseweb="tab-panel"],
    .stTabs [role="tabpanel"] {
        padding-top: 14px !important;
    }

    /* =====================================================================
       BUTTONS, MICRO-INTERACTIONS & ARROWS
       ===================================================================== */
    .stButton > button,
    .stDownloadButton > button {
        border-radius: 8px !important;
        border: 1px solid #D2D2D7 !important;
        background-color: #FFFFFF !important;
        color: #1D1D1F !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        letter-spacing: 0.01em !important;
        padding: 0.55rem 1rem !important;
        box-shadow: none !important;
        transition:
            background-color 220ms var(--ease-hig),
            border-color 220ms var(--ease-hig),
            color 220ms var(--ease-hig),
            transform 220ms var(--ease-hig) !important;
    }
    .stButton > button:hover,
    .stDownloadButton > button:hover {
        border-color: #004E89 !important;
        color: #004E89 !important;
        background-color: rgba(0, 78, 137, 0.04) !important;
    }
    .stButton > button[kind="primary"] {
        background-color: #004E89 !important;
        border-color: #004E89 !important;
        color: #FFFFFF !important;
    }
    .stButton > button[kind="primary"] p {
        color: #FFFFFF !important;
    }
    .stButton > button[kind="primary"] p::after {
        content: " →";
        display: inline-block;
        margin-left: 4px;
        transition: transform 220ms var(--ease-hig);
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #003B68 !important;
        border-color: #003B68 !important;
        color: #FFFFFF !important;
    }
    .stButton > button[kind="primary"]:hover p::after {
        transform: translateX(4px);
    }

    /* Sidebar Footer Manual Button Icon & Subtle Arrow */
    section[data-testid="stSidebar"] .stButton > button {
        background-color: #FFFFFF !important;
        border: 1px solid #D2D2D7 !important;
        border-radius: 10px !important;
        font-size: 13.2px !important;
        font-weight: 600 !important;
        color: #1D1D1F !important;
        justify-content: flex-start !important;
        padding: 0.52rem 0.85rem !important;
    }
    section[data-testid="stSidebar"] .stButton > button p::after {
        content: " →";
        display: inline-block;
        margin-left: 4px;
        color: #004E89;
        transition: transform 220ms var(--ease-hig);
    }
    section[data-testid="stSidebar"] .stButton > button:hover p::after {
        transform: translateX(4px);
    }

    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div,
    section[data-testid="stFileUploaderDropzone"],
    div[data-testid="stExpander"] {
        border-radius: 8px !important;
        border-color: #D2D2D7 !important;
        background-color: #FFFFFF !important;
        box-shadow: none !important;
        transition: border-color 220ms var(--ease-hig) !important;
    }
    div[data-testid="stExpander"] summary,
    div[data-testid="stExpander"] summary p {
        font-size: 13.2px !important;
        font-weight: 600 !important;
        letter-spacing: 0.01em !important;
        color: #1D1D1F !important;
    }
    .stSelectbox label, .stSlider label, .stRadio label[data-testid="stWidgetLabel"], .stMultiSelect label,
    .stTextInput label, .stFileUploader label, div[data-testid="stWidgetLabel"],
    div[data-testid="stWidgetLabel"] p {
        font-size: 11.5px !important;
        font-weight: 700 !important;
        letter-spacing: 0.06em !important;
        text-transform: uppercase !important;
        color: #6E6E73 !important;
    }

    /* Copyable Code Block — Multi-Line Hashtag Wrapping Without Clipping */
    div[data-testid="stCode"] pre,
    .stCodeBlock pre {
        background-color: #F5F5F7 !important;
        border: 1px solid #D2D2D7 !important;
        border-radius: 10px !important;
        padding: 14px 40px 14px 16px !important;
        color: #1D1D1F !important;
        font-size: 14.8px !important;
        font-weight: 600 !important;
        line-height: 1.6 !important;
        white-space: pre-wrap !important;
        word-break: break-word !important;
        overflow-wrap: anywhere !important;
        overflow-x: hidden !important;
    }
    div[data-testid="stCode"] code,
    div[data-testid="stCode"] code span,
    .stCodeBlock code,
    .stCodeBlock code span {
        white-space: pre-wrap !important;
        word-break: break-word !important;
        overflow-wrap: anywhere !important;
    }

    div[data-testid="stDataFrame"], table {
        font-variant-numeric: tabular-nums !important;
    }
    div[data-testid="stDataFrame"] {
        border: 1px solid #E5E5EA !important;
        border-radius: 10px !important;
        margin-bottom: 14px !important;
        --gdg-base-font-style: 14.5px -apple-system, BlinkMacSystemFont, 'Inter', Helvetica, Arial, sans-serif;
        --gdg-header-font-style: 700 13.8px -apple-system, BlinkMacSystemFont, 'Inter', Helvetica, Arial, sans-serif;
    }

    /* Operational Alert & Easy Mode Cards */
    .alert-card-grid {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 14px;
        margin: 10px 0 18px 0;
    }
    .alert-card {
        grid-column: span 4;
        background: #FFFFFF;
        border: 1px solid #E5E5EA;
        border-top: 3px solid #004E89;
        border-radius: 10px !important;
        padding: 16px 18px;
        text-align: left;
        display: flex;
        flex-direction: column;
        justify-content: flex-start;
        transition: border-color 220ms var(--ease-hig);
    }
    .alert-card.high-alert {
        border-top: 3px solid #B91C1C;
    }
    .status-badge {
        display: inline-block;
        width: fit-content;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        padding: 3px 9px;
        border-radius: 6px !important;
        background: #FFFFFF;
        margin-bottom: 8px;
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
        font-size: clamp(23px, 2.1vw, 30px);
        font-weight: 800;
        line-height: 1.08;
        letter-spacing: -0.025em;
        color: #1D1D1F;
        font-variant-numeric: tabular-nums;
        margin-bottom: 6px;
        text-align: left !important;
    }
    .alert-card.high-alert .alert-card-stat {
        color: #B91C1C;
    }
    .alert-card.action-card .alert-card-stat {
        color: #004E89;
    }
    .alert-card-title {
        font-size: 16px;
        font-weight: 700;
        color: #1D1D1F;
        line-height: 1.3;
        margin: 0 0 6px 0;
        text-align: left !important;
    }
    .alert-card-body,
    .alert-desc {
        font-size: 14.5px;
        line-height: 1.56;
        color: #3A3A3C;
        margin: 0;
        text-align: left !important;
    }

    /* Easy Mode Verified Reference Account Cards + Animated Arrow CTA */
    .ref-account-grid {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 14px;
        margin: 10px 0 20px 0;
    }
    .ref-account-card {
        grid-column: span 6;
        background: #FFFFFF;
        border: 1px solid #E5E5EA;
        border-top: 2.5px solid #1D1D1F;
        border-radius: 10px !important;
        padding: 16px 18px;
        text-align: left;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        gap: 12px;
        transition: border-color 220ms var(--ease-hig);
    }
    .ref-account-card:hover {
        border-color: #004E89;
    }
    .ref-account-meta {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #004E89;
        margin-bottom: 4px;
    }
    .ref-account-name {
        font-size: 17.5px;
        font-weight: 700;
        color: #1D1D1F;
        line-height: 1.25;
        margin: 0 0 5px 0;
        text-align: left !important;
    }
    .ref-account-desc,
    .contact-why {
        font-size: 14.6px;
        line-height: 1.56;
        color: #3A3A3C;
        margin: 0;
        text-align: left !important;
    }
    .ref-account-btn {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        width: fit-content;
        border: 1.5px solid #004E89;
        border-radius: 8px !important;
        padding: 7px 14px;
        font-size: 12.2px;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        color: #004E89 !important;
        background: #FFFFFF;
        text-decoration: none !important;
        transition:
            background-color 220ms var(--ease-hig),
            color 220ms var(--ease-hig),
            border-color 220ms var(--ease-hig);
    }
    .ref-account-btn .btn-arrow {
        display: inline-block;
        transition: transform 220ms var(--ease-hig);
    }
    .ref-account-btn:hover {
        background: #004E89 !important;
        color: #FFFFFF !important;
    }
    .ref-account-btn:hover .btn-arrow {
        transform: translateX(4px);
    }

    /* Responsive Breakpoints */
    @media (max-width: 960px) {
        .block-container {
            padding-left: 1.2rem !important;
            padding-right: 1.2rem !important;
        }
        .hig-slim-header {
            flex-wrap: wrap;
        }
        .hig-header-title {
            white-space: normal;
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
            row-gap: 4px;
        }
        .swiss-kpi, .swiss-gloss-item {
            grid-column: span 12;
        }
    }
    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            transition-duration: 0.01ms !important;
            animation-duration: 0.01ms !important;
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
SULAM_PHOTO_DIR = os.path.join(os.path.dirname(__file__), "assets", "sulam")
TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")

# Apple HIG Color Tokens
WHITE = "#FFFFFF"
BLACK = "#1D1D1F"
INK_BODY = "#3A3A3C"
INK_MUTED = "#6E6E73"
RULE_SUBTLE = "#E5E5EA"
ACCENT = "#004E89"

CHART_DARK = "#48484A"
CHART_MID = "#8E8E93"
CHART_LIGHT = "#D1D1D6"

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

# Bilingual human-readable network labels for public display
NETWORK_PUBLIC_NAMES_EN = {
    "10_ALL_TT_FB": "All Platforms Combined · TikTok + Facebook",
    "01_TT_Penternak": "TikTok — Farmers",
    "02_TT_Industri": "TikTok — Industry & Culinary",
    "03_TT_Agensi": "TikTok — Agencies & Media",
    "04_FB_Penternak": "Facebook — Farmer Groups",
    "05_FB_Industri": "Facebook — Industry & Suppliers",
    "06_FB_Agensi": "Facebook — Agency Pages",
    "07_MIX_Penternak_TT_FB": "Combined — Farmers · TikTok + Facebook",
    "08_MIX_Industri_TT_FB": "Combined — Industry · TikTok + Facebook",
    "09_MIX_Agensi_TT_FB": "Combined — Agencies · TikTok + Facebook",
}

NETWORK_PUBLIC_NAMES_BM = {
    "10_ALL_TT_FB": "Semua Platform Digabungkan · TikTok + Facebook",
    "01_TT_Penternak": "TikTok — Komuniti Penternak",
    "02_TT_Industri": "TikTok — Komuniti Industri & Kulinari",
    "03_TT_Agensi": "TikTok — Komuniti Agensi & Media",
    "04_FB_Penternak": "Facebook — Kumpulan Komuniti Penternak",
    "05_FB_Industri": "Facebook — Komuniti Industri & Pembekal",
    "06_FB_Agensi": "Facebook — Laman Komuniti Agensi",
    "07_MIX_Penternak_TT_FB": "Gabungan — Komuniti Penternak · TikTok + Facebook",
    "08_MIX_Industri_TT_FB": "Gabungan — Komuniti Industri · TikTok + Facebook",
    "09_MIX_Agensi_TT_FB": "Gabungan — Komuniti Agensi · TikTok + Facebook",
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
    """Apply clean Apple HIG typography, high-contrast labels, and zero-overlap spacing to Plotly figures."""
    font_stack = "-apple-system, BlinkMacSystemFont, Inter, Helvetica Neue, Helvetica, Arial, sans-serif"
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
        font=dict(family=font_stack, size=12.3, color=BLACK),
        plot_bgcolor=WHITE,
        paper_bgcolor=WHITE,
        height=height,
        margin=margin_cfg,
        showlegend=(legend_position != "none"),
        legend=legend_cfg,
        hoverlabel=dict(
            bgcolor=WHITE,
            bordercolor=BLACK,
            font=dict(family=font_stack, size=12.3, color=BLACK),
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
    # Ensure outside bar value labels and annotations always render in high-contrast #1D1D1F ink
    for tr in fig.data:
        if getattr(tr, "type", None) == "bar":
            tp = getattr(tr, "textposition", None)
            if tp == "outside" or (isinstance(tp, (list, tuple)) and "outside" in tp):
                tr.update(textfont=dict(color=BLACK, size=12.3, family=font_stack))
    if fig.layout.annotations:
        for ann in fig.layout.annotations:
            ann.font.color = BLACK
    return fig


def chart_header(title_text: str, subtitle_text: str = ""):
    sub_html = f'<div class="swiss-chart-sub">{subtitle_text}</div>' if subtitle_text else ""
    st.html(f'<div class="swiss-chart-title">{title_text}</div>{sub_html}')


def section_header(num: str, title: str, explain: str = "", compact_top: bool = False):
    exp_html = f'<p class="swiss-explain">{explain}</p>' if explain else ""
    cls = "sec-head compact-top" if compact_top else "sec-head"
    st.html(
        f'<div class="{cls}"><span class="sec-num">{num}</span><span class="sec-title">{title}</span></div>{exp_html}'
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
        f'{t("Panduan ini menerangkan langkah demi langkah cara menggunakan Mod Mudah, Papan Pemuka Penuh 5 tab, dan Analisis Data CSV dalam bahasa harian yang mudah difahami.", "This guide walks step by step through Easy Mode, the 5-tab Full Dashboard, and the CSV Data Analyzer in plain, everyday language.")}</div>'
    )

    # M1: How to Browse Community Insights
    section_header(
        "M1",
        t(
            "Cara Melayari Mod Mudah & Papan Pemuka Penuh",
            "How to Browse Easy Mode & Full Dashboard",
        ),
        t(
            "Mulakan di 'Mod Mudah' untuk ringkasan 4 langkah pantas mengikut peranan penternak, pembekal atau agensi, atau pilih 'Papan Pemuka Penuh' untuk meneroka 5 tab analitik lengkap.",
            "Start in 'Easy Mode' for a guided 4-step summary tailored to farmers, suppliers, and agencies, or choose 'Full Dashboard' to explore all 5 analytical tabs.",
        ),
        compact_top=True,
    )
    st.html(
        f"""
        <div class="manual-step-grid">
            <div class="manual-step-card accent">
                <div class="manual-step-num">{t("TAB 01 / RINGKASAN", "TAB 01 / OVERVIEW")}</div>
                <div class="manual-step-title">{t("Baca Kad Ringkasan & Tren Suku Tahun Q1–Q4", "Read Summary Cards & Quarterly Trends Q1–Q4")}</div>
                <p class="manual-step-body">{t("Mulakan dengan 4 kad nombor di bahagian atas untuk melihat jumlah perbincangan awam (10,699), akaun aktif (7,029), bilangan kumpulan (158), dan penghubung rentas peranan (61), diikuti tren Q1 hingga Q4.", "Start with the 4 top KPI cards showing total public posts (10,699), active accounts (7,029), distinct groups (158), and cross-role bridges (61), followed by Q1–Q4 trends.")}</p>
            </div>
            <div class="manual-step-card">
                <div class="manual-step-num">{t("TAB 02 / PETA RANGKAIAN", "TAB 02 / NETWORK MAPS")}</div>
                <div class="manual-step-title">{t("Teroka 20 Peta Rangkaian ForceAtlas2", "Explore All 20 ForceAtlas2 Network Maps")}</div>
                <p class="manual-step-body">{t("Pilih kumpulan komuniti daripada senarai pilihan. Gunakan Mod Paparan untuk membandingkan peta Jangkauan di sebelah kiri dan Penghubung di sebelah kanan, atau buka galeri penuh kesemua 20 peta.", "Pick a stakeholder view from the dropdown menu. Use View Mode to compare Direct Reach on the left and Bridges on the right, or open the gallery expander for all 20 maps.")}</p>
            </div>
            <div class="manual-step-card">
                <div class="manual-step-num">{t("TAB 03 / PEMPENGARUH", "TAB 03 / INFLUENCERS")}</div>
                <div class="manual-step-title">{t("Cari Akaun, Pempengaruh Utama & 61 Penghubung", "Search Accounts, Top Influencers & 61 Bridges")}</div>
                <p class="manual-step-body">{t("Taip nama akaun seperti roqisaif, Kedah, atau chesayang dalam kotak Cari Akaun untuk menapis carta serakan dan jadual serta-merta, klik 'Buka' untuk ke profil awam, atau muat turun senarai CSV.", "Type any handle such as roqisaif, Kedah, or chesayang in Search Account to filter both the scatter plot and table immediately, click 'Open' to visit the public profile, or export the filtered CSV.")}</p>
            </div>
            <div class="manual-step-card accent">
                <div class="manual-step-num">{t("TAB 04 & 05 / TOPIK & IMPAK SULAM", "TABS 04 & 05 / TOPICS & SULAM IMPACT")}</div>
                <div class="manual-step-title">{t("Semak Amaran Tekanan, Makanan Ikan & Impak SULAM", "Review Distress Alerts, Feed Audit & SULAM Impact")}</div>
                <p class="manual-step-body">{t("Di Tab 04, semak bar amaran tekanan Facebook (10.90%) lwn. TikTok (3.82%) serta puncak Q3 (6.09%) dan carian makanan ikan. Di Tab 05, lihat manfaat komuniti, sorotan agensi Kedah, dan galeri SULAM.", "In Tab 04, check the distress alert bar comparing Facebook (10.90%) vs. TikTok (3.82%), the Q3 peak (6.09%), and feed search. In Tab 05, review community benefits, Kedah agency spotlight, and the SULAM showcase.")}</p>
            </div>
        </div>
        """
    )

    # M2: How to Use the CSV Data Analyzer
    section_header(
        "M2",
        t(
            "Cara Menggunakan Analisis Data CSV",
            "How to Use CSV Data Analyzer",
        ),
        t(
            "Pilih 'Analisis Data CSV' di bar sisi kiri untuk menganalisis rekod komen atau interaksi komuniti anda sendiri dengan serta-merta.",
            "Select 'CSV Data Analyzer' in the left sidebar to analyze your own community comments or interaction export right away.",
        ),
    )
    st.html(
        f"""
        <div class="manual-step-grid">
            <div class="manual-step-card accent">
                <div class="manual-step-num">{t("LANGKAH 01 / SEDIAKAN FAIL", "STEP 01 / PREPARE FILE")}</div>
                <div class="manual-step-title">{t("Muat Turun Templat atau Cuba Demo 1-Klik", "Download Template or Try the 1-Click Live Demo")}</div>
                <p class="manual-step-body">{t("Tekan butang biru 'CUBA DEMO LANGSUNG 1-KLIK' untuk menguji sampel 250 baris serta-merta, atau muat turun Templat CSV Kosong sebagai rujukan.", "Click the cobalt 'TRY 1-CLICK LIVE DEMO' button to test the 250-row sample immediately, or download the blank CSV template as a guide.")}</p>
            </div>
            <div class="manual-step-card">
                <div class="manual-step-num">{t("LANGKAH 02 / MUAT NAIK", "STEP 02 / UPLOAD CSV")}</div>
                <div class="manual-step-title">{t("Pilih & Muat Naik Fail CSV Anda", "Select & Upload Your CSV File")}</div>
                <p class="manual-step-body">{t("Seret fail .csv ke dalam kotak muat naik. Sistem memproses baris interaksi secara automatik dan memaparkan pengesahan sebaik sahaja sedia.", "Drag your .csv file into the upload box. The engine validates interaction rows automatically and confirms once ready.")}</p>
            </div>
            <div class="manual-step-card">
                <div class="manual-step-num">{t("LANGKAH 03 / PEMETA LAJUR", "STEP 03 / COLUMN MAPPER")}</div>
                <div class="manual-step-title">{t("Padankan Nama Lajur Tersuai", "Match Custom Columns Automatically")}</div>
                <p class="manual-step-body">{t("Jika fail CSV anda menggunakan nama lajur berbeza, Pembantu Pemetaan Lajur dibuka secara automatik untuk memadankan <code>author</code>, <code>target_author</code>, dan <code>text</code>.", "If your CSV uses custom headers, the Column Mapping Helper opens automatically to map <code>author</code>, <code>target_author</code>, and <code>text</code>.")}</p>
            </div>
            <div class="manual-step-card accent">
                <div class="manual-step-num">{t("LANGKAH 04 / HASIL & EKSPORT", "STEP 04 / RESULTS & EXPORT")}</div>
                <div class="manual-step-title">{t("Teroka 3 Tab Keputusan & Eksport CSV", "Explore 3 Result Tabs & Export CSVs")}</div>
                <p class="manual-step-body">{t("Semak graf rangkaian interaktif di Tab 01, taburan topik & tekanan di Tab 02, dan muat turun fail CSV sedia Excel/Gephi di Tab 03.", "Inspect the interactive network in Tab 01, topic & distress charts in Tab 02, and download Excel/Gephi-ready CSVs in Tab 03.")}</p>
            </div>
        </div>
        """
    )

    # M3: Simple Metric Glossary
    section_header(
        "M3",
        t(
            "Glosari Metrik Mudah",
            "Simple Metric Glossary",
        ),
        t(
            "Rujuk penjelasan ringkas di bawah untuk memahami maksud setiap skor rangkaian dan topik tanpa istilah teknikal.",
            "Use these everyday explanations to see what each network and topic score tells you without technical jargon.",
        ),
    )
    st.html(
        f"""
        <div class="swiss-glossary">
            <div class="swiss-gloss-item">
                <div class="swiss-gloss-term">{t("Jangkauan · Degree", "Reach · Degree")}</div>
                <div class="swiss-gloss-def">{t("Mengira berapa ramai pengguna berbeza yang berinteraksi terus dengan sesuatu akaun. Nilai tinggi bermakna audiens langsung yang luas.", "Counts how many different people directly commented on or replied to an account. Higher means wider direct visibility.")}</div>
            </div>
            <div class="swiss-gloss-item">
                <div class="swiss-gloss-term">{t("Peranan Penghubung · Betweenness", "Bridge Role · Betweenness")}</div>
                <div class="swiss-gloss-def">{t("Mengukur kekerapan sesuatu akaun menjadi jambatan antara kumpulan berbeza seperti penternak, industri dan agensi.", "Shows how often an account acts as a bridge linking separate circles across farmers, industry, and agencies.")}</div>
            </div>
            <div class="swiss-gloss-item">
                <div class="swiss-gloss-term">{t("Pengaruh Komuniti (CbC)", "Community Influence (CbC)")}</div>
                <div class="swiss-gloss-def">{t("Menimbang sambungan akaun mengikut saiz kumpulan komuniti yang dicapainya—menonjolkan rakan komuniti yang benar-benar berimpak.", "Weights an account's links by the size of the community groups they reach—highlighting steady, high-impact partners.")}</div>
            </div>
            <div class="swiss-gloss-item">
                <div class="swiss-gloss-term">{t("Kedalaman Teras · K-Core", "Core Depth · K-Core")}</div>
                <div class="swiss-gloss-def">{t("Menunjukkan sejauh mana akaun berada dalam kelompok teras aktif, membezakan pengamal tetap daripada catatan tular sekali lalu.", "Shows how deeply an account sits inside the tightest active inner circle, separating trusted regulars from one-off viral posts.")}</div>
            </div>
            <div class="swiss-gloss-item">
                <div class="swiss-gloss-term">{t("Pemisahan Kumpulan · Modulariti Q", "Group Separation · Modularity Q")}</div>
                <div class="swiss-gloss-def">{t("Skala 0 hingga 1. Nilai melebihi 0.7 bermakna perbincangan terbahagi kepada banyak kelompok komuniti yang jarang bercampur.", "A 0-to-1 score. Values above 0.7 mean discussions happen in strongly separated islands that rarely mix.")}</div>
            </div>
            <div class="swiss-gloss-item">
                <div class="swiss-gloss-term">{t("Tekanan Akuakultur · Distress", "Aquaculture Distress")}</div>
                <div class="swiss-gloss-def">{t("Mengesan luahan masalah mendesak seperti kematian ikan, penyakit, air keruh atau hanyir, dan kenaikan kos makanan pelet.", "Flags urgent farming challenges such as fish mortality, disease, murky water or muddy hanyir taste, and rising pellet costs.")}</div>
            </div>
        </div>
        """
    )

    # M4: Quick Tips for Older / First-Time Users
    section_header(
        "M4",
        t(
            "Tip Pantas untuk Warga Emas & Pengguna Kali Pertama",
            "Quick Tips for Seniors & First-Time Users",
        ),
    )
    st.html(
        f"""
        <div class="manual-step-grid">
            <div class="manual-step-card">
                <div class="manual-step-num">{t("TIP 01 / KEBOLEHBACAAN", "TIP 01 / READABILITY")}</div>
                <div class="manual-step-title">{t("Aktifkan Teks Besar Bila-bila Masa", "Turn On Large Text Anytime")}</div>
                <p class="manual-step-body">{t("Aktifkan suis <strong>Teks Besar · Mesra Warga Emas</strong> di bar sisi kiri untuk membesarkan tulisan kepada 17–18px dengan kontras tinggi dan jarak baris selesa.", "Turn on the <strong>Large Text · Senior Friendly</strong> toggle in the left sidebar to enlarge text to 17–18px with high-contrast ink and generous line height.")}</p>
            </div>
            <div class="manual-step-card accent">
                <div class="manual-step-num">{t("TIP 02 / DWI-BAHASA", "TIP 02 / BILINGUAL")}</div>
                <div class="manual-step-title">{t("Tukar BM / EN Tanpa Hilang Paparan", "Switch BM / EN Without Losing Your Place")}</div>
                <p class="manual-step-body">{t("Tukar antara Bahasa Melayu dan Bahasa Inggeris pada bila-bila masa—ruang kerja, tab aktif, carian dan fail CSV anda kekal terpelihara.", "Switch between Bahasa Melayu and English anytime—your active workspace, tab, search query, and uploaded CSV stay intact.")}</p>
            </div>
        </div>
        """
    )


@st.dialog("Panduan Pengguna / User Manual", width="large")
def open_user_manual_dialog():
    render_user_manual()


def render_easy_mode(data: dict, lang: str):
    """Guided 4-step Easy Mode workspace for farmers, suppliers, agency officers, and seniors."""
    # Step 1: Role Selector
    section_header(
        "01",
        t("Pilih Peranan Anda", "Choose Your Role"),
        t(
            "Pilih peranan anda di bawah untuk melihat amaran utama, akaun rujukan disahkan, tanda pagar berguna dan ringkasan topik dalam bahasa harian.",
            "Pick your role below to see tailored alerts, verified public accounts, copyable hashtags, and a 30-second topic summary in plain language.",
        ),
        compact_top=True,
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
                t("Tiada Panduan Bahan Mentah Pelet", "No Public Raw-Material Feed Guides"),
                t(
                    "Walaupun ada 96 perbincangan makanan ikan, 0 sumber awam menyenaraikan tempat membeli bahan mentah pelet. Rancang hasil juga untuk lonjakan permintaan 4x–7x pada Q3–Q4 (79.1%).",
                    "Despite 96 feed threads, 0 public sources explain where to buy pellet raw materials. Follow trusted feed-saving accounts below and plan harvests for the Q3–Q4 4x–7x demand surge (79.1%).",
                ),
            ),
        ],
        "supplier": [
            (
                "action-card",
                "action",
                t("PELUANG JUALAN", "SALES WINDOW"),
                "79.1%",
                t("Lonjakan Permintaan Besar Pada Q3–Q4", "Q3–Q4 Demand Surge Window"),
                t(
                    "Sebanyak 79.1% perbincangan tahunan berlaku pada Q3–Q4, iaitu 4x–7x lebih tinggi berbanding Q1. Sediakan stok benih, tilapia saiz tuaian dan promosi sebelum Q3 bermula.",
                    "Q3–Q4 hold 79.1% of yearly posts—4x–7x higher than Q1 volume. Prepare fingerlings, harvest-size tilapia, and promotional posts ahead of Q3.",
                ),
            ),
            (
                "action-card",
                "action",
                t("TINDAKAN", "ACTION"),
                t("0 Direktori", "0 Directories"),
                t("Peluang Terbuka: Bahan Mentah Pelet", "Unmet Market Gap: Pellet Raw Materials"),
                t(
                    "Sifar direktori awam menyenaraikan pembekal bahan mentah pelet walaupun penternak kerap mengadu kos tinggi. Kongsikan harga dan saluran bekalan jelas untuk menarik pembeli.",
                    "Zero public directories list pellet raw-material suppliers even as farmers cite high feed costs. Publishing clear prices and supply options meets urgent demand.",
                ),
            ),
            (
                "high-alert",
                "danger",
                t("AMARAN TINGGI", "HIGH ALERT"),
                "10.90% vs. 3.82%",
                t("Masalah Tertumpu Di Facebook, Resipi Di TikTok", "Problems On Facebook, Recipes On TikTok"),
                t(
                    "Facebook merekodkan hampir 3x kadar tekanan (10.90%) berbanding TikTok (3.82%) dan memuncak pada Q3 (6.09%). Padankan promosi resipi TikTok dengan jualan terus B2B di Facebook.",
                    "Facebook carries nearly 3x more urgent problem threads (10.90%) than TikTok (3.82%), peaking in Q3 (6.09%). Pair TikTok culinary reach with Facebook B2B supply support.",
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
                    "Perbincangan berkaitan agensi mencatatkan tekanan 7.44%, manakala Facebook (10.90%) hampir 3x lebih tinggi berbanding TikTok (3.82%). Utamakan balasan dua hala di laman Facebook DOF negeri.",
                    "Agency-linked threads show 7.44% distress, and Facebook distress (10.90%) is nearly 3x TikTok (3.82%). Prioritize rapid two-way replies on state DOF Facebook pages.",
                ),
            ),
            (
                "high-alert",
                "danger",
                t("AMARAN TINGGI", "HIGH ALERT"),
                "6.09%",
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
                t("Tutup Jurang Bahan Mentah Pelet", "Close The Raw-Material Feed Gap"),
                t(
                    "Terdapat 0 panduan awam yang menyenaraikan sumber bahan mentah pelet yang sah. Menerbitkan direktori pembekal dan panduan makanan alternatif yang disahkan akan membantu penternak kecil.",
                    "Zero public guides list where to source raw pellet ingredients. Publishing a verified DOF supplier and alternative-feed directory closes the community's top input gap.",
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
                    "Contoh terbaik hab agensi Facebook dua hala dengan 68 pengulas aktif untuk program pengembangan dan maklum balas penternak.",
                    "Benchmark two-way Facebook agency hub with 68 active commenters for extension outreach and farmer feedback.",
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
                    "Akaun berjangkauan tertinggi dalam rangkaian agensi TikTok dengan 674 pautan—berkesan untuk hebahan kesedaran pantas.",
                    "Highest-reach account in the TikTok agency network with 674 links—effective for rapid public awareness campaigns.",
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

    btn_text_only = t("BUKA PROFIL AWAM", "OPEN PUBLIC PROFILE")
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
            f'<a class="ref-account-btn" href="{url_esc}" target="_blank" rel="noopener noreferrer">'
            f'<span>{btn_text_only}</span><span class="btn-arrow">→</span></a>'
            f'</div>'
        )
    more_contacts_note = t(
        "Ingin cari lebih banyak akaun? Buka <strong>Papan Pemuka Penuh → 03 Pempengaruh</strong> untuk mencari kesemua 61 penghubung rentas peranan dan 7,029 akaun.",
        "Looking for more contacts? Switch to <strong>Full Dashboard → 03 Influencers</strong> to search all 61 cross-role bridges and 7,029 accounts.",
    )
    st.html(
        f'<div class="ref-account-grid" style="margin-bottom: 10px;">{"".join(ref_parts)}</div>'
        f'<p class="swiss-caption" style="margin: 0 0 18px 0;">{more_contacts_note}</p>'
    )

    # Step 4: Single Clean Copyable Hashtag Block + 30-Second Visual Summary
    section_header(
        "04",
        t("Tanda Pagar Disyorkan & Ringkasan Visual 30 Saat", "Recommended Hashtags & 30-Second Visual Summary"),
        t(
            "Salin tanda pagar ini dengan satu klik untuk carian atau hantaran anda, dan lihat carta ringkas 6 topik utama komuniti.",
            "Copy these hashtags in one click for your searches or posts, and scan the 6 most discussed aquaculture topics at a glance.",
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
            t("Klik ikon salin di penjuru kanan kotak di bawah untuk menyalin semua tanda pagar serentak.", "Click the copy icon in the top-right corner of the box below to copy all hashtags at once."),
        )
        st.code(" ".join(role_tags), language=None)
        ht_tip = t(
            "Gunakan 2–3 tanda pagar ini semasa memuat naik kandungan atau mencari pembekal dan bantuan teknikal tempatan.",
            "Include 2–3 of these hashtags when posting updates or searching for trusted local suppliers and technical tips.",
        )
        st.html(f'<p class="swiss-caption">{ht_tip}</p>')

    with c_chart:
        chart_header(
            t("6 Topik Utama Komuniti Tilapia", "Top 6 Tilapia Community Topics"),
            t("Peratusan daripada 10,699 catatan awam: benih & jual beli paling tinggi, manakala panduan makanan ikan paling rendah.", "Share of 10,699 public posts: fingerlings & trade lead, while fish feed advice lags behind."),
        )
        corpus_easy = data["corpus"]
        topic_specs = [
            ("T4_Seed_Trade_Pricing", t("Benih, Jual Beli & Harga", "Fingerlings, Trade & Prices")),
            ("T5_Culinary_Consumer_Demand", t("Resipi & Permintaan Pengguna", "Recipes & Consumer Demand")),
            ("T2_Water_Pond_RAS_Setup", t("Kualiti Air, Kolam & Tangki", "Water Quality, Ponds & Tanks")),
            ("T3_Disease_Mortality_Distress", t("Penyakit, Kematian & Masalah", "Disease, Mortality & Problems")),
            ("T6_Agency_Extension_Support", t("Bantuan Agensi & Kursus DOF", "Agency Help & DOF Courses")),
            ("T1_Feed_Input_Costs", t("Makanan Ikan, Pelet & Kos", "Fish Feed, Pellets & Costs")),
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
                textfont=dict(color=BLACK, size=12.5),
                cliponaxis=False,
                hovertext=hover_lbls,
                hoverinfo="text",
            )
        )
        apply_swiss_plot(fig_easy, height=320, horizontal=True, legend_position="none")
        max_pct = float(t_df["Pct"].max()) if len(t_df) else 20.0
        fig_easy.update_xaxes(range=[0, max_pct * 1.28], title_text=t("% Catatan Awam", "% of Public Posts"), automargin=True)
        fig_easy.update_yaxes(title_text="", automargin=True)
        fig_easy.update_layout(margin=dict(t=12, b=40, l=10, r=42))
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


# --- Sidebar: Apple HIG Connected Navigation Rail + Language & Accessibility ---
with st.sidebar:
    logos_html = ""
    if UUM_B64 and SULAM_B64:
        logos_html = (
            f'<div class="sb-logos">'
            f'<img class="logo-uum-sb" src="data:image/png;base64,{UUM_B64}" alt="Universiti Utara Malaysia logo">'
            f'<div class="sb-logo-sep"></div>'
            f'<img class="logo-sulam-sb" src="data:image/png;base64,{SULAM_B64}" alt="SULAM Service Learning Malaysia logo">'
            f'</div>'
        )
    st.html(
        f'<div class="sb-header-wrap">'
        f'{logos_html}'
        f'<div class="sb-kicker">STISK3123 · UUM SULAM</div>'
        f'<div class="sb-brand">{t("Wawasan Komuniti Tilapia", "Tilapia Community Insights")}</div>'
        f'</div>'
    )
    lang = st.segmented_control(
        t("BAHASA / LANGUAGE", "LANGUAGE / BAHASA"),
        options=["BM", "EN"],
        format_func=lambda x: "BM" if x == "BM" else "EN",
        required=True,
        key="lang",
        on_change=_on_lang_change,
        width="stretch",
    )
    if st.session_state.get("operating_mode") not in ("simple", "dashboard", "upload"):
        st.session_state["operating_mode"] = "simple"
    mode = st.radio(
        t("RUANG KERJA", "WORKSPACE"),
        ["simple", "dashboard", "upload"],
        format_func=lambda m, _l=lang: {
            "simple": tl(_l, "Mod Mudah", "Easy Mode"),
            "dashboard": tl(_l, "Papan Pemuka Penuh", "Full Dashboard"),
            "upload": tl(_l, "Analisis Data CSV", "CSV Data Analyzer"),
        }[m],
        key="operating_mode",
    )
    large_text = st.toggle(
        t("Teks Besar · Mesra Warga Emas", "Large Text · Senior Friendly"),
        value=False,
        key="large_text",
        help=t(
            "Besarkan teks kepada 17–18px dengan kontras tinggi dan jarak baris lebih luas di semua paparan.",
            "Enlarge text to 17–18px with high-contrast ink and generous line spacing across all workspaces.",
        ),
    )
    st.html('<hr class="sb-footer-divider">')
    if st.button(
        t("Panduan Pengguna", "User Manual"),
        key="open_manual_btn",
        width="stretch",
    ):
        open_user_manual_dialog()
    credit_sub = t("Pusat Pengajian Pengkomputeran, UUM", "School of Computing, UUM")
    sup_lbl = t("Penyelia:", "Supervisor:")
    team_lbl = t("Kumpulan:", "Team:")
    st.html(
        f'<div class="sb-credit"><strong>UUM SOC · SULAM 2026</strong><br>{credit_sub}</div>'
        f'<div class="sb-team-credit">'
        f'<span class="sb-team-lbl">{sup_lbl}</span> Assoc. Prof. Ts. Dr. Juhaida Abu Bakar<br>'
        f'<span class="sb-team-lbl">{team_lbl}</span> Alarijha A/P Amuthan, Adil Muhammad Fauzil Muttaqien, Tan Sue Ann'
        f'</div>'
    )

# --- Global Large Text / Senior Accessibility CSS Override ---
if large_text:
    st.html(
        """
        <style>
        html, body, [class*="css"], .stApp {
            font-size: 17.5px !important;
            color: #1D1D1F !important;
            line-height: 1.65 !important;
        }
        .stMarkdown, .stMarkdown p, .stMarkdown li,
        div[data-testid="stMarkdownContainer"] p,
        div[data-testid="stMarkdownContainer"] li,
        .swiss-explain, .swiss-note,
        .swiss-benefit-body, .manual-step-body,
        .swiss-gloss-def, .alert-card-body, .ref-account-desc,
        .sulam-showcase-desc {
            font-size: 17.5px !important;
            line-height: 1.65 !important;
            color: #1D1D1F !important;
        }
        .swiss-caption, .swiss-chart-sub, .swiss-kpi-sub,
        .swiss-benefit-meta, .gephi-meta, .sb-credit {
            font-size: 16.5px !important;
            line-height: 1.62 !important;
            color: #1D1D1F !important;
        }
        .swiss-benefit-title, .manual-step-title, .alert-card-title,
        .ref-account-name, .gephi-title, .sulam-showcase-title {
            font-size: 19.5px !important;
            line-height: 1.35 !important;
            color: #1D1D1F !important;
        }
        .hig-header-title {
            font-size: 18px !important;
            line-height: 1.25 !important;
            letter-spacing: -0.026em !important;
            color: #1D1D1F !important;
        }
        .hig-pill {
            font-size: 11.8px !important;
        }
        .swiss-chart-title, .swiss-table-label, .swiss-kpi-code {
            font-size: 14.8px !important;
            color: #1D1D1F !important;
        }
        .stMarkdown table, .stMarkdown th, .stMarkdown td,
        div[data-testid="stMarkdownContainer"] table {
            font-size: 17px !important;
            line-height: 1.65 !important;
            color: #1D1D1F !important;
        }
        div[data-testid="stDataFrame"] {
            --gdg-base-font-style: 17px -apple-system, BlinkMacSystemFont, 'Inter', Helvetica, Arial, sans-serif !important;
            --gdg-header-font-style: 700 16px -apple-system, BlinkMacSystemFont, 'Inter', Helvetica, Arial, sans-serif !important;
        }
        .stTabs [data-baseweb="tab-list"],
        .stTabs [role="tablist"] {
            gap: 14px !important;
        }
        .stTabs [data-baseweb="tab"],
        .stTabs [role="tab"],
        .stTabs [data-testid="stTab"],
        .stTabs [role="tab"] p,
        .stTabs [data-testid="stTab"] p {
            font-size: 15.5px !important;
            color: #1D1D1F !important;
        }
        .stTabs [aria-selected="true"],
        .stTabs [aria-selected="true"] p {
            color: #004E89 !important;
        }
        div[data-baseweb="select"],
        div[data-baseweb="input"] input,
        div[data-testid="stButtonGroup"] button,
        div[data-testid="stButtonGroup"] button p,
        button[data-variant="segmented_control"],
        button[data-variant="segmented_control"] p,
        .stButton > button,
        .stDownloadButton > button,
        div[data-testid="stExpander"] summary,
        div[data-testid="stExpander"] summary p,
        section[data-testid="stSidebar"] label p,
        .stSelectbox label, .stSlider label, .stRadio label, .stMultiSelect label,
        .stTextInput label, .stFileUploader label, div[data-testid="stWidgetLabel"],
        div[data-testid="stWidgetLabel"] p {
            font-size: 16px !important;
            line-height: 1.5 !important;
            color: #1D1D1F !important;
        }
        section[data-testid="stSidebar"] label[data-testid="stRadioOption"] div[data-testid="stMarkdownContainer"] p {
            font-size: 15px !important;
            color: #1D1D1F !important;
        }
        section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] div[data-testid="stMarkdownContainer"] p,
        section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:has(input:checked) div[data-testid="stMarkdownContainer"] p {
            color: #004E89 !important;
        }
        div[data-testid="stCode"] pre,
        .stCodeBlock pre {
            font-size: 17px !important;
            color: #1D1D1F !important;
            white-space: pre-wrap !important;
            word-break: break-word !important;
            overflow-wrap: anywhere !important;
        }
        .stButton > button[kind="primary"],
        .stButton > button[kind="primary"] p {
            color: #FFFFFF !important;
        }
        .ref-account-btn {
            font-size: 15.5px !important;
            color: #004E89 !important;
        }
        .ref-account-btn:hover {
            color: #FFFFFF !important;
        }
        .status-badge.danger {
            font-size: 13.5px !important;
            color: #B91C1C !important;
        }
        .status-badge.action {
            font-size: 13.5px !important;
            color: #004E89 !important;
        }
        </style>
        """
    )

# --- Compact Top Institutional Header Bar With Full Official Project Title ---
hdr_logos_html = ""
if UUM_B64 and SULAM_B64:
    hdr_logos_html = (
        f'<div class="hig-header-logos">'
        f'<img class="logo-uum-hdr" src="data:image/png;base64,{UUM_B64}" alt="Universiti Utara Malaysia">'
        f'<div class="hig-logo-sep"></div>'
        f'<img class="logo-sulam-hdr" src="data:image/png;base64,{SULAM_B64}" alt="SULAM Service Learning Malaysia">'
        f'</div>'
    )
hdr_title_txt = t(
    "Pengenalpastian Pempengaruh Berasaskan Komuniti dan Penglibatan Pemegang Taruh dalam Rangkaian Sosial Industri Tilapia",
    "Community-Based Influencer Identification and Stakeholder Engagement in Tilapia Industry Social Networks",
)
pill_items = t("10,699 Item", "10,699 Items")
pill_accts = t("7,029 Akaun", "7,029 Accounts")
st.html(
    f"""
    <div class="hig-slim-header">
        <div class="hig-header-left">
            {hdr_logos_html}
            <div class="hig-title-block">
                <h1 class="hig-header-title">{hdr_title_txt}</h1>
            </div>
        </div>
        <div class="hig-meta-pills" aria-label="Corpus Metadata">
            <span class="hig-pill accent">{pill_items} · {pill_accts} · Q1–Q4 2026</span>
        </div>
    </div>
    """
)

# ==============================================================================
# WORKSPACE: FULL DASHBOARD (SNA & NLP — 5 STREAMLINED TABS)
# ==============================================================================
if mode == "dashboard":
    data = load_preloaded()

    main_tab_labels = get_main_tab_labels(lang)
    if st.session_state.get("main_tabs") not in main_tab_labels:
        idx_m = min(max(0, int(st.session_state.get("active_main_tab_idx", 0))), len(main_tab_labels) - 1)
        st.session_state["main_tabs"] = main_tab_labels[idx_m]

    t1, t2, t3, t4, t5 = st.tabs(
        main_tab_labels,
        key="main_tabs",
        on_change=_on_main_tab_change,
    )

    # ------------------------------------------------------------------
    # TAB 01: OVERVIEW & Q1-Q4 TEMPORAL DYNAMICS
    # ------------------------------------------------------------------
    with t1:
        swiss_kpi_row([
            (t("PERBINCANGAN AWAM", "PUBLIC DISCUSSIONS"), "10,699", "TikTok 9,837 | Facebook 862 · Q1–Q4", True),
            (t("AKAUN AKTIF", "ACTIVE ACCOUNTS"), "7,029", t("7,168 pautan interaksi | 71.8% terhubung", "7,168 interaction links | 71.8% connected"), False),
            (t("KUMPULAN BERBEZA", "DISTINCT GROUPS"), "158", t("Pemisahan komuniti Q = 0.952", "Community separation Q = 0.952"), False),
            (t("PENGHUBUNG RENTAS PERANAN", "CROSS-ROLE BRIDGES"), "61", t("Akaun menghubungkan penternak, industri & agensi", "Accounts connecting farmers, industry & agencies"), True),
        ])

        st.html(
            f'<div class="swiss-note"><strong>{t("MAKSUDNYA UNTUK KOMUNITI — ", "WHAT THIS MEANS FOR THE COMMUNITY — ")}</strong>'
            f'{t("TikTok berfungsi seperti saluran siaran luas di mana ribuan penonton mengikuti pencipta kandungan individu, manakala Facebook berfungsi seperti bilik nasihat yang rapat dengan ketumpatan kumpulan 10x–45x lebih tinggi di mana komuniti penternak menyelesaikan masalah kolam dan berjual beli benih. Merentasi kedua-dua platform, <strong>71.8%</strong> akaun aktif bersambung dalam satu jaringan yang disatukan oleh hanya <strong>61 akaun penghubung rentas peranan</strong>.", "TikTok works like a wide broadcast channel where thousands of viewers follow individual creators, while Facebook works like small, tightly knit advisory rooms with 10x–45x higher group density where farmers troubleshoot pond problems and trade fingerlings. Across both platforms, <strong>71.8%</strong> of active accounts link into one connected web held together by just <strong>61 cross-role bridge accounts</strong>.")}</div>'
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
                t("Pertumbuhan Rangkaian Suku Tahun — Akaun Aktif lwn. Pautan", "Quarterly Network Growth — Active Accounts vs. Links"),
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
                t("Trajektori Topik & Tekanan Suku Tahun", "Quarterly Topics & Distress Trajectory"),
                t("Peratusan catatan mengikut suku tahun: kulinari mendahului Q1, benih/jualan mendahului Q2–Q4, dan tekanan memuncak pada Q3.", "Share of posts by quarter: culinary chatter leads Q1, seed/trade leads Q2–Q4, and distress spikes in Q3."),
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

        st.html(f'<div class="swiss-table-label">{t("JADUAL RINGKASAN SUKU TAHUN · Q1–Q4 2026", "QUARTERLY SUMMARY TABLE · Q1–Q4 2026")}</div>')
        q_disp = q_df[["Quarter", "Total_Items", "SNA_Nodes", "SNA_Edges", "Distress_Pct", "Top_Domain_Theme", "Top_Degree_Hub", "Top_Betweenness_Bridge", "Modularity_Q", "LCC_Pct", "TT_Items", "FB_Items"]].copy()
        q_disp.columns = [
            t("Suku", "Quarter"),
            t("Jumlah Item", "Total Items"),
            t("Akaun", "Accounts"),
            t("Pautan", "Links"),
            t("Tekanan %", "Distress %"),
            t("Topik Utama", "Leading Topic"),
            t("Hab Jangkauan Tertinggi", "Top Reach Hub"),
            t("Akaun Penghubung Tertinggi", "Top Bridge Account"),
            t("Modulariti Q", "Modularity Q"),
            t("Teras Terhubung %", "Connected Core %"),
            "TikTok",
            "Facebook",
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
        m_disp = merged_master[["Network View", "nodes", "edges", "modularity_Q", "bridges_multi_role", "top_cbc_account", "max_cbc", "largest_component_pct", "max_k_core", "density", "avg_clustering_coeff"]].copy()
        m_disp.columns = [
            t("Paparan Rangkaian", "Network View"),
            t("Akaun", "Accounts"),
            t("Pautan", "Links"),
            t("Modulariti Q", "Modularity Q"),
            t("Penghubung Rentas Peranan", "Cross-Role Bridges"),
            t("Akaun CbC Tertinggi", "Top CbC Account"),
            t("Skor CbC Tertinggi", "Top CbC Score"),
            t("Teras Terhubung %", "Connected Core %"),
            t("Kedalaman Teras Maks", "Max Core Depth"),
            t("Ketumpatan", "Density"),
            t("Pengelompokan Setempat", "Local Clustering"),
        ]
        st.dataframe(m_disp, width="stretch", hide_index=True)

    # ------------------------------------------------------------------
    # TAB 02: GEPHI FORCEATLAS2 NETWORK MAPS
    # ------------------------------------------------------------------
    with t2:
        section_header(
            "02",
            t(
                "Peta Rangkaian Visual — ForceAtlas2",
                "Visual Network Maps — ForceAtlas2",
            ),
            t(
                "Setiap titik mewakili satu akaun dan setiap garis mewakili komen atau balasan. Kelompok berwarna sama menunjukkan komuniti yang berinteraksi rapat; label lebih besar menandakan akaun dengan jangkauan terluas di sebelah kiri atau peranan penghubung terkuat antara kumpulan di sebelah kanan.",
                "Each dot represents an account and each line represents comments or replies. Clusters of the same color show communities that interact closely; larger labels highlight accounts with the widest reach on the left or strongest bridging role between groups on the right.",
            ),
            compact_top=True,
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
            (t("TERAS TERHUBUNG", "CONNECTED CORE"), f"{row_b['largest_component_pct']}%", t(f"Lapisan teras terdalam K-Core = {int(row_m['max_k_core'])}", f"Deepest core layer K-Core = {int(row_m['max_k_core'])}"), False),
            (t("PEMPENGARUH UTAMA · CbC", "TOP INFLUENCER · CbC"), f"{row_m['max_cbc']:.2f}", f"{row_m['top_cbc_account']}", True),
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
                    f'<div class="gephi-title">{t("Saiz Mengikut Sambungan Langsung", "Sized by Direct Connections")}</div>'
                    f'<div class="gephi-meta">{t("Menunjukkan pihak yang menarik audiens pengulas langsung terbesar.", "Shows who attracts the largest direct audience of commenters.")}</div></div>'
                )
                st.image(deg_path, width="stretch", alt=t(f"Peta rangkaian {atlas_label} mengikut jangkauan langsung", f"{atlas_label} network map sized by direct reach"))
            with gc2:
                st.html(
                    f'<div class="gephi-plate"><div class="gephi-tag">{btw_code_disp} / {t("PAPARAN PENGHUBUNG STRUKTUR", "STRUCTURAL BRIDGE VIEW")}</div>'
                    f'<div class="gephi-title">{t("Saiz Mengikut Peranan Penghubung", "Sized by Cross-Group Brokerage")}</div>'
                    f'<div class="gephi-meta">{t("Menunjukkan pihak yang menyambungkan kluster berbeza yang jarang berinteraksi terus.", "Shows who connects separate clusters that rarely talk directly.")}</div></div>'
                )
                st.image(btw_path, width="stretch", alt=t(f"Peta rangkaian {atlas_label} mengikut peranan penghubung", f"{atlas_label} network map sized by bridging role"))
        elif view_mode == "reach_only":
            st.html(
                f'<div class="gephi-plate"><div class="gephi-tag">{deg_code_disp} / {t("PAPARAN LEBAR PENUH", "FULL-WIDTH VIEW")}</div>'
                f'<div class="gephi-title">{atlas_label} — {t("Jangkauan Langsung", "Direct Reach")}</div></div>'
            )
            st.image(deg_path, width="stretch", alt=t(f"Peta jangkauan penuh {atlas_label}", f"{atlas_label} full-width reach network map"))
        else:
            st.html(
                f'<div class="gephi-plate"><div class="gephi-tag">{btw_code_disp} / {t("PAPARAN LEBAR PENUH", "FULL-WIDTH VIEW")}</div>'
                f'<div class="gephi-title">{atlas_label} — {t("Penghubung Struktur", "Structural Bridges")}</div></div>'
            )
            st.image(btw_path, width="stretch", alt=t(f"Peta penghubung penuh {atlas_label}", f"{atlas_label} full-width bridge network map"))

        contact_sheet = st.expander(
            t("LAYARI SEMUA 20 PETA RANGKAIAN — GALERI LENGKAP", "BROWSE ALL 20 NETWORK MAPS — COMPLETE GALLERY"),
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
            compact_top=True,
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
                "degree": tl(_l, "Jangkauan Langsung · Degree", "Direct Reach · Degree"),
                "betweenness": tl(_l, "Skor Penghubung · Betweenness", "Bridge Score · Betweenness"),
                "k_core": tl(_l, "Kedalaman Teras · K-Core", "Core Depth · K-Core"),
                "eigenvector": tl(_l, "Pengaruh Berhubung · Eigenvector", "Connected Influence · Eigenvector"),
            }[x],
        )
        top_n = f3.slider(t("BARIS", "ROWS"), 5, 50, 15, key="tab3_top_n")

        ndf = load_network_nodes(sel_net)
        roles_avail = ["__ALL__"] + sorted(ndf["operational_role"].dropna().unique().tolist())
        if st.session_state.get("tab3_op_role") not in roles_avail:
            st.session_state["tab3_op_role"] = "__ALL__"

        f4, f5 = st.columns([6, 6], vertical_alignment="bottom")
        sel_op = f4.selectbox(
            t("TAPIS MENGIKUT PERANAN PRAKTIKAL", "FILTER BY PRACTICAL ROLE"),
            roles_avail,
            key="tab3_op_role",
            format_func=lambda x, _l=lang: tl(_l, "Semua Peranan Praktikal", "All Operational Roles") if x == "__ALL__" else x,
        )
        acct_search = f5.text_input(
            t("CARI AKAUN — CTH. ROQISAIF, KEDAH, CHESAYANG", "SEARCH ACCOUNT — E.G. ROQISAIF, KEDAH, CHESAYANG"),
            placeholder=t("Taip nama akaun...", "Type account name..."),
            key="tab3_account_search",
        )

        # Case-insensitive substring matching on Label (stripping leading '@') applied BEFORE .head(top_n)
        ndf_view = ndf[ndf["operational_role"] == sel_op].copy() if sel_op != "__ALL__" else ndf.copy()
        q_acct = str(acct_search or "").strip()
        q_norm = q_acct.lstrip("@").strip().lower()
        if q_norm:
            lbl_norm = ndf_view["Label"].fillna("").map(lambda s: str(s).strip().lstrip("@").strip().lower())
            ndf_view = ndf_view[lbl_norm.map(lambda val: q_norm in val)].copy()

        ndf_sorted = ndf_view.sort_values([rank_metric, "weighted_degree"], ascending=False)
        top_view = ndf_sorted.head(top_n)

        def _reset_tab3_scope_for_search():
            st.session_state["tab3_net"] = "10_ALL_TT_FB"
            st.session_state["tab3_op_role"] = "__ALL__"

        col_sc, col_tb = st.columns([5, 7])
        with col_sc:
            chart_header(
                t(f"Jangkauan lwn. Peranan Penghubung — {get_network_public_name(sel_net)}", f"Reach vs. Brokerage — {get_network_public_name(sel_net)}"),
                t("Saiz gelembung mencerminkan Pengaruh Komuniti (CbC). Akaun di bahagian lebih atas bertindak sebagai penghubung lebih kuat antara kelompok terpisah.", "Bubble size reflects Community Influence (CbC). Accounts higher up act as stronger bridges between separate circles."),
            )
            if len(ndf_sorted) == 0:
                q_esc = html.escape(q_acct)
                # Check if the searched handle exists in All Platforms Combined or another role
                all_nodes_check = load_network_nodes("10_ALL_TT_FB")
                all_lbl_norm = all_nodes_check["Label"].fillna("").map(lambda s: str(s).strip().lstrip("@").strip().lower())
                global_hits = int(all_lbl_norm.map(lambda val: q_norm in val).sum()) if q_norm else 0
                if global_hits > 0 and (sel_net != "10_ALL_TT_FB" or sel_op != "__ALL__"):
                    hint_msg = t(
                        f"Tiada akaun sepadan dengan \"<strong>{q_esc}</strong>\" dalam penapis semasa, tetapi <strong>{global_hits} akaun ditemui</strong> dalam gabungan semua platform dan peranan.",
                        f"No accounts matched \"<strong>{q_esc}</strong>\" in the current filter, but <strong>{global_hits} matching accounts exist</strong> across all platforms and roles.",
                    )
                    st.html(f'<div class="swiss-note">{hint_msg}</div>')
                    st.button(
                        t("TUNJUKKAN DALAM SEMUA PLATFORM & PERANAN", "SHOW ACROSS ALL PLATFORMS & ROLES"),
                        type="primary",
                        key="tab3_expand_search_btn",
                        on_click=_reset_tab3_scope_for_search,
                    )
                else:
                    no_match_msg = t(
                        f"Tiada akaun sepadan dengan carian \"<strong>{q_esc}</strong>\" dalam rangkaian dan peranan yang dipilih. Cuba kosongkan kotak carian atau pilih \"Semua Peranan Praktikal\".",
                        f"No accounts matched \"<strong>{q_esc}</strong>\" in the selected network and role. Try clearing the search box or choosing \"All Operational Roles\".",
                    )
                    st.html(f'<div class="swiss-note">{no_match_msg}</div>')
            else:
                scatter_df = ndf_sorted.head(60).copy()
                scatter_kwargs = dict(
                    x="degree",
                    y="betweenness",
                    color="operational_role",
                    symbol="operational_role",
                    hover_name="Label",
                    hover_data=["k_core", "cbc", "weighted_degree"],
                    color_discrete_sequence=[ACCENT, BLACK, CHART_DARK, CHART_MID],
                )
                has_pos_cbc = bool((scatter_df["cbc"].fillna(0) > 0).any())
                if has_pos_cbc:
                    scatter_df["_plot_size"] = scatter_df["cbc"].fillna(0).clip(lower=0.15)
                    scatter_kwargs["size"] = "_plot_size"
                    scatter_kwargs["size_max"] = 22
                if q_norm and len(scatter_df) <= 10:
                    scatter_kwargs["text"] = "Label"
                fig_sc = px.scatter(scatter_df, **scatter_kwargs)
                marker_cfg = dict(line=dict(width=1, color=BLACK), opacity=0.9)
                if has_pos_cbc:
                    marker_cfg["sizemin"] = 8 if not q_norm else 12
                elif q_norm:
                    marker_cfg["size"] = 13
                if q_norm and len(scatter_df) <= 10:
                    fig_sc.update_traces(marker=marker_cfg, textposition="top center", textfont=dict(color=BLACK, size=12))
                else:
                    fig_sc.update_traces(marker=marker_cfg)
                apply_swiss_plot(fig_sc, height=430, legend_position="bottom")
                fig_sc.update_layout(
                    xaxis_title=t("Jangkauan Langsung", "Direct Reach"),
                    yaxis_title=t("Skor Penghubung", "Bridge Score"),
                    legend=dict(orientation="h", yanchor="top", y=-0.22, x=0, xanchor="left", font=dict(size=11.2, color=INK_BODY)),
                    margin=dict(t=22, b=118, l=52, r=24),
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
            if q_norm or sel_op != "__ALL__":
                tbl_hdr = t(
                    f"MEMAPARKAN {len(top_view)} DARIPADA {len(ndf_sorted):,} AKAUN DITAPIS",
                    f"SHOWING {len(top_view)} OF {len(ndf_sorted):,} FILTERED ACCOUNTS",
                )
            else:
                tbl_hdr = t(f"{len(top_view)} AKAUN TERATAS", f"TOP {len(top_view)} ACCOUNTS")
            st.html(f'<div class="swiss-table-label">{tbl_hdr} — {get_network_public_name(sel_net).upper()}</div>')
            export_cols = ["Label", "direct_link", "platform", "operational_role", "cbc", "degree", "betweenness", "k_core", "key_influencer"]
            st.dataframe(
                top_view[export_cols],
                width="stretch",
                hide_index=True,
                height=395,
                column_config={
                    "Label": t("Akaun", "Account"),
                    "direct_link": st.column_config.LinkColumn(t("Profil", "Profile"), display_text=t("Buka", "Open")),
                    "platform": "Platform",
                    "operational_role": t("Peranan Praktikal", "Practical Role"),
                    "cbc": st.column_config.NumberColumn("CbC", format="%.2f"),
                    "degree": t("Jangkauan", "Reach"),
                    "betweenness": st.column_config.NumberColumn(t("Skor Penghubung", "Bridge Score"), format="%.4f"),
                    "k_core": t("Kedalaman Teras", "Core Depth"),
                    "key_influencer": t("Pempengaruh Utama", "Key Influencer"),
                },
            )
            export_df = ndf_sorted[export_cols]
            st.download_button(
                t("MUAT TURUN SENARAI DITAPIS · CSV", "DOWNLOAD FILTERED LIST · CSV"),
                data=export_df.to_csv(index=False).encode("utf-8"),
                file_name=f"tilapia_filtered_accounts_{sel_net}.csv",
                mime="text/csv",
                key="tab3_export_filtered_csv",
                disabled=(len(export_df) == 0),
            )
            exp_cap = t(
                f"Mengeksport {len(export_df):,} akaun ditapis termasuk pautan profil awam.",
                f"Exports {len(export_df):,} filtered accounts including public profile links.",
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
                t("Kebebasan Metrik Pengaruh — Korelasi Spearman", "Influence Metric Independence — Spearman Correlation"),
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
                t("Perbandingan Capaian Komuniti — 20 Akaun Teratas", "Community Reach Comparison — Top-20 Seeds"),
                t("Merentasi keseluruhan ekosistem, CbC mencapai 23.4% daripada 158 komuniti, mendahului Jangkauan Global (22.8%).", "Across the full ecosystem, CbC reaches 23.4% of 158 communities, ahead of Global Reach (22.8%)."),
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
                "Kesemua 61 akaun ini menyertai secara aktif dalam dua atau lebih lingkaran komuniti merangkumi penternak, industri dan agensi, membawa maklumat praktikal merentasi sempadan kumpulan.",
                "These 61 accounts actively participate across two or more stakeholder circles spanning farmers, industry, and agencies, carrying practical information across group boundaries.",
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
            br_sub[["Rank", "Account", "Direct_Link", "Platform", "Roles_Bridged", "Dominant_Theme", "Betweenness", "Degree", "Account_Type", "Sample_Quote_What_They_Say"]],
            width="stretch",
            hide_index=True,
            column_config={
                "Rank": t("Kedudukan", "Rank"),
                "Account": t("Akaun", "Account"),
                "Direct_Link": st.column_config.LinkColumn(t("Profil", "Profile"), display_text=t("Buka", "Open")),
                "Roles_Bridged": t("Peranan Disambungkan", "Roles Connected"),
                "Dominant_Theme": t("Topik Utama", "Primary Topic"),
                "Betweenness": st.column_config.NumberColumn(t("Skor Penghubung", "Bridge Score"), format="%.4f"),
                "Degree": t("Jangkauan", "Reach"),
                "Account_Type": t("Jenis", "Type"),
                "Sample_Quote_What_They_Say": t("Contoh Komen / Catatan Awam", "Sample Public Comment / Post"),
            },
        )

        fb_anon_exp = st.expander(
            t("NOTA PESERTA KUMPULAN FACEBOOK TANPA NAMA — 6 CATATAN & BALASAN", "NOTE ON ANONYMOUS FACEBOOK GROUP PARTICIPANTS — 6 POSTS & REPLIES"),
            on_change="rerun",
            key="fb_anon_expander",
        )
        if fb_anon_exp.open:
            with fb_anon_exp:
                fb_anon_note = t(
                    'Sebahagian penternak menggunakan ciri "Siaran Tanpa Nama" Facebook apabila bertanyakan soalan sensitif seperti menghilangkan rasa <em>hanyir</em> atau menyemak margin harga borong. Setiap peserta tanpa nama dinomborkan berasingan supaya individu berbeza tidak sekali-kali digabungkan.',
                    'Some farmers use Facebook\'s built-in "Anonymous Post" feature when asking sensitive troubleshooting questions such as eliminating muddy <em>hanyir</em> taste or checking wholesale pricing margins. Each anonymous poster is numbered separately so different people are never merged together.',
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
            compact_top=True,
        )
        t4_badge_hi = t("AMARAN TINGGI", "HIGH ALERT")
        t4_badge_act = t("TINDAKAN", "ACTION")
        t4_c1_title = t("Tekanan Facebook · 3x TikTok", "Facebook Distress · 3x TikTok")
        t4_c1_body = t(
            "Kadar aduan kematian ikan, penyakit dan kualiti air jauh lebih tertumpu di Facebook (10.90%) berbanding TikTok (3.82%).",
            "Urgent reports of fish mortality, disease, and water-quality issues concentrate heavily on Facebook (10.90%) versus TikTok (3.82%).",
        )
        t4_c2_title = t("Puncak Tekanan Bermusim Q3", "Q3 Seasonal Distress Peak")
        t4_c2_body = t(
            "Tekanan akuakultur memuncak pada suku ketiga Q3 (6.09%)—jadikan tempoh sebelum Q3 sebagai fasa hebahan pencegahan utama.",
            "Aquaculture distress peaks sharply in Q3 (6.09%)—making pre-Q3 outreach the critical window for preventive advisories.",
        )
        t4_c3_title = t("Bebenang Agensi &amp; Bahan Mentah Pelet", "Agency Threads &amp; Pellet Raw Materials")
        t4_c3_body = t(
            "Bebenang agensi merekodkan tekanan 7.44%, manakala 0 direktori awam menyenaraikan sumber bahan mentah pelet untuk penternak kecil.",
            "Agency-linked threads record 7.44% distress, while 0 public directories explain where smallholders can source pellet raw materials.",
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
                t("Topik Perbincangan — Facebook lwn. TikTok", "Discussion Topics — Facebook vs. TikTok"),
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
                t("Cabaran Ternakan Mendesak Mengikut Platform", "Urgent Farming Challenges by Platform"),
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
            "TikTok paling kuat untuk menarik minat resipi dan pengguna (15.1%), manakala Facebook menumpukan perbincangan teknikal, jual beli benih (47.1%) dan hampir 3x lebih banyak aduan masalah mendesak di Facebook (10.90%) berbanding TikTok (3.82%). Bagi pegawai DOF dan pembekal, memantau kumpulan Facebook sebelum Q3 ialah cara terpantas mengesan risiko kematian ikan dan kekurangan bekalan lebih awal.",
            "TikTok excels at consumer recipe demand (15.1%), while Facebook carries technical trade (47.1%) and nearly 3x higher urgent distress on Facebook (10.90%) than TikTok (3.82%). For DOF officers and suppliers, monitoring Facebook groups ahead of Q3 is the fastest early-warning channel for spotting fish mortality risks and input shortages.",
        )
        st.html(f'<div class="swiss-note"><strong>{takeaway_head}</strong>{takeaway_body}</div>')

        hm_df = data["hub_topics"].set_index("Account")[["Feed & Costs", "Water/Pond/RAS", "Disease/Distress", "Seed/Trade/Price", "Culinary/Demand", "Agency/Extension", "Distress_Pct"]].copy()
        if lang == "BM":
            hm_df = hm_df.rename(
                columns={
                    "Feed & Costs": "Makanan & Kos",
                    "Water/Pond/RAS": "Air/Kolam/RAS",
                    "Disease/Distress": "Penyakit/Tekanan",
                    "Seed/Trade/Price": "Benih/Jualan/Harga",
                    "Culinary/Demand": "Kulinari/Permintaan",
                    "Agency/Extension": "Agensi/Pengembangan",
                    "Distress_Pct": "Tekanan %",
                }
            )
            hm_df.index.name = "Akaun"
        else:
            hm_df = hm_df.rename(columns={"Distress_Pct": "Distress %"})
        fig_hm = px.imshow(hm_df, text_auto=".1f", aspect="auto", color_continuous_scale=SWISS_SEQ_SCALE)
        chart_header(
            t("Perkara yang Dibincangkan oleh Hab Utama Komuniti", "What Top Community Hubs Actually Discuss"),
            t("Peratusan bebenang setiap hab: petak biru gelap menunjukkan fokus akaun daripada permintaan kulinari @chesayang_kitchen hingga nasihat kolam & makanan @roqisaif.", "Percentage of each hub's threads: darker blue cells show each account's specialty from culinary demand @chesayang_kitchen to pond & feed advice @roqisaif."),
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
            fig_sil.add_trace(go.Scatter(x=data["silhouette"]["k_clusters"], y=data["silhouette"]["silhouette_euclidean"], mode="lines+markers", name=t("Skor Euclidean · Puncak k = 6", "Euclidean Score · Peak k = 6"), line=dict(color=ACCENT, width=2.5), marker=dict(symbol="circle", size=7)))
            fig_sil.add_trace(go.Scatter(x=data["silhouette"]["k_clusters"], y=data["silhouette"]["silhouette_cosine"], mode="lines+markers", name=t("Skor Kosinus", "Cosine Score"), line=dict(color=BLACK, width=2.2), marker=dict(symbol="square", size=7)))
            chart_header(
                t("Semakan Kualiti Pengelompokan Topik — Indeks Siluet", "Topic Grouping Quality Check — Silhouette Index"),
                t("Puncak pada k = 6 mengesahkan enam kategori topik akuakultur kami padan dengan data.", "A peak at k = 6 confirms our six aquaculture topic categories fit the data cleanly."),
            )
            apply_swiss_plot(fig_sil, height=330, legend_position="top")
            fig_sil.update_layout(xaxis_title=t("Bilangan Kumpulan Topik", "Number of Topic Groups"), yaxis_title=t("Skor Siluet", "Silhouette Score"), margin=dict(t=52, b=42, l=48, r=16))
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
            st.html(f'<div class="swiss-table-label">{t("TANDA PAGAR PALING KERAP DIGUNAKAN MENGIKUT KUMPULAN &amp; SUKU TAHUN · TIKTOK", "MOST USED HASHTAGS BY STAKEHOLDER GROUP &amp; QUARTER · TIKTOK")}</div>')
            ht_disp = data["hashtags"].copy()
            ht_disp.columns = [
                t("Kumpulan Komuniti", "Stakeholder Group"),
                t("Suku", "Quarter"),
                t("Bilangan Tanda Pagar", "Hashtag Count"),
                t("5 Tanda Pagar Teratas", "Top 5 Hashtags"),
            ]
            st.dataframe(ht_disp, width="stretch", hide_index=True, height=300)

        st.html(f'<div class="swiss-table-label">{t("TANDA PAGAR PEMPENGARUH UTAMA KOMUNITI &amp; PAUTAN PROFIL", "HASHTAGS USED BY TOP COMMUNITY INFLUENCERS &amp; PROFILE LINKS")}</div>')
        inf_ht = data["top_accounts"][["Account", "Direct_Link", "Platform", "CbC", "Top_Hashtags", "Top_Themes", "Operational_Role"]].copy()
        inf_ht["Top_Hashtags"] = inf_ht["Top_Hashtags"].fillna(t("Tiada tanda pagar dalam kapsyen", "No hashtags in captions"))
        st.dataframe(
            inf_ht,
            width="stretch",
            hide_index=True,
            height=340,
            column_config={
                "Account": t("Akaun", "Account"),
                "Direct_Link": st.column_config.LinkColumn(t("Profil", "Profile"), display_text=t("Buka", "Open")),
                "Platform": "Platform",
                "CbC": st.column_config.NumberColumn("CbC", format="%.2f"),
                "Top_Hashtags": t("Tanda Pagar Teratas", "Top Hashtags Used"),
                "Top_Themes": t("Topik Utama", "Primary Topics"),
                "Operational_Role": t("Peranan Praktikal", "Practical Role"),
            },
        )
        section_header(
            "04B",
            t(
                "Audit Bahan Mentah & Pelet Makanan Ikan",
                "Feed & Pellet Raw-Material Audit",
            ),
            t(
                "Komuniti penternak dan komuniti industri sering membangkitkan kenaikan kos pelet—audit 96 perbincangan awam ini menjejak setiap sebutan tentang pelet komersial, mesin DIY dan makanan alternatif.",
                "Farmers and industry stakeholders frequently raise rising pellet costs—this 96-post audit tracks every public mention of commercial pellets, DIY machines, and alternative feeds.",
            ),
        )
        st.html(
            f'<div class="swiss-note"><strong>{t("JURANG MAKLUMAT UTAMA KOMUNITI — ", "KEY COMMUNITY INFORMATION GAP — ")}</strong>'
            f'{t("Daripada 10,699 catatan dan komen awam, 96 membincangkan pelet komersial seperti <em>Pellet Dinding 7902, Seamaster, dedak, beg kuning</em> atau alternatif seperti <em>bioflok, jagung, ulat, kangkung, azolla, BSF</em>, namun <strong>sifar catatan awam menerangkan di mana penternak kecil boleh mendapatkan bahan mentah pelet</strong>. Menerbitkan panduan terbuka pembekal bahan mentah dan makanan alternatif merupakan peluang berimpak tinggi.", "Across 10,699 public posts and comments, 96 discuss commercial pellets such as <em>Pellet Dinding 7902, Seamaster, dedak, beg kuning</em> or alternatives such as <em>bioflok, jagung, ulat, kangkung, azolla, BSF</em>, yet <strong>zero public posts explain where smallholders can source raw pellet ingredients</strong>. Publishing an open supplier and feed-alternative guide is a high-impact opportunity.")}</div>'
        )
        feed_search = st.text_input(
            t("CARI PERBINCANGAN MAKANAN — CTH. DEDAK, PELLET, BIOFLOK, ULAT, JAGUNG", "SEARCH FEED DISCUSSIONS — E.G. DEDAK, PELLET, BIOFLOK, ULAT, JAGUNG"),
            placeholder=t("Taip kata kunci makanan ikan...", "Type feed keyword..."),
            key="feed_search",
        )
        f_view = data["feed_audit"]
        if str(feed_search or "").strip():
            f_view = f_view[f_view["raw_text"].str.contains(str(feed_search).strip(), case=False, na=False, regex=False)]
        st.dataframe(
            f_view,
            width="stretch",
            hide_index=True,
            height=260,
            column_order=[
                "account_label",
                "platform",
                "feed_subcat",
                "distress_sentiment",
                "raw_text",
                "stakeholder_role",
                "quarter",
                "kind",
            ],
            column_config={
                "item_id": t("ID Item", "Item ID"),
                "account_label": t("Akaun", "Account"),
                "platform": "Platform",
                "feed_subcat": t("Subkategori Makanan", "Feed Subcategory"),
                "distress_sentiment": t("Sentimen Tekanan", "Distress Sentiment"),
                "raw_text": t("Teks Catatan / Komen", "Post / Comment Text"),
                "stakeholder_role": t("Peranan Komuniti", "Stakeholder Role"),
                "quarter": t("Suku", "Quarter"),
                "kind": t("Jenis", "Type"),
            },
        )

    # ------------------------------------------------------------------
    # TAB 05: COMMUNITY IMPACT, AGENCY SPOTLIGHT, FIELD PERSPECTIVE & SULAM SHOWCASE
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
            compact_top=True,
        )
        st.html(
            f"""
            <div class="swiss-benefit-grid">
                <div class="swiss-benefit-card accent">
                    <div class="swiss-benefit-num">{t("MANFAAT 01 / AKSES ILMU RAKAN SEJAWAT", "BENEFIT 01 / PEER KNOWLEDGE ACCESS")}</div>
                    <div class="swiss-benefit-title">{t("Hubungkan Penternak Kecil kepada Penghubung Teknikal Dipercayai", "Connect Smallholder Farmers to Trusted Technical Bridges")}</div>
                    <p class="swiss-benefit-body">{t("Bekerjasama dengan penghubung pengamal teras K-Core 3 yang aktif berkongsi persediaan air/RAS (13.2%–13.9%), sumber benih (15.6%–27.8%) dan nasihat makanan (5.7%–6.6%) menyebarkan ilmu ternakan yang boleh dipercayai dengan jauh lebih meluas berbanding pengumuman sehala.", "Partnering with core K-Core 3 practitioner bridges who actively share water/RAS setup (13.2%–13.9%), fingerling sourcing (15.6%–27.8%), and feed advice (5.7%–6.6%) spreads reliable husbandry knowledge far wider than one-way announcements.")}</p>
                    <div class="swiss-benefit-meta"><strong>{t("Akaun Tumpuan:", "Accounts of Interest:")}</strong> @roqisaif, @demiseekortilapia, @house_of_tilapia, Hafidz Zainal Hatchery</div>
                </div>
                <div class="swiss-benefit-card">
                    <div class="swiss-benefit-num">{t("MANFAAT 02 / TINDAK BALAS KRISIS AWAL", "BENEFIT 02 / EARLY CRISIS RESPONSE")}</div>
                    <div class="swiss-benefit-title">{t("Kongsi Nasihat Penyakit &amp; Kualiti Air Sebelum Q3", "Share Disease &amp; Water-Quality Advisories Before Q3")}</div>
                    <p class="swiss-benefit-body">{t("Tekanan ternakan hampir 3x lebih tinggi di Facebook (10.9%) berbanding TikTok (3.8%), tertumpu pada laman komuniti agensi (7.4%), dan memuncak pada Q3 (6.09%). Mempercepatkan balasan dua hala sebelum Q3 membantu mengurangkan kematian ikan yang boleh dielakkan.", "Urgent farming distress is nearly 3x higher on Facebook (10.9%) than TikTok (3.8%), concentrates on agency pages (7.4%), and spikes in Q3 (6.09%). Scaling responsive two-way replies ahead of Q3 helps prevent avoidable fish mortality.")}</p>
                    <div class="swiss-benefit-meta"><strong>{t("Saluran Isyarat Tinggi:", "High-Signal Channels:")}</strong> {t("Laman Facebook komuniti agensi, @ppa.b.tinggi, @ganu_reel.tv", "Agency Facebook pages, @ppa.b.tinggi, @ganu_reel.tv")}</div>
                </div>
                <div class="swiss-benefit-card">
                    <div class="swiss-benefit-num">{t("MANFAAT 03 / KELEGAAN KOS INPUT", "BENEFIT 03 / INPUT COST RELIEF")}</div>
                    <div class="swiss-benefit-title">{t("Tutup Jurang Maklumat Bahan Mentah Pelet", "Close the Information Gap on Pellet Raw Materials")}</div>
                    <p class="swiss-benefit-body">{t("Walaupun 96 catatan menyebut pelet komersial atau alternatif seperti bioflok, jagung, ulat, azolla dan BSF, sifar menerangkan tempat mendapatkan bahan mentah pelet. Direktori terbuka input makanan mentah dan alternatif tempatan menyokong margin penternak secara langsung.", "While 96 posts mention commercial pellets or alternatives such as biofloc, corn, maggots, azolla, and BSF, zero explain where to source raw pellet ingredients. Open directories for raw feed inputs and local alternatives directly support farmer margins.")}</p>
                    <div class="swiss-benefit-meta"><strong>{t("Keutamaan Komuniti:", "Community Priority:")}</strong> {t("Pembekal bahan mentah makanan disahkan &amp; panduan makanan alternatif jimat kos", "Verified feed raw-material suppliers &amp; cost-saving alternative feed guides")}</div>
                </div>
                <div class="swiss-benefit-card accent">
                    <div class="swiss-benefit-num">{t("MANFAAT 04 / PERMINTAAN &amp; ALAT GUNA SEMULA", "BENEFIT 04 / DEMAND &amp; REUSABLE TOOL")}</div>
                    <div class="swiss-benefit-title">{t("Padankan Permintaan TikTok Dengan Jualan Facebook &amp; Analitik Guna Semula", "Pair TikTok Demand With Facebook Trade &amp; Reusable Analytics")}</div>
                    <p class="swiss-benefit-body">{t("Menggabungkan hab kulinari TikTok (28.9%–40.9%) dengan kumpulan B2B Facebook membantu komuniti penternak memasarkan tilapia saiz tuaian dan menangani masalah bau hanyir—manakala ruang Analisis Data CSV membolehkan komuniti terus memantau data baharu bila-bila masa.", "Combining TikTok culinary hubs (28.9%–40.9%) with Facebook B2B groups helps farmers market harvest-size tilapia and address muddy-taste hanyir purging—while the CSV Data Analyzer lets the community keep tracking new data anytime.")}</p>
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
            (t("JANGKAUAN / SKOR PENGHUBUNG", "REACH / BRIDGE SCORE"), "68 / 0.282", t("Lebih 3x ganda berbanding halaman agensi lain", "More than 3x other agency hubs"), False),
            (t("PENGARUH KOMUNITI", "COMMUNITY INFLUENCE"), "21.58", t("100 item awam | 7 catatan, 93 komen/balasan", "100 public items | 7 posts, 93 comments/replies"), True),
            (t("KEHADIRAN TIKTOK", "TIKTOK PRESENCE"), t("Tiada Ditemui", "None Found"), t("Tiada akaun TikTok khusus · saluran induk @dofmy", "No dedicated TikTok · HQ via @dofmy"), False),
        ])

        st.html(
            f'<div class="swiss-note"><strong>{t("LAMAN RASMI &amp; JURANG DIGITAL — ", "OFFICIAL PAGE &amp; DIGITAL GAP — ")}</strong>'
            f'{t("Laman Facebook disahkan dalam set data sedia ada: ", "Verified Facebook Page: ")}'
            f'<a href="https://www.facebook.com/profile.php?id=100014994135077" target="_blank" style="color:#004E89; font-weight:700;">'
            f'{t("Laman Hab Komuniti Agensi #1", "Pejabat Perikanan Negeri Kedah")}</a>, '
            f'{t("dihubungkan oleh pengulas aktif komuniti penternak <strong>Azwan Salleh</strong> dan <strong>Mad Krie</strong>. Semakan merentas platform kami mendapati <strong>tiada akaun TikTok khusus</strong> bagi hab ini—kini kemas kini perikanan di TikTok bergantung pada akaun ibu pejabat nasional <code>@dofmy</code> atau media pihak ketiga. Melancarkan atau berganding dengan penghubung penternak TikTok akan memperluas penglibatan Facebook mereka yang kukuh kepada penternak muda.", "linked across participants by active farmer commenters <strong>Azwan Salleh</strong> and <strong>Mad Krie</strong>. Our cross-platform check found <strong>no dedicated TikTok account</strong> for this agency hub—currently, fisheries updates on TikTok rely on the national headquarters account <code>@dofmy</code> or third-party media. Launching or partnering with local TikTok farmer bridges would extend their strong Facebook engagement to younger farmers.")}</div>'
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
            st.html(f'<div class="swiss-table-label">{t("CATATAN AWAM &amp; INTERAKSI KOMUNITI — HAB AGENSI FACEBOOK", "PUBLIC POSTS &amp; COMMUNITY INTERACTIONS — FACEBOOK AGENCY HUB")}</div>')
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
                "Perspektif Lapangan Penternak Kecil",
                "Smallholder Farmer Field Perspective",
            ),
            t(
                "Butiran individu ahli komuniti dirahsiakan demi privasi awam. Perbincangan lapangan menjelaskan mengapa penonton media sosial yang pasif tidak kelihatan dalam graf komen—dan bagaimana papan pemuka ini menyambungkan keperluan sebenar mereka ke hab awam yang membantu.",
                "Individual community member details are anonymized for public privacy. Field discussions highlight why passive social media viewers do not appear in comment graphs—and how this dashboard connects their real needs to helpful public hubs.",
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
                t("Keperluan Komuniti", "Community Need"): t(
                    "Persediaan ternakan kolam kanvas & bioflok",
                    "Canvas-tank & biofloc farming setups",
                ),
                t("Bukti dalam Data Awam", "Evidence in Public Data"): t(
                    "73 catatan kanvas & 40 catatan bioflok di TikTok & Facebook",
                    "73 canvas & 40 biofloc posts across TikTok & Facebook",
                ),
                t("Akaun / Sumber Awam Disyorkan", "Recommended Public Accounts / Resources"): t(
                    "@house_of_tilapia · panduan kanvas, @roqisaif (13.9% Air/RAS), perbincangan nyah-hanyir FB",
                    "@house_of_tilapia · canvas guides, @roqisaif (13.9% Water/RAS), FB purging advice threads",
                ),
            },
            {
                t("Keperluan Komuniti", "Community Need"): t(
                    "Mengurangkan kos pelet RM50–80/20kg melalui daun tempatan & mesin pelet DIY",
                    "Reducing RM50–80/20kg pellet cost via local leaves & DIY pellet machines",
                ),
                t("Bukti dalam Data Awam", "Evidence in Public Data"): t(
                    "96 sebutan makanan/pelet; 0 panduan awam tentang sumber bahan mentah",
                    "96 feed/pellet mentions; 0 public guides on raw-material sourcing",
                ),
                t("Akaun / Sumber Awam Disyorkan", "Recommended Public Accounts / Resources"): t(
                    "@roqisaif (6.6%), @demiseekortilapia (5.7%), @jaikumpaw (5.5%) + pengembangan komuniti agensi",
                    "@roqisaif (6.6%), @demiseekortilapia (5.7%), @jaikumpaw (5.5%) + agency feed extension",
                ),
            },
            {
                t("Keperluan Komuniti", "Community Need"): t(
                    "Kecemasan kematian ikan & oksigen/kualiti air",
                    "Fish mortality & oxygen/water-quality emergencies",
                ),
                t("Bukti dalam Data Awam", "Evidence in Public Data"): t(
                    "10.9% tekanan di Facebook (~3x TikTok); puncak tekanan Q3 (6.09%)",
                    "10.9% Facebook distress (~3x TikTok); Q3 distress peak (6.09%)",
                ),
                t("Akaun / Sumber Awam Disyorkan", "Recommended Public Accounts / Resources"): t(
                    "Hab utama #1 Facebook komuniti agensi, @ppa.b.tinggi · hab pengembangan TikTok",
                    "Agency Facebook #1 hub, @ppa.b.tinggi · TikTok extension hub",
                ),
            },
            {
                t("Keperluan Komuniti", "Community Need"): t(
                    "Menjimatkan kos elektrik pengudaraan kolam melalui pam solar & kincir air DIY",
                    "Reducing pond aeration electricity costs via solar pumps & DIY waterwheels",
                ),
                t("Bukti dalam Data Awam", "Evidence in Public Data"): t(
                    "16 sebutan pam/tenaga solar · 7 TikTok, 9 Facebook",
                    "16 solar pump/energy mentions · 7 TikTok, 9 Facebook",
                ),
                t("Akaun / Sumber Awam Disyorkan", "Recommended Public Accounts / Resources"): t(
                    "Kumpulan penyelesaian masalah rakan penternak Facebook · ketumpatan 10x–45x lebih tinggi",
                    "Facebook Farmer peer troubleshooting groups · 10x–45x higher dialogue density",
                ),
            },
            {
                t("Keperluan Komuniti", "Community Need"): t(
                    "Memasarkan tilapia saiz tuaian 4–5 ekor sekilogram",
                    "Marketing harvest-size tilapia at 4–5 fish per kg",
                ),
                t("Bukti dalam Data Awam", "Evidence in Public Data"): t(
                    "1,708 catatan Benih/Jualan/Harga (15.96%) + 1,547 catatan Kulinari/Permintaan (14.46%)",
                    "1,708 Seed/Trade/Pricing posts (15.96%) + 1,547 Culinary/Demand posts (14.46%)",
                ),
                t("Akaun / Sumber Awam Disyorkan", "Recommended Public Accounts / Resources"): t(
                    "Penghubung benih/jualan FB Hafidz Zainal Hatchery & Hijjaz Hizzazi + hab kulinari TikTok @chesayang_kitchen & @juneythefoodie",
                    "FB hatchery/trade bridges Hafidz Zainal Hatchery & Hijjaz Hizzazi + TikTok culinary hubs @chesayang_kitchen & @juneythefoodie",
                ),
            },
        ])
        st.dataframe(community_map, width="stretch", hide_index=True)

        # 05D: Optional SULAM Field Engagement Photo Showcase
        section_header(
            "05D",
            t(
                "Galeri Lapangan & Penglibatan Komuniti SULAM",
                "SULAM Field Engagement & Community Showcase",
            ),
            t(
                "Sorotan visual sesi lapangan, lawatan kolam kanvas/bioflok dan maklum balas bersama komuniti penternak kecil serta pegawai perikanan.",
                "Visual highlights from field sessions, canvas/biofloc pond visits, and community evaluation sessions with smallholder farmers and fisheries officers.",
            ),
        )
        sulam_photos = []
        if os.path.isdir(SULAM_PHOTO_DIR):
            for entry in sorted(os.listdir(SULAM_PHOTO_DIR)):
                if entry.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                    sulam_photos.append(os.path.join(SULAM_PHOTO_DIR, entry))

        if sulam_photos:
            n_cols = min(3, len(sulam_photos))
            photo_cols = st.columns(n_cols)
            for idx_p, p_path in enumerate(sulam_photos):
                stem = os.path.splitext(os.path.basename(p_path))[0].replace("_", " ").replace("-", " ").strip()
                cap_txt = stem.title() if stem else t("Sesi Lapangan SULAM", "SULAM Field Session")
                with photo_cols[idx_p % n_cols]:
                    st.image(p_path, caption=cap_txt, width="stretch")
        else:
            sc_tag = t("SLOT GALERI SULAM · ASSETS/SULAM/", "SULAM PHOTO SHOWCASE · ASSETS/SULAM/")
            sc_title = t(
                "Dokumentasi Sesi Lapangan & Penilaian Komuniti UUM SULAM 2026",
                "UUM SULAM 2026 Field Engagement & Community Evaluation Documentation",
            )
            sc_desc = t(
                "Letakkan gambar sesi lapangan berformat <code>.jpg</code> atau <code>.png</code> di dalam folder <code>assets/sulam/</code> untuk memaparkannya secara automatik di sini tanpa mengubah kod. Identiti peserta individu penternak kecil dilindungi selaras dengan etika privasi komuniti.",
                "Place field engagement photos in <code>.jpg</code> or <code>.png</code> format inside <code>assets/sulam/</code> to display them automatically in this showcase without code changes. Individual smallholder identities remain anonymized in accordance with community privacy ethics.",
            )
            st.html(
                f'<div class="sulam-showcase-empty">'
                f'<div class="sulam-showcase-tag">{sc_tag}</div>'
                f'<div class="sulam-showcase-title">{sc_title}</div>'
                f'<p class="sulam-showcase-desc">{sc_desc}</p>'
                f'</div>'
            )

# ==============================================================================
# WORKSPACE: EASY MODE — GUIDED 4-STEP VIEW FOR FARMERS & SENIORS
# ==============================================================================
elif mode == "simple":
    render_easy_mode(load_preloaded(), lang)

# ==============================================================================
# WORKSPACE: CSV DATA ANALYZER — REUSABLE UPLOAD ENGINE
# ==============================================================================
elif mode == "upload":
    section_header(
        "01",
        t(
            "Analisis Set Data Komuniti Anda",
            "Analyze Your Own Community Dataset",
        ),
        t(
            "Muat turun templat CSV 3-lajur di bawah—atau cuba sampel 250 baris dengan 1 klik—untuk memetakan hab komuniti, penghubung rentas peranan, topik perbincangan Melayu/Inggeris, dan tekanan akuakultur secara automatik.",
            "Download the 3-column CSV template below—or try the 1-click 250-row sample—to automatically map community hubs, cross-role bridges, Malay/English discussion topics, and aquaculture distress.",
        ),
        compact_top=True,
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
        t("CUBA DEMO LANGSUNG 1-KLIK", "TRY 1-CLICK LIVE DEMO"),
        type="primary",
        key="run_live_demo",
        width="stretch",
    )

    with st.expander(t("CARA MENYEDIAKAN FAIL CSV ANDA — PANDUAN LAJUR", "HOW TO PREPARE YOUR CSV FILE — COLUMN GUIDE"), key="schema_expander"):
        if lang == "BM":
            st.markdown(
                """
                | Lajur | Keperluan | Apa yang Perlu Diisi |
                | :--- | :--- | :--- |
                | `author` | Wajib | Akaun yang menghantar komen, balasan, atau mesej |
                | `target_author` | Wajib | Akaun yang menerima interaksi seperti pemilik catatan atau pengulas asal |
                | `text` | Wajib | Teks catatan, kapsyen, atau komen dalam Bahasa Melayu, Inggeris, atau campuran |
                | `item_id` | Pilihan | ID baris unik — dijana secara automatik jika tiada |
                | `platform` | Pilihan | Nama platform seperti `TikTok` atau `Facebook` |
                | `role` | Pilihan | Kumpulan komuniti seperti `Penternak`, `Industri`, atau `Agensi` untuk pengesanan penghubung rentas peranan |
                | `quarter` | Pilihan | Tempoh masa `Q1` hingga `Q4` |
                """
            )
        else:
            st.markdown(
                """
                | Column | Requirement | What to Put |
                | :--- | :--- | :--- |
                | `author` | Required | Account posting the comment, reply, or message |
                | `target_author` | Required | Account receiving the interaction such as post owner or parent commenter |
                | `text` | Required | Post, caption, or comment text in Malay, English, or mixed |
                | `item_id` | Optional | Unique row ID — auto-generated if omitted |
                | `platform` | Optional | Platform name such as `TikTok` or `Facebook` |
                | `role` | Optional | Stakeholder group such as `Penternak`, `Industri`, or `Agensi` for cross-role bridge detection |
                | `quarter` | Optional | Time period `Q1` through `Q4` |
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
        # User explicitly clicked clear on the file uploader while staying on this view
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
        source_label = t("Sampel Interaksi Komuniti · 250 Baris", "Sample Community Interactions · 250 Rows")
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
                f'{t("Fail CSV ini menggunakan nama lajur tersuai atau mentah dan bukannya templat piawai <code>author</code>, <code>target_author</code>, dan <code>text</code>. Padankan lajur anda di bawah untuk menjalankan analisis.", "This CSV uses custom or raw scraper column headers instead of the standard template <code>author</code>, <code>target_author</code>, and <code>text</code>. Map your columns below to run the analysis.")}</div>'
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
                t("PADANKAN KE: AUTHOR · PENGIRIM", "MAP TO: AUTHOR · SENDER"),
                cols_list,
                index=_guess_idx(["author", "authorMeta/name", "username", "user", "sender", "from"], 0),
                key="map_col_author",
            )
            map_target = m2.selectbox(
                t("PADANKAN KE: TARGET_AUTHOR · PENERIMA", "MAP TO: TARGET_AUTHOR · RECEIVER"),
                cols_list,
                index=_guess_idx(["target_author", "target", "reply_to", "parent_author", "owner", "mentions/0", "searchHashtag/name", "input"], 1),
                key="map_col_target",
            )
            map_text = m3.selectbox(
                t("PADANKAN KE: TEXT · CATATAN ATAU KOMEN", "MAP TO: TEXT · POST OR COMMENT"),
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
                format_func=lambda x, _l=lang: tl(_l, "Tiada", "None") if x == "(None)" else x,
            )
            map_plat = o2.selectbox(
                t("PILIHAN: PLATFORM", "OPTIONAL: PLATFORM"),
                opt_cols,
                index=plat_default,
                key="map_col_plat",
                format_func=lambda x, _l=lang: tl(_l, "Tiada", "None") if x == "(None)" else x,
            )
            map_qtr = o3.selectbox(
                t("PILIHAN: SUKU TAHUN", "OPTIONAL: QUARTER"),
                opt_cols,
                index=qtr_default,
                key="map_col_qtr",
                format_func=lambda x, _l=lang: tl(_l, "Tiada", "None") if x == "(None)" else x,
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
                    (t("PEMISAHAN KUMPULAN · Q", "GROUP SEPARATION · Q"), f"{summary['modularity_Q']:.3f}", t(f"{summary['communities']} komuniti | Teras {summary['lcc_pct']}%", f"{summary['communities']} communities | Core {summary['lcc_pct']}%"), False),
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
                            "Degree": tl(_l, "Jangkauan Langsung · Degree", "Degree"),
                            "Betweenness": tl(_l, "Skor Penghubung · Betweenness", "Betweenness"),
                            "K_Core": tl(_l, "Kedalaman Teras · K-Core", "K-Core"),
                        }[m],
                    )
                    max_slider = min(200, max(25, summary["nodes"]))
                    default_slider = min(100, summary["nodes"])
                    max_n = c_mx.slider(t("MAKSIMUM AKAUN DIPAPARKAN", "MAX ACCOUNTS SHOWN"), 20, max_slider, max(20, default_slider), key="mode_b_max_nodes")
                    sz_display = {
                        "CbC": "CbC",
                        "Degree": t("Jangkauan", "Degree"),
                        "Betweenness": t("Penghubung", "Betweenness"),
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
                        st.html(f'<div class="swiss-table-label">{t("PEMPENGARUH &amp; PENGHUBUNG TERATAS — DISUSUN MENGIKUT CbC", "TOP INFLUENCERS &amp; BRIDGES — SORTED BY CbC")}</div>')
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
                        chart_header(t("Korelasi Metrik Pengaruh — Spearman", "Influence Metric Correlation — Spearman"))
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
                        chart_header(t("Topik Akuakultur Dikesan", "Detected Aquaculture Topics"))
                        fig_ut = px.bar(t_summary, x=lbl_u_pct, y=lbl_u_theme, orientation="h", text=lbl_u_pct, color_discrete_sequence=[ACCENT])
                        fig_ut.update_traces(
                            texttemplate="%{text:.1f}%",
                            textposition="outside",
                            textfont=dict(color=BLACK, size=12.5),
                            cliponaxis=False,
                        )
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
                        fig_ud.update_traces(
                            texttemplate="%{text}",
                            textposition="outside",
                            textfont=dict(color=BLACK, size=12.8),
                            cliponaxis=False,
                        )
                        apply_swiss_plot(fig_ud, height=360, legend_position="none")
                        max_ud = float(ds_counts["Items"].max()) if len(ds_counts) and float(ds_counts["Items"].max()) > 0 else 10.0
                        fig_ud.update_layout(
                            xaxis=dict(tickangle=0, automargin=True, title_text=""),
                            yaxis=dict(range=[0, max_ud * 1.22], automargin=True, title_text=t("Bilangan Item", "Items")),
                            margin=dict(t=20, b=52, l=48, r=16),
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
                        t("MUAT TURUN KEDUDUKAN AKAUN · CbC", "DOWNLOAD ACCOUNT RANKINGS · CbC"),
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

st.session_state["_prev_mode"] = mode
st.session_state["_prev_lang"] = lang
