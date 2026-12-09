# Tilapia Community SNA & Malay NLP Platform (Swiss International Style)

Two-mode reusable web application for **STISK3123 (Social Network Analysis)**, School of Computing, Universiti Utara Malaysia (UUM).

## What Is Included
- **Swiss International Style UI (`DESIGN.md`):** Pure white canvas (`#FFFFFF`), black typography (`#000000`), single accent (`#004E89`), strict left-aligned grid, zero shadows/gradients/icons.
- **02 / Gephi Network Atlas (`assets/gephi/`):** All **19 core ForceAtlas2 Gephi graphs + SNA 19B bonus** embedded natively with side-by-side Degree vs. Betweenness inspection.
- **05 / Community Spotlight:** Direct verification profile for **Pejabat Perikanan Negeri Kedah** (`#1 FB Agensi hub`, `Deg 68`, `Btw 0.2820`) and SULAM triangulation for **Puan Zarina (`Zarina Wahab`)**.
- **Mode B (Reusable Upload Engine):** Download CSV template or run 1-Click Live Demo (250 rows) to compute NetworkX SNA + CbC + Malay NLP + Gephi CSV exports.

## Run Locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
