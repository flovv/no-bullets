# no-bullets

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![MCP Compatible](https://img.shields.io/badge/MCP-9%20tools-1B6B50.svg)](docs/mcp-and-cli.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-C84B31.svg)](LICENSE)

![no-bullets — Tufte Small Multiples, Dumbbell Gap Chart, Waterfall Bridge, and Native SVG Architecture Diagram](assets/hero_banner.png)

*Four slides generated from declarative JSON—zero manual PowerPoint formatting, 24 avg words/slide, 0 collisions, 98.5/100 automated aesthetic score.*

**PowerPoint decks fail when they read like Word documents.** `no-bullets` is an Agent Skill & MCP Server that turns a 50-line JSON spec into TED-style slides—with **9 Tufte charts**, **native editable SVGs**, and an **automated visual critic** that rejects bullet walls, ALL-CAPS headlines, low-contrast text, and pie charts.

---

## Present Like a TED Talk

Skip generic corporate templates ("QBR", "Pitch Deck"). Start from **5 TED-style rhetorical blueprints** (`0–22 words/slide`, talking points in speaker notes) and use personal stories *only when they serve the idea*:

| Blueprint | Rhetorical Structure | Story Needed? |
|---|---|---|
| [`ted_sparkline.json`](templates/ted_sparkline.json) | **What Is vs. What Could Be** — Nancy Duarte's keynote oscillation | Optional |
| [`ted_paradigm_shift.json`](templates/ted_paradigm_shift.json) | **The Myth vs. The Truth** — shatter conventional wisdom with evidence | No — lead with the belief |
| [`ted_mystery_reveal.json`](templates/ted_mystery_reveal.json) | **The Detective Arc** — Hans Rosling curiosity & layered Tufte reveals | No — lead with a paradox |
| [`ted_human_lens.json`](templates/ted_human_lens.json) | **1 Person → The System → 1 Person** — zoom in, prove at scale, zoom back in | Yes — one protagonist |
| [`ted_manifesto.json`](templates/ted_manifesto.json) | **Pure Cinema** (`< 10 words/slide`, includes 0-word full-bleed photo pauses) | Optional |

---

## More Visual Archetypes

| | |
|---|---|
| ![Big Stat — Split 128pt serif + 50pt grotesque unit](assets/big_stat.png) | ![Tufte Horizontal Bars — Zero baseline, direct labels](assets/tufte_hbar.png) |
| ![Process Flow — Numbered badges, hairline connector](assets/process_flow.png) | ![Tufte Booktabs Table — Zero vertical borders](assets/tufte_table.png) |

---

## Try It in 30 Seconds

**Install as an Agent Skill (Claude Code, Cursor, Codex, Antigravity via [skills.sh](https://skills.sh)):**

```bash
npx skills add flovv/no-bullets
```

**Or run locally via CLI / MCP Server:**

```bash
git clone https://github.com/flovv/no-bullets.git
cd no-bullets && uv venv && uv pip install -e .

.venv/bin/python scripts/build_deck.py --spec templates/ted_paradigm_shift.json --output deck.pptx
.venv/bin/python scripts/visual_critique.py --input deck.pptx
```

---

## Documentation

- **[Archetypes, 9 Tufte Charts & Theme-Aware SVGs](docs/archetypes-and-charts.md)** — All 14 slide layouts, chart rules, banned chart list, and `{{accent}}` SVG tokens.
- **[MCP Server, Agent Skill & CLI Reference](docs/mcp-and-cli.md)** — Portable MCP config, all 9 tools, brand `.pptx` theme extraction, and project structure.
- **[Research & Design Principles](references/scientific-evidence.md)** — [Ogilvy](references/ogilvy-slide-guidelines.md), [Tufte](references/tufte-dataviz-guidelines.md), [Emotional Arc](references/emotional-storytelling-arc.md), and cognitive-science / arXiv citations.

## License

MIT — see [LICENSE](LICENSE).
