# Slide Archetypes, Tufte Charts & Theme-Aware SVGs

`no-bullets` provides **14 editorial slide archetypes**, **9 Tufte/Few chart types**, **4 built-in themes** (plus automatic `.pptx`/`.potx` brand extraction), and **native OOXML SVG embedding**.

---

## 14 Slide Archetypes

| Archetype | Role in a TED-Style Deck | Key Fields |
|---|---|---|
| `hero_cover` | Opening visual + headline below (Ogilvy +10% readership) or full-bleed with scrim | `headline`, `subtitle`, `kicker`, `image`, `full_bleed`, `visual_phrase` |
| `emotional_moment` | Atmospheric pivot, bold statement, or **0-word full-bleed photo pause** | `headline` (optional), `caption`, `image` |
| `big_stat` | Single massive figure (`128pt` bold serif) + light unit (`50pt` grotesque) | `stat`, `headline`, `kicker`, `source`, `dark` |
| `before_after` | High-contrast Old World vs. New World two-panel comparison | `headline`, `before_label`/`after_label`, `before_stat`/`after_stat`, `before_headline`/`after_headline`, `before_points`/`after_points` |
| `editorial_quote` | Verbatim human voice (Ogilvy +28% recall) | `quote`, `attribution`, `dark` |
| `tufte_chart` | High-DPI 300-DPI Tufte chart (or `editable: true` native PowerPoint `line`/`hbar`) | `chart_type`, `chart`, `editable`, `headline`, `kicker`, `source` |
| `small_multiples` | 4–6 aligned mini-charts on a shared vertical scale with ghost context curves | `chart` (`x`, `panels`, `cols`), `headline`, `kicker`, `source` |
| `sparkline_metrics` | 3–4 executive KPIs paired with axis-free Tufte sparklines & deltas | `metrics` (`label`, `value`, `values`, `delta`, `highlight`), `headline` |
| `split_story` | Left: photo or inline/file SVG + caption; Right: headline + max 3 short points | `image` or `svg`, `caption`, `headline`, `points` |
| `process_flow` | 3–4 numbered circular badges + hairline connector + highlighted focal step | `steps` (`title`, `detail`, `highlight`), `headline`, `kicker` |
| `timeline` | 3–5 horizontal milestones on a minimal spine with accented turning point | `milestones` (`date`, `title`, `detail`, `highlight`), `headline` |
| `tufte_table` | Booktabs-style table: zero vertical borders, zero zebra stripes, right-aligned numbers | `headers`, `rows`, `highlight_row`, `headline`, `source` |
| `visual_diagram` | Conceptual non-chart SVG embedded as native PowerPoint `asvg:svgBlip` + 300-DPI PNG | `svg` (inline or `.svg` path), `headline`, `caption`, `dark` |
| `closing_cta` | Quiet, high-whitespace resolution with one resonant line & clear action | `headline`, `cta`, `caption`, `dark` |

> **Tip:** Wrap any key phrase in `**double asterisks**` inside a headline (e.g., `"Cutting waits by **62%** without adding a bed"`) to highlight it in the theme's accent color.

---

## 9 Tufte / Few Chart Types (`scripts/tufte_charts.py`)

| `chart_type` | Best For | Tufte Rules Enforced |
|---|---|---|
| `line` | Trends over time (1–4 series) | Direct endpoint labels (no legend), hero accent vs. gray context, callout annotation |
| `hbar` | Rankings & category comparisons | Sorted bars, zero baseline (Lie Factor = 1.0), direct bar-tip values, no x-axis ticks |
| `slopegraph` | Before vs. After across 3–6 items | Pure two-column slope lines, zero axes, direct left/right labels |
| `small_multiples` | Comparing 4–9 segments | Identical shared y-scale across all panels + ghost context curves |
| `sparkline` | Inline KPI trends | Axis-free word-sized trend line with subtle IQR band & start/end dots |
| `scatter` | Correlation, trade-offs, outliers | **Range-frame** spines trimmed strictly to `[min, max]`, optional median quadrants |
| `dumbbell` | Before/After or Target/Actual gaps | Hollow start → solid end dots, inline top key cue, right-aligned delta column |
| `waterfall` | Bridges (revenue, cost, wait reduction) | Floating bars, whisper-thin dashed bridge connectors, direct `+ / -` step labels |
| `bullet` | Actual vs. Target KPIs | Stephen Few nested qualitative bands + inner bar + vertical target tick |

**Hard-banned chart types:** `pie`, `donut`, `3d`, `3d_bar`, `3d_pie`, `radar`, `spider`, and `gauge` raise a validation error in `tufte_charts.py` and are penalized in `audit_deck.py`.

---

## Theme-Aware Inline SVGs (`scripts/svg_engine.py`)

Use `visual_diagram` or `split_story` with an inline `<svg>...</svg>` string or `.svg` file path. Any of the following placeholders are substituted automatically from the active theme (or extracted brand template):

`{{bg}}`, `{{bg_dark}}`, `{{surface}}`, `{{ink}}`, `{{ink_light}}`, `{{muted}}`, `{{muted_light}}`, `{{context}}`, `{{grid}}`, `{{accent}}`, `{{kicker_on_dark}}`.

Every SVG is embedded as **both** a 300-DPI transparent PNG fallback (works everywhere) and a native Office 2019+/365 `asvg:svgBlip` vector (infinite resolution + right-click **"Convert to Shape"**).

---

## Built-In Editorial Themes

- `editorial_warm` — Warm paper `#FAF9F6`, deep charcoal `#16181D`, terracotta `#C84B31`, Georgia + Helvetica Neue
- `nordic_slate` — Cool off-white `#F8FAFC`, slate `#0F172A`, cobalt `#2563EB`, Helvetica Neue
- `forest_paper` — Crisp ivory `#FBFBF8`, deep pine `#13221C`, forest `#1B6B50`, Georgia + Helvetica Neue
- `midnight_cinema` — Charcoal `#111318`, warm off-white `#F5F5F4`, coral `#E05A47`, Georgia + Helvetica Neue
