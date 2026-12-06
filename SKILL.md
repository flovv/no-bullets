---
name: no-bullets
description: Build TED-style, clutter-free PowerPoint (.pptx) presentations rooted in David Ogilvy's visual hierarchy, Edward Tufte's 9 zero-chartjunk chart types, native OOXML SVG diagrams, and automated visual/WCAG contrast critique. Use when creating keynote decks, research talks, or data-driven presentations—or auditing existing PPTX decks for text walls and chartjunk.
---

# Visual Storytelling PPTX Skill (Ogilvy + Tufte Engine)

Build presentations that move audiences emotionally and prove claims visually—never text-wall documents disguised as slides.

Before designing a deck, consult the bundled references when needed:
- `references/ogilvy-slide-guidelines.md` — David Ogilvy's eye-tracking order, headline craft, captions, and 3-element poster rule.
- `references/tufte-dataviz-guidelines.md` — Edward Tufte's data-ink ratio, graphical integrity (Lie Factor ≈ 1.0), small multiples, sparklines, and chartjunk bans.
- `references/emotional-storytelling-arc.md` — 5-act emotional narrative structure, visual rhythm, and clutter budgets.
- `references/scientific-evidence.md` — Cognitive load (Mayer), Bateman (2010) visual-recall nuance, Zak's narrative neuroscience, and arXiv findings (EvoPresent, Character-Oriented Storytelling, ChatBCG).

---

## Core Non-Negotiable Design Rules

1. **Emotional Story First, Data as Proof:** Structure every deck as a 5-act arc:
   - *Act 1 — Human Hook:* Start with a real moment, photo, or tension—never a boring agenda slide.
   - *Act 2 — Status Quo / Tension:* Make the stakes undeniable (`big_stat`, `before_after`, or `editorial_quote`).
   - *Act 3 — Turning Point:* Reveal the core insight with a crisp Tufte chart and an Ogilvy headline.
   - *Act 4 — Transformation:* Show pattern-level proof (`small_multiples`, `slopegraph`, `sparkline_metrics`, `split_story`).
   - *Act 5 — Resolution:* End on one quiet, memorable line and one clear call to action (`closing_cta`)—never a generic "Thank You".
2. **Ogilvy Visual Hierarchy:**
   - Put the focal visual first; anchor headlines *below* or beside the image (+10% readership).
   - Caption every photograph or visual (+4× readership over body copy).
   - Never more than **3 competing elements** per slide.
   - Headlines MUST be **sentence case** (never ALL-CAPS), have **no trailing period**, and state a concrete insight (never vague labels like *"Q3 Overview"*).
   - Use quotes (`editorial_quote`) for authentic human voices (+28% recall).
3. **Tufte Data Integrity:**
   - **Zero chartjunk:** No top/right spines, no chart borders, no heavy gridlines, no 3D, no gradients.
   - **No pie or donut charts:** Use sorted horizontal bars (`hbar`), `slopegraph`, or `big_stat` instead.
   - **Direct labeling:** Label lines at endpoints and bars at tips—never separate legends.
   - **Grayscale by default:** Render context data in calm gray; reserve **1 accent color** strictly for the hero series or insight.
   - **Lie Factor ≈ 1.0:** Bar charts always start at zero; small multiples always share the same y-scale.
4. **Anti-Clutter Guardrails:**
   - Target **5–25 visible words per slide** (hard ceiling: 35 words).
   - **Zero bullet walls.** Move detailed talking points, caveats, and narrative script into `speaker_notes`.
   - **Never repeat the same slide archetype twice in a row.** Alternate visual density and light/dark canvas polarity intentionally.

---

## Workflow: Building a Visual Deck

### Step 1: Choose a TED-Style Rhetorical Arc (Use Stories Only When They Fit)
Pick a starting blueprint from `templates/` (or call `get_story_template`) based on the talk's rhetorical tension—never force a personal story when a paradox or shattered myth is sharper:
- `ted_sparkline.json` — *What Is vs. What Could Be* (Nancy Duarte keynote oscillation)
- `ted_paradigm_shift.json` — *The Myth vs. The Truth* (shatter conventional wisdom with evidence; no story needed)
- `ted_mystery_reveal.json` — *The Detective Arc* (Hans Rosling-style curiosity & layered Tufte proof; no story needed)
- `ted_human_lens.json` — *1 Person → The System → 1 Person* (when 1 real protagonist illuminates a system)
- `ted_manifesto.json` — *Pure Cinema (`< 10 words/slide`)* (including 0-word full-bleed photo pause slides)

Supported archetypes (14): `hero_cover`, `emotional_moment`, `big_stat`, `before_after`, `editorial_quote`, `tufte_chart` (9 chart types + optional `editable: true` native charts), `small_multiples`, `sparkline_metrics`, `split_story` (photo or SVG), `process_flow`, `timeline`, `tufte_table`, `visual_diagram` (theme-aware SVG + native `asvg:svgBlip`), `closing_cta`. Verify:
- No two consecutive slides share the same `type` (except intentional visual pauses).
- Detailed speaker narration lives in `speaker_notes`, not on the slide.
- For small non-chart conceptual visuals, author clean SVGs using `{{accent}}`, `{{ink}}`, `{{muted}}`, `{{surface}}`, and `{{bg}}` tokens.
- To match an existing company brand, set `"template_path": "path/to/brand.pptx"` in the JSON spec (or run `scripts/template_extractor.py`).

### Step 2: Generate or Stage Hero Imagery (When Applicable)
For `hero_cover`, `emotional_moment`, and `split_story`, prefer authentic, uncluttered single-subject photography (or generate bespoke editorial photography). `build_deck.py` automatically center-crops images without distortion and applies a subtle dark scrim when text sits over full-bleed photos.

### Step 3: Write the Declarative JSON Deck Spec
Choose a curated editorial theme (`editorial_warm`, `nordic_slate`, `forest_paper`, `midnight_cinema`) and write a JSON spec file. Example structure:

```json
{
  "theme": "editorial_warm",
  "slides": [
    {
      "type": "hero_cover",
      "kicker": "PATIENT EXPERIENCE INITIATIVE",
      "visual_phrase": "Every hour in a waiting room feels like a day",
      "headline": "How we cut ER discharge wait times by 62% without adding a single bed",
      "subtitle": "St. Jude Regional Medical Center — Annual Care Review",
      "speaker_notes": "Open by pausing for three seconds..."
    },
    {
      "type": "big_stat",
      "kicker": "THE HUMAN COST",
      "stat": "4.2 hrs",
      "headline": "Average time a cleared patient waited just for paperwork before going home",
      "source": "Source: Internal EHR timestamp audit, 14,200 visits (2025)",
      "speaker_notes": "Behind that 4.2 hours is an exhausted parent..."
    },
    {
      "type": "tufte_chart",
      "chart_type": "line",
      "kicker": "THE TURNING POINT",
      "headline": "Moving pharmacy sign-off upstream cut median discharge wait from 252 to 96 minutes",
      "chart": {
        "x": ["Jan", "Mar", "May", "Jul", "Sep", "Nov"],
        "y_unit": "Median minutes from clinical clearance to exit",
        "y_zero": true,
        "value_format": "{:.0f}m",
        "series": [
          {"name": "Regional peer average", "values": [240, 244, 238, 246, 241, 243], "highlight": false},
          {"name": "St. Jude ER", "values": [252, 248, 210, 142, 108, 96], "highlight": true}
        ],
        "annotation": {"x_index": 2, "y_value": 210, "text": "Upstream sign-off launched", "dx": 0.4, "dy": 32}
      },
      "source": "Source: St. Jude EHR & State Hospital Benchmark Registry (2026)"
    }
  ]
}
```

### Step 4: Build & Auto-Lint the PPTX
Run `scripts/build_deck.py` using the skill's Python environment:

```bash
python3 scripts/build_deck.py --spec deck_spec.json --output presentation.pptx
```

Review the JSON output's `warnings` array. Fix any clutter, ALL-CAPS, trailing-period, or consecutive-layout warnings before delivering the deck.

### Step 5: Audit the Generated (or Existing) PPTX
Run `scripts/audit_deck.py` to score every slide (0–100) for word density, element count, headline hygiene, and Tufte chart compliance:

```bash
python3 scripts/audit_deck.py --input presentation.pptx
```

### Step 6: Visual Render & Aesthetic Critique Loop (EvoPresent-Inspired)
Render slide previews to PNG and evaluate whitespace ratio, edge-density clutter, element collisions, and safe margins:

```bash
python3 scripts/visual_critique.py --input presentation.pptx --out-dir ./previews
```

Inspect any flagged defects (and view rendered preview PNGs when available), refine the JSON spec, and re-run until **overall aesthetic score >= 90**, **0 element overlaps**, and **average words per slide <= 30**.
