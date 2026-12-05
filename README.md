# Visual Storytelling PPTX — Agent Skill & MCP Server

Build clutter-free, emotionally resonant PowerPoint (`.pptx`) decks combining:
- **David Ogilvy's visual hierarchy** (visual first, headline anchored below, captioned imagery, sentence-case headlines without periods, max 3 elements per slide, quotes for recall).
- **Edward Tufte's data visualization integrity** (maximum data-ink ratio, zero chartjunk, Lie Factor ≈ 1.0, direct endpoint labels instead of legends, grayscale-by-default with 1 intentional accent color, small multiples, slopegraphs, sparklines, hard ban on pie & 3D charts).
- **Emotional storytelling architecture** (5-act narrative arc, alternating visual density & light/dark polarity, speaker notes for detailed talking points, and EvoPresent-inspired visual & WCAG contrast critique).

![Ogilvy Hero Cover — Editorial photography with tight-tracked serif display typography and inline accent highlight](assets/hero_cover.png)

---

## Visual Showcase

| Archetype | Preview |
|---|---|
| **Big Stat** — Split `128pt` bold serif figure + `50pt` light grotesque unit, wide-tracked kicker | ![Big Stat slide](assets/big_stat.png) |
| **Tufte Small Multiples** — Shared vertical scale, muted ghost context curves, single terracotta focus | ![Tufte Small Multiples slide](assets/small_multiples.png) |
| **Tufte Horizontal Bars** — Zero baseline, direct bar-tip labels, zero chartjunk (`forest_paper` theme) | ![Tufte Horizontal Bar slide](assets/tufte_hbar.png) |
| **Process Flow** — Clean numbered circles, hairline connector, accented focal step | ![Process Flow slide](assets/process_flow.png) |
| **Tufte Booktabs Table** — Zero vertical borders, zero zebra stripes, right-aligned numbers | ![Tufte Table slide](assets/tufte_table.png) |

---

## Project Structure

```
visual-storytelling-pptx/
├── SKILL.md                              # Agent skill instructions
├── references/
│   ├── ogilvy-slide-guidelines.md        # Synthesized Ogilvy visual & headline rules
│   ├── tufte-dataviz-guidelines.md       # Synthesized Tufte dataviz rules
│   ├── emotional-storytelling-arc.md     # 5-act story arc & clutter guardrails
│   └── scientific-evidence.md            # Cognitive science, neuroscience & arXiv research
├── scripts/
│   ├── tufte_charts.py                   # 300-DPI Tufte chart engine
│   ├── template_extractor.py             # OOXML brand palette & font extractor for .pptx/.potx
│   ├── build_deck.py                     # Declarative JSON -> 16:9 PPTX builder (13 archetypes + editable charts)
│   ├── audit_deck.py                     # Automated Ogilvy + Tufte PPTX auditor (0–100 score)
│   └── visual_critique.py                # EvoPresent-inspired slide renderer, WCAG contrast & aesthetic critic
├── mcp_server/
│   └── server.py                         # FastMCP/MCPServer stdio server exposing all 7 tools
└── examples/
    └── demo_story_spec.json              # Complete 9-slide emotional + data-driven demo deck
```

---

## Quick Start (CLI)

```bash
# Build the demo deck
.venv/bin/python scripts/build_deck.py \
  --spec examples/demo_story_spec.json \
  --output examples/demo_story.pptx

# Extract a company brand theme from an existing .pptx/.potx template
.venv/bin/python scripts/template_extractor.py --template brand.pptx

# Audit any .pptx deck against Ogilvy + Tufte rules
.venv/bin/python scripts/audit_deck.py --input examples/demo_story.pptx

# Render slide previews and run EvoPresent-style visual & WCAG contrast critique
.venv/bin/python scripts/visual_critique.py --input examples/demo_story.pptx
```

---

## Using as an MCP Server

Add the following entry to your MCP client configuration (Claude Desktop, Cursor, Antigravity, etc.):

```json
{
  "mcpServers": {
    "visual-storytelling-pptx": {
      "command": "/home/antigravity/visual-storytelling-pptx/.venv/bin/python",
      "args": ["/home/antigravity/visual-storytelling-pptx/mcp_server/server.py"]
    }
  }
}
```

### Exposed MCP Tools
1. `get_design_guidelines(topic)` — Returns Ogilvy, Tufte, Emotional Storytelling, or Scientific Evidence references (`all` | `ogilvy` | `tufte` | `storytelling` | `science`).
2. `list_slide_archetypes()` — Lists the 13 visual archetypes, 4 editorial themes, and allowed/banned chart types.
3. `render_tufte_chart(chart_type, chart_spec, output_path, theme)` — Renders a standalone 300-DPI Tufte chart PNG.
4. `create_visual_deck(deck_spec, output_path)` — Generates a 16:9 `.pptx` (supports `template_path`, `editable: true` native charts, and automated linting).
5. `audit_pptx_deck(pptx_path)` — Scores any `.pptx` file (0–100) for clutter, text walls, headline hygiene, and chartjunk.
6. `critique_visual_slides(pptx_path, out_dir)` — Renders slide preview PNGs and scores whitespace, edge-density clutter, element collisions, safe margins, and WCAG text contrast.
7. `extract_brand_theme(template_pptx_path)` — Extracts a company's color palette and font pairing from any existing `.pptx` / `.potx` template.
