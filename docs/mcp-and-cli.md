# MCP Server, Agent Skill & CLI Reference

---

## 1. Installation

```bash
git clone https://github.com/flovv/no-bullets.git
cd no-bullets

# Using uv (recommended)
uv venv && uv pip install -e .

# Or using standard pip
python3 -m venv .venv && .venv/bin/pip install -e .
```

---

## 2. Using as an Agent Skill (Claude Code, Cursor, Codex, Antigravity)

Install in one command via [skills.sh](https://skills.sh):

```bash
npx skills add flovv/no-bullets
```

Or point your agent's skill directory directly to this repository. [`SKILL.md`](../SKILL.md) automatically equips your agent with:
- The 5 TED-style rhetorical blueprints in [`templates/`](../templates/)
- Ogilvy, Tufte, storytelling, and cognitive-science references in [`references/`](../references/)
- The deck builder, SVG engine, brand theme extractor, and visual/WCAG contrast critic in [`scripts/`](../scripts/)

---

## 3. Using as an MCP Server (9 Tools)

Add this portable configuration to Claude Desktop, Cursor, Antigravity, or any MCP-compatible client:

```json
{
  "mcpServers": {
    "no-bullets": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/path/to/no-bullets",
        "python",
        "mcp_server/server.py"
      ]
    }
  }
}
```

### Exposed MCP Tools

| Tool | Description |
|---|---|
| `get_story_template(name="list")` | List or fetch the 5 TED-style rhetorical blueprints (`ted_sparkline`, `ted_paradigm_shift`, `ted_mystery_reveal`, `ted_human_lens`, `ted_manifesto`) |
| `create_visual_deck(deck_spec, output_path)` | Build a 16:9 `.pptx` from JSON (14 archetypes, 4 themes, `template_path`, inline/file SVG, `editable: true` native charts) + pre-flight linter |
| `render_tufte_chart(chart_type, chart_spec, output_path, theme)` | Render a standalone 300-DPI Tufte chart PNG (9 chart types) |
| `render_svg_visual(svg_source, output_path, theme, output_width)` | Render a theme-aware SVG (file or inline `<svg>`) to a 300-DPI transparent PNG |
| `audit_pptx_deck(pptx_path)` | Score any existing `.pptx` (`0–100`) for text walls, ALL-CAPS/period headlines, tiny fonts, and banned pie/3D charts |
| `critique_visual_slides(pptx_path, out_dir)` | Render slide preview PNGs (LibreOffice if available, pure-Python PIL fallback otherwise) and score whitespace, edge-density clutter, element collisions, safe margins, and pixel-level WCAG contrast |
| `extract_brand_theme(template_pptx_path)` | Parse OOXML `theme1.xml` from any company `.pptx` or `.potx` to extract brand colors and fonts |
| `list_slide_archetypes()` | Inspect all 14 archetypes, 4 themes, 9 allowed charts, and banned chart types |
| `get_design_guidelines(topic="all")` | Retrieve `ogilvy`, `tufte`, `storytelling`, or `science` reference guides |

---

## 4. CLI Usage

```bash
# Build a deck from any TED blueprint or custom JSON spec
.venv/bin/python scripts/build_deck.py \
  --spec templates/ted_paradigm_shift.json \
  --output examples/paradigm_shift.pptx

# Extract a company brand theme from an existing .pptx/.potx file
.venv/bin/python scripts/template_extractor.py --template brand.pptx

# Audit any existing .pptx file against Ogilvy + Tufte rules
.venv/bin/python scripts/audit_deck.py --input examples/paradigm_shift.pptx

# Render slide previews and run visual + WCAG contrast critique
.venv/bin/python scripts/visual_critique.py --input examples/paradigm_shift.pptx --out-dir ./previews
```

To inherit a company's existing `.pptx`/`.potx` palette and fonts automatically during build, set `"template_path": "path/to/brand.pptx"` at the top level of your JSON deck spec.

---

## 5. Project Structure

```
no-bullets/
├── SKILL.md                              # Agent skill entrypoint
├── assets/                               # Rendered README preview visuals
├── docs/                                 # Technical reference documentation
│   ├── archetypes-and-charts.md          # 14 archetypes, 9 Tufte charts, SVG tokens
│   └── mcp-and-cli.md                    # MCP server, skill & CLI reference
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
    └── demo_story_spec.json              # Complete 9-slide demo deck spec
```
