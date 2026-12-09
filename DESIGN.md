# DESIGN.md — Swiss International Style Specification

## Aesthetic Direction
Strict Swiss International Typographic Style (International Typographic Style / Muller-Brockmann discipline). Engineered to eliminate generic AI dashboard aesthetics.

## Color System (Strict 3-Token Palette)
- **Canvas / Surface:** `#FFFFFF` (Pure white background everywhere)
- **Primary Ink:** `#000000` (Display headlines, thick 2px rules, primary numerals)
- **Secondary Ink:** `#3F3F46` (Body copy) and `#71717A` (Captions, metadata, table indices)
- **Structural Rules:** `#000000` (`2px` primary section dividers) and `#E4E4E7` (`1px` subtle grid borders)
- **Single Accent Color:** `#004E89` (Swiss Cobalt — reserved exclusively for active indicators, primary CTA, key data series, and highlighted metrics)

## Typography
- **Font Family:** `Helvetica Neue`, `Inter`, `Helvetica`, `Arial`, sans-serif
- **Alignment:** Strict **left-aligned** throughout. Zero centered titles, zero centered hero blocks.
- **Scale Ratio:** Display title and oversized numeric designations at **4x–6x** body text (`14px` body -> `56px–64px` display headings & section numbers `01`–`06`).
- **Tabular Figures:** `font-variant-numeric: tabular-nums` on all KPIs and tables.

## Layout & Anti-Slop Rules
- **Grid:** Strict 12-column mathematical alignment with generous negative space.
- **Corners:** Subtle rounded corners (`6px`) on containers and interactive controls.
- **Forbidden Elements:**
  - NO drop shadows (`box-shadow: none`)
  - NO CSS gradients (`background: linear-gradient(...)` strictly forbidden)
  - NO decorative icons, emojis, or stock illustrations
  - NO rainbow chart palettes (all charts restricted to `#004E89`, `#000000`, `#52525B`, `#A1A1AA`, `#D4D4D8`)
- **Partitioning:** Rely exclusively on thick (`2px`) and thin (`1px`) horizontal/vertical rules, white space, and bold typographic designations (`01`, `02`, `03`).
