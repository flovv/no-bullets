# Visual Storytelling PPTX

**Build TED-style, clutter-free PowerPoint (`.pptx`) decks from declarative JSON — enforcing Tufte charts, Ogilvy layouts, native SVG vectors, and automated visual QA.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![MCP Compatible](https://img.shields.io/badge/MCP-9%20tools-1B6B50.svg)](https://modelcontextprotocol.io/)
[![License: MIT](https://img.shields.io/badge/license-MIT-C84B31.svg)](LICENSE)

![Visual Storytelling PPTX — Tufte Small Multiples, Dumbbell Gap Chart, Waterfall Bridge, and Native SVG Architecture Diagram](assets/hero_banner.png)

---

## Present Like a TED Talk (`templates/`)

Most slide generators output corporate bullet walls organized by department ("QBR", "Pitch Deck"). **Visual Storytelling PPTX** starts from **5 TED-style rhetorical blueprints**—built for a live speaker (`0–22 words/slide`, talking points in speaker notes) and using personal stories *only when they genuinely serve the idea*:

| Blueprint | Rhetorical Structure | Story Needed? |
|---|---|---|
| [`ted_sparkline.json`](templates/ted_sparkline.json) | **What Is vs. What Could Be** — Nancy Duarte's keynote oscillation | Optional |
| [`ted_paradigm_shift.json`](templates/ted_paradigm_shift.json) | **The Myth vs. The Truth** — shatter conventional wisdom with evidence | No — lead with the belief |
| [`ted_mystery_reveal.json`](templates/ted_mystery_reveal.json) | **The Detective Arc** — Hans Rosling curiosity & layered Tufte reveals | No — lead with a paradox |
| [`ted_human_lens.json`](templates/ted_human_lens.json) | **1 Person → The System → 1 Person** — zoom in, prove at scale, zoom back in | Yes — one specific protagonist |
| [`ted_manifesto.json`](templates/ted_manifesto.json) | **Pure Cinema** (`< 10 words/slide`, includes 0-word full-bleed photo pauses) | Optional |

---

## Why This Exists

- **Ogilvy Visual Hierarchy** — Sentence-case headlines without periods, tight display tracking, wide-tracked kickers, split `128pt` stat / `50pt` unit sizing, and a strict ≤ 35-word clutter budget.
- **9 Tufte Charts (Zero Chartjunk)** — 300-DPI `line`, `hbar`, `slopegraph`, `small_multiples`, `sparkline`, range-frame `scatter`, `dumbbell`, `waterfall`, and `bullet` (plus `editable: true` native PowerPoint charts; hard ban on pie, donut, 3D, radar, and gauge charts).
- **Native OOXML SVG Vectors** — Author theme-aware inline SVGs (`{{accent}}`, `{{ink}}`, `{{surface}}`) embedded as true PowerPoint 365 `asvg:svgBlip` vectors ("Convert to Shape") with 300-DPI transparent PNG fallbacks.
- **Zero-LibreOffice Aesthetic QA** — Built-in Ogilvy/Tufte auditor (`0–100` score), element collision detection, safe-margin checks, and pixel-level WCAG text contrast critique.

---

## More Slide Archetypes

| Archetype | Preview |
|---|---|
| **Big Stat** — Split `128pt` bold serif figure + `50pt` light grotesque unit, wide-tracked kicker | ![Big Stat slide](assets/big_stat.png) |
| **Tufte Horizontal Bars** — Zero baseline, direct bar-tip labels, zero chartjunk (`forest_paper` theme) | ![Tufte Horizontal Bar slide](assets/tufte_hbar.png) |
| **Process Flow** — Clean numbered circles, hairline connector, accented focal step | ![Process Flow slide](assets/process_flow.png) |
| **Tufte Booktabs Table** — Zero vertical borders, zero zebra stripes, right-aligned numbers | ![Tufte Table slide](assets/tufte_table.png) |

---

## Installation

```bash
git clone https://github.com/flovv/visual-storytelling-pptx.git
cd visual-storytelling-pptx

# Using uv (recommended)
uv venv && uv pip install -e .

# Or using standard pip
python3 -m venv .venv && .venv/bin/pip install -e .
```

---

## 3 Ways to Use It

### 1. As an Agent Skill (Claude Code, Cursor, Antigravity)
Point your agent's skill directory to this repository (it includes [`SKILL.md`](SKILL.md), the 5 TED blueprints, research references, and Python scripts).

### 2. As an MCP Server (9 Tools)
Add this portable entry to your MCP client config (Claude Desktop, Cursor, Antigravity, etc.):

```json
{
  "mcpServers": {
    "visual-storytelling-pptx": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/path/to/visual-storytelling-pptx",
        "python",
        "mcp_server/server.py"
      ]
    }
  }
}
```

| MCP Tool | Purpose |
|---|---|
| `get_story_template` | List or fetch the 5 TED-style rhetorical blueprints |
| `create_visual_deck` | Build a 16:9 `.pptx` from JSON (14 archetypes, 4 themes, `template_path`, inline/file SVG, `editable: true` native charts) |
| `render_tufte_chart` | Render a standalone 300-DPI Tufte chart PNG (9 chart types) |
| `render_svg_visual` | Render a theme-aware SVG (`{{accent}}`/`{{ink}}`) to a 300-DPI transparent PNG |
| `audit_pptx_deck` | Score any existing `.pptx` (`0–100`) for text walls, ALL-CAPS/period headlines, and banned pie/3D charts |
| `critique_visual_slides` | Render slide previews and score whitespace, edge-density clutter, collisions, safe margins, and WCAG contrast |
| `extract_brand_theme` | Extract a company's color palette and font pairing from any existing `.pptx` / `.potx` template |
| `list_slide_archetypes` | Inspect all 14 archetypes, themes, and allowed/banned chart types |
| `get_design_guidelines` | Retrieve Ogilvy, Tufte, Emotional Storytelling, or Scientific Evidence references |

### 3. Via CLI

```bash
# Build from any TED-style blueprint or custom spec
.venv/bin/python scripts/build_deck.py \
  --spec templates/ted_paradigm_shift.json \
  --output examples/paradigm_shift.pptx

# Extract a company brand theme from an existing .pptx/.potx template
.venv/bin/python scripts/template_extractor.py --template brand.pptx

# Audit any .pptx deck against Ogilvy + Tufte rules
.venv/bin/python scripts/audit_deck.py --input examples/paradigm_shift.pptx

# Render slide previews and run visual + WCAG contrast critique
.venv/bin/python scripts/visual_critique.py --input examples/paradigm_shift.pptx
```

---

## Project Structure

```
visual-storytelling-pptx/
├── SKILL.md                              # Agent skill entrypoint
├── assets/                               # Rendered README preview visuals
├── templates/                            # 5 TED-style rhetorical blueprints (JSON)
├── references/
│   ├── ogilvy-slide-guidelines.md        # Synthesized Ogilvy visual & headline rules
│   ├── tufte-dataviz-guidelines.md       # Synthesized Tufte dataviz rules
│   ├── emotional-storytelling-arc.md     # Narrative arc & clutter guardrails
│   └── scientific-evidence.md            # Cognitive science, neuroscience & arXiv research
├── scripts/
│   ├── tufte_charts.py                   # 300-DPI Tufte chart engine (9 chart types)
│   ├── svg_engine.py                     # Theme-aware SVG rasterizer + native OOXML svgBlip embedder
│   ├── template_extractor.py             # OOXML brand palette & font extractor
│   ├── build_deck.py                     # 14-archetype PPTX builder + editable native charts
│   ├── audit_deck.py                     # Automated Ogilvy + Tufte PPTX auditor
│   └── visual_critique.py                # Slide renderer, WCAG contrast & aesthetic critic
├── mcp_server/
│   └── server.py                         # MCP server exposing all 9 tools
└── examples/
    └── demo_story_spec.json              # Complete 9-slide emotional + data-driven demo deck
```

## License

MIT — see [LICENSE](LICENSE).
