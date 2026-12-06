# Visual Storytelling PPTX

**An Agent Skill & MCP Server for clutter-free, emotionally resonant PowerPoint (`.pptx`) decks.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![MCP Compatible](https://img.shields.io/badge/MCP-9%20tools-1B6B50.svg)](https://modelcontextprotocol.io/)
[![License: MIT](https://img.shields.io/badge/license-MIT-C84B31.svg)](LICENSE)

![Ogilvy Hero Cover — Editorial photography with tight-tracked serif display typography and inline accent highlight](assets/hero_cover.png)

Most AI slide generators still produce cluttered bullet walls and default Office charts. **Visual Storytelling PPTX** encodes editorial craft directly into the layout engine, chart renderer, and automated critic:

- **Ogilvy Visual Hierarchy** — Visual first, sentence-case headlines without periods, tight display tracking, wide-tracked kickers, and a strict ≤ 35-word clutter budget.
- **Tufte Data Integrity** — 300-DPI direct-labeled lines, sorted horizontal bars, slopegraphs, small multiples, sparklines, and booktabs tables (zero legends, zero chartjunk, hard ban on pie & 3D charts; optional `editable: true` native PowerPoint charts).
- **Closed-Loop Aesthetic QA** — Built-in Ogilvy/Tufte auditor (`0–100` score), element collision detection, safe-margin checks, and pixel-level WCAG contrast critique—no LibreOffice required.

---

## Visual Showcase

| Archetype | Preview |
|---|---|
| **Big Stat** — Split `128pt` bold serif figure + `50pt` light grotesque unit, wide-tracked kicker | ![Big Stat slide](assets/big_stat.png) |
| **Tufte Small Multiples** — Shared vertical scale, muted ghost context curves, single terracotta focus | ![Tufte Small Multiples slide](assets/small_multiples.png) |
| **Tufte Horizontal Bars** — Zero baseline, direct bar-tip labels, zero chartjunk (`forest_paper` theme) | ![Tufte Horizontal Bar slide](assets/tufte_hbar.png) |
| **Tufte Dumbbell Gap Chart** — Hollow→solid dots, inline direct key, right-aligned delta column | ![Tufte Dumbbell slide](assets/tufte_dumbbell.png) |
| **Tufte Waterfall Bridge** — Floating driver bars, whisper-thin bridge connectors, direct step labels | ![Tufte Waterfall slide](assets/tufte_waterfall.png) |
| **Process Flow** — Clean numbered circles, hairline connector, accented focal step | ![Process Flow slide](assets/process_flow.png) |
| **Visual Diagram (SVG)** — Theme-aware conceptual SVG embedded as native OOXML `asvg:svgBlip` + 300-DPI PNG fallback | ![Visual Diagram SVG slide](assets/visual_diagram.png) |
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
Point your agent's skill directory to this repository (it includes [`SKILL.md`](SKILL.md) plus bundled design references and scripts). Your agent automatically applies the 5-act emotional storytelling arc, Ogilvy headline hygiene, Tufte charts, theme-aware SVGs, and post-build visual critique.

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
| `get_story_template` | List or fetch 5 **TED-style rhetorical blueprints** (`ted_sparkline`, `ted_paradigm_shift`, `ted_mystery_reveal`, `ted_human_lens`, `ted_manifesto`) — use stories only when they fit |
| `create_visual_deck` | Build a 16:9 `.pptx` from JSON (14 archetypes, 4 editorial themes, `template_path`, inline/file SVG, `editable: true` native charts) |
| `render_tufte_chart` | Render a standalone 300-DPI Tufte chart PNG (`line`, `hbar`, `slopegraph`, `small_multiples`, `sparkline`, `scatter`, `dumbbell`, `waterfall`, `bullet`) |
| `render_svg_visual` | Render a theme-aware SVG (inline or file) using `{{accent}}`/`{{ink}}` tokens to a 300-DPI transparent PNG |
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

## TED-Style Rhetorical Blueprints (`templates/`)

Rather than generic corporate templates, blueprints are organized by **rhetorical tension**—using personal stories only when they genuinely illuminate the idea:

| Blueprint | Style | Story Needed? |
|---|---|---|
| [`ted_sparkline.json`](templates/ted_sparkline.json) | *What Is vs. What Could Be* (Nancy Duarte keynote oscillation) | Optional |
| [`ted_paradigm_shift.json`](templates/ted_paradigm_shift.json) | *The Myth vs. The Truth* (shatter conventional wisdom with evidence) | No — lead with the belief |
| [`ted_mystery_reveal.json`](templates/ted_mystery_reveal.json) | *The Detective Arc* (Hans Rosling curiosity & layered Tufte reveals) | No — lead with a paradox |
| [`ted_human_lens.json`](templates/ted_human_lens.json) | *1 Person → The System → 1 Person* | Yes — one specific protagonist |
| [`ted_manifesto.json`](templates/ted_manifesto.json) | *Pure Cinema* (`< 10 words/slide`, includes 0-word photo pauses) | Optional |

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
│   ├── emotional-storytelling-arc.md     # 5-act story arc & clutter guardrails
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
