# Tilapia Community SNA & Malay NLP Platform (Swiss International Style)

Two-mode reusable web application for **STISK3123 (Social Network Analysis)**, School of Computing, Universiti Utara Malaysia (UUM).

## What Is Included
- **Swiss International Style UI (`DESIGN.md`):** Pure white canvas (`#FFFFFF`), black typography (`#000000`), single accent (`#004E89`), strict left-aligned grid, zero shadows/gradients/icons.
- **02 / Gephi Network Atlas (`assets/gephi/`):** All **19 core ForceAtlas2 Gephi graphs + SNA 19B bonus** embedded natively with side-by-side Degree vs. Betweenness inspection.
- **05 / Community Spotlight:** Direct verification profile for **Pejabat Perikanan Negeri Kedah** (`#1 FB Agensi hub`, `Deg 68`, `Btw 0.2820`) and SULAM triangulation for **Puan Zarina (`Zarina Wahab`)**.
- **Mode B (Reusable Upload Engine):** Download CSV template or run 1-Click Live Demo (250 rows) to compute NetworkX SNA + CbC + Malay NLP + Gephi CSV exports.

## What's New (v6 Usability Refinement)
- **Easy Mode Workspace (`Mod Mudah: Penternak & Warga Emas` / `Easy Mode: Farmers & Seniors`):** Jargon-free 4-step guided view tailored by role (Fish Farmer, Supplier/Seller, Agency/DOF Officer) with high-contrast alert/opportunity cards, 4 verified reference account cards with real public profile links, copy-ready hashtag chips, and a 30-second horizontal topic summary chart.
- **Global Large Text / Senior Accessibility Toggle (`Teks Besar / Mesra Warga Emas (A+)`):** Sidebar switch enlarging body copy, notes, cards, captions, tables, and tab labels to 17–18px with `#000000` ink and `1.65` line-height across all workspaces.
- **Operational Distress Alert Bar (Tab 04):** High-contrast 3-card alert bar summarizing Facebook distress (`10.90%` vs. TikTok `3.82%`), Q3 seasonal distress peak (`6.09%`), and agency threads (`7.44%`) plus `0` public pellet raw-material (`bahan mentah`) directories—paired with a plain-language **"Apa Maksud Ini? / What This Means"** takeaway callout.
- **Quick Account Search & Filtered CSV Export (Tab 03):** Instant real-time account search beside the practical role filter, empty-result and zero-CbC scatter plot guards, and a compact `DOWNLOAD FILTERED LIST (CSV)` button exporting the exact filtered contact list.

## What's New (v7 Apple HIG Redesign & Streamlining)
- **Connected Inverted-Notch Sidebar (`#F5F5F7` → `#FFFFFF`):** Soft neutral navigation rail with a seamless white active cutout, top/bottom inverted curved fillets, `#004E89` cobalt accent pill, inline Lucide/SF-Symbols vector SVG icons, and smooth `220ms cubic-bezier(0.22, 1, 0.36, 1)` transitions.
- **Streamlined 3-Workspace Navigation & Zero Tab Clipping:** Consolidated to 3 focused workspaces (*Easy Mode*, *Full Dashboard*, *Analyze Your Data CSV*), shortened all 5 Full Dashboard tabs (`01 Ringkasan` … `05 Impak SULAM` / `01 Overview` … `05 SULAM Impact`) to fit 1366px screens without horizontal overflow, moved `Panduan Pengguna (BM / EN)` into a sidebar footer modal dialog, and deduplicated Easy Mode Step 04 hashtags and sidebar credits (`UUM SOC · SULAM 2026`).
- **Slim 1-Row Header & Above-the-Fold Hierarchy:** Replaced the tall repeating masthead with a compact 1-row top bar featuring UUM & SULAM logos, concise 1-line title, and right-aligned corpus pills (`10,699 Items · 7,029 Accounts · Q1–Q4 2026`).
- **Bulletproof Tab 03 Account Search & Polish:** Case-insensitive substring matching on `Label` (stripping leading `@`) applied before `.head(top_n)` across scatter plot and table with 1-click cross-network lookup, animated `→` hover micro-interactions, high-contrast `#1D1D1F` bar annotations in Mode B Tab 02, and an optional `assets/sulam/` field photo showcase in Tab 05.

## Run Locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
