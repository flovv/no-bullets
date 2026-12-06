#!/usr/bin/env python3
"""
MCP Server for Visual Storytelling PPTX (Ogilvy + Tufte Engine).

Exposes tools to:
- get_design_guidelines: Retrieve Ogilvy slide rules, Tufte dataviz rules, and Emotional Storytelling arc
- list_slide_archetypes: Inspect supported visual archetypes and themes
- render_tufte_chart: Generate a standalone 300-DPI Tufte chart PNG
- create_visual_deck: Build a clutter-free 16:9 PPTX from a declarative story JSON spec
- audit_pptx_deck: Score any existing .pptx against Ogilvy & Tufte rules

Run over stdio:
    python3 mcp_server/server.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# Ensure scripts/ is importable when launched from any cwd
ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
REFS_DIR = ROOT_DIR / "references"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

try:
    from mcp.server.mcpserver import MCPServer as _MCPServer
except ImportError:
    from mcp.server.fastmcp import FastMCP as _MCPServer

from audit_deck import audit_pptx
from build_deck import RENDERERS, THEMES, build_presentation
from svg_engine import render_svg_to_png
from template_extractor import extract_theme_from_pptx
from tufte_charts import render_chart
from visual_critique import critique_deck

mcp = _MCPServer("visual-storytelling-pptx")


@mcp.tool()
def get_design_guidelines(topic: str = "all") -> str:
    """Return Ogilvy slide rules, Tufte dataviz guidelines, emotional storytelling arc, and scientific evidence.

    Args:
        topic: One of 'all', 'ogilvy', 'tufte', 'storytelling', or 'science'.
    """
    mapping = {
        "ogilvy": REFS_DIR / "ogilvy-slide-guidelines.md",
        "tufte": REFS_DIR / "tufte-dataviz-guidelines.md",
        "storytelling": REFS_DIR / "emotional-storytelling-arc.md",
        "science": REFS_DIR / "scientific-evidence.md",
    }
    t = topic.lower().strip()
    if t == "all":
        parts = []
        for path in mapping.values():
            if path.exists():
                parts.append(path.read_text(encoding="utf-8"))
        return "\n\n---\n\n".join(parts)
    if t in mapping and mapping[t].exists():
        return mapping[t].read_text(encoding="utf-8")
    return f"Unknown topic '{topic}'. Choose from: all, ogilvy, tufte, storytelling, science."


@mcp.tool()
def list_slide_archetypes() -> str:
    """List all supported Ogilvy/Tufte slide archetypes, themes, and chart types."""
    info = {
        "archetypes": list(RENDERERS.keys()),
        "themes": {name: {"bg": cfg["bg"], "bg_dark": cfg["bg_dark"], "accent": cfg["accent"]} for name, cfg in THEMES.items()},
        "tufte_chart_types": ["line", "hbar", "slopegraph", "small_multiples", "sparkline", "scatter", "dumbbell", "waterfall", "bullet"],
        "banned_chart_types": ["pie", "donut", "3d", "3d_bar", "3d_pie", "radar", "spider", "gauge"],
    }
    return json.dumps(info, indent=2)


@mcp.tool()
def render_tufte_chart(
    chart_type: str,
    chart_spec: dict[str, Any],
    output_path: str,
    theme: str = "editorial_warm",
) -> str:
    """Render a standalone 300-DPI Tufte-compliant chart PNG (zero chartjunk, direct labels).

    Args:
        chart_type: 'line', 'hbar', 'slopegraph', 'small_multiples', 'sparkline', 'scatter', 'dumbbell', 'waterfall', or 'bullet'.
        chart_spec: Data & annotation specification for the chart.
        output_path: Destination PNG file path.
        theme: Palette name ('editorial_warm', 'nordic_slate', 'forest_paper', 'midnight_cinema').
    """
    palette = THEMES.get(theme, THEMES["editorial_warm"])
    saved = render_chart(chart_type, chart_spec, output_path, palette=palette)
    return json.dumps({"chart_path": str(Path(saved).resolve()), "chart_type": chart_type, "theme": theme}, indent=2)


@mcp.tool()
def create_visual_deck(deck_spec: dict[str, Any], output_path: str) -> str:
    """Build a visual storytelling 16:9 PPTX from a declarative JSON spec.

    Enforces Ogilvy visual hierarchy, Tufte high-DPI charts, emotional pacing,
    and runs an automated clutter/headline linter.

    Args:
        deck_spec: Dict containing 'theme' and 'slides' (list of archetype dicts).
        output_path: Destination .pptx file path.
    """
    result = build_presentation(deck_spec, output_path)
    return json.dumps(result, indent=2)


@mcp.tool()
def audit_pptx_deck(pptx_path: str) -> str:
    """Audit any existing .pptx file against Ogilvy & Tufte visual presentation rules.

    Args:
        pptx_path: Path to the .pptx file to audit.
    """
    report = audit_pptx(pptx_path)
    return json.dumps(report, indent=2)


@mcp.tool()
def critique_visual_slides(pptx_path: str, out_dir: str | None = None) -> str:
    """Render slide preview PNGs and run an EvoPresent-inspired aesthetic & defect critique.

    Computes whitespace ratio, edge-density clutter, element overlap/collision detection,
    safe-margin hygiene, WCAG text contrast, and combined aesthetic scores (0-100) per slide.

    Args:
        pptx_path: Path to the .pptx file to render and critique.
        out_dir: Optional directory to save rendered slide preview PNGs.
    """
    report = critique_deck(pptx_path, out_dir=out_dir)
    return json.dumps(report, indent=2)


@mcp.tool()
def extract_brand_theme(template_pptx_path: str) -> str:
    """Extract a company's color palette and font pairing from an existing .pptx/.potx template.

    The returned 'theme' dict can be passed as 'theme_overrides' or used automatically by
    setting 'template_path' in create_visual_deck.

    Args:
        template_pptx_path: Path to an existing brand .pptx or .potx file.
    """
    return json.dumps(extract_theme_from_pptx(template_pptx_path), indent=2)


@mcp.tool()
def render_svg_visual(
    svg_source: str,
    output_path: str,
    theme: str = "editorial_warm",
    output_width: int = 1800,
) -> str:
    """Render a theme-aware SVG (file path or inline <svg> markup) to a 300-DPI transparent PNG.

    Supports {{accent}}, {{ink}}, {{muted}}, {{bg}}, {{surface}}, and {{grid}} color tokens.

    Args:
        svg_source: File path to a .svg file OR raw inline '<svg ...>...</svg>' markup.
        output_path: Destination PNG file path.
        theme: Theme palette name ('editorial_warm', 'nordic_slate', 'forest_paper', 'midnight_cinema').
        output_width: Output pixel width for high-DPI rendering (default 1800).
    """
    palette = THEMES.get(theme, THEMES["editorial_warm"])
    png_path, _ = render_svg_to_png(svg_source, output_path, theme=palette, output_width=output_width)
    return json.dumps({"png_path": str(Path(png_path).resolve()), "theme": theme}, indent=2)


@mcp.tool()
def get_story_template(name: str = "list") -> str:
    """List or fetch TED-style rhetorical presentation blueprints (not generic corporate decks).

    Use stories only when they serve the idea: some blueprints lead with a paradox or
    shattered myth, while others zoom in on a human protagonist.

    Args:
        name: 'list' to see all blueprints + when to use each, or one of:
              'ted_sparkline', 'ted_paradigm_shift', 'ted_mystery_reveal',
              'ted_human_lens', 'ted_manifesto'.
    """
    templates_dir = ROOT_DIR / "templates"
    available = sorted(templates_dir.glob("*.json")) if templates_dir.exists() else []

    key = name.strip().lower().removesuffix(".json")
    if key in ("", "list", "all"):
        catalog = []
        for p in available:
            data = json.loads(p.read_text(encoding="utf-8"))
            meta = data.get("_meta", {})
            catalog.append({
                "name": p.stem,
                "style": meta.get("style", p.stem),
                "use_story": meta.get("use_story", ""),
                "when_to_use": meta.get("when_to_use", ""),
                "slide_count": len(data.get("slides", [])),
            })
        return json.dumps({"templates": catalog}, indent=2)

    target = templates_dir / f"{key}.json"
    if not target.exists():
        names = [p.stem for p in available]
        return f"Unknown template '{name}'. Available TED blueprints: {names}"
    return target.read_text(encoding="utf-8")


if __name__ == "__main__":
    mcp.run()
