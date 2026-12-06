#!/usr/bin/env python3
"""
Visual Storytelling PPTX Builder (Ogilvy + Tufte Engine).

Builds clean, emotionally resonant, clutter-free 16:9 PowerPoint decks from a
declarative JSON specification with editorial typography (tight display tracking,
tracked uppercase kickers, split stat/unit sizing, and inline **accent** emphasis).

Usage:
    python3 build_deck.py --spec path/to/deck.json --output path/to/output.pptx
"""

from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

from svg_engine import add_svg_to_slide, is_svg_source
from template_extractor import extract_theme_from_pptx
from tufte_charts import render_chart, render_sparkline


SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

THEMES: dict[str, dict[str, str]] = {
    "editorial_warm": {
        "bg": "#FAF9F6",
        "bg_dark": "#16181D",
        "surface": "#F1EFEA",
        "ink": "#16181D",
        "ink_light": "#FAF9F6",
        "muted": "#666C77",
        "muted_light": "#B8BEC9",
        "context": "#C5C8CE",
        "grid": "#E7E5DF",
        "accent": "#C84B31",
        "kicker_on_dark": "#F4B8A8",
        "font_display": "Georgia",
        "font_body": "Helvetica Neue",
    },
    "nordic_slate": {
        "bg": "#F8FAFC",
        "bg_dark": "#0F172A",
        "surface": "#EFF3F8",
        "ink": "#0F172A",
        "ink_light": "#F8FAFC",
        "muted": "#64748B",
        "muted_light": "#B4C2D4",
        "context": "#CBD5E1",
        "grid": "#E2E8F0",
        "accent": "#2563EB",
        "kicker_on_dark": "#93C5FD",
        "font_display": "Helvetica Neue",
        "font_body": "Helvetica Neue",
    },
    "forest_paper": {
        "bg": "#FBFBF8",
        "bg_dark": "#13221C",
        "surface": "#EFF3EE",
        "ink": "#14211B",
        "ink_light": "#FBFBF8",
        "muted": "#5A6B63",
        "muted_light": "#BDD0C6",
        "context": "#C3CFC9",
        "grid": "#E2E8E4",
        "accent": "#1B6B50",
        "kicker_on_dark": "#A7F3D0",
        "font_display": "Georgia",
        "font_body": "Helvetica Neue",
    },
    "midnight_cinema": {
        "bg": "#111318",
        "bg_dark": "#090A0D",
        "surface": "#1B1F27",
        "ink": "#F5F5F4",
        "ink_light": "#F5F5F4",
        "muted": "#9CA3AF",
        "muted_light": "#B8BEC9",
        "context": "#4B5563",
        "grid": "#262B36",
        "accent": "#E05A47",
        "kicker_on_dark": "#F6B3A8",
        "font_display": "Georgia",
        "font_body": "Helvetica Neue",
    },
}


def _rgb(hex_str: str) -> RGBColor:
    h = hex_str.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _set_bg(slide, hex_color: str) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(hex_color)


def _add_rect(slide, left, top, width, height, fill_hex: str, line_hex: str | None = None):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill_hex)
    if line_hex:
        shape.line.color.rgb = _rgb(line_hex)
        shape.line.width = Pt(0.75)
    else:
        shape.line.fill.background()
    return shape


def _set_run_tracking(run, letter_spacing_pt: float) -> None:
    """Apply OOXML character spacing (spc in hundredths of a point)."""
    if not letter_spacing_pt:
        return
    rPr = run._r.get_or_add_rPr()
    rPr.set("spc", str(int(round(letter_spacing_pt * 100))))


def _add_text(
    slide,
    left,
    top,
    width,
    height,
    text: str,
    font_name: str,
    font_size: int,
    color_hex: str,
    bold: bool = False,
    italic: bool = False,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    line_spacing: float = 1.12,
    letter_spacing_pt: float = 0.0,
    accent_hex: str | None = None,
):
    """Add formatted text supporting inline **accent** highlights and OOXML tracking."""
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Pt(2)
    tf.margin_right = Pt(2)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)

    lines = text.split("\n")
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing

        # Support inline **highlighted phrase** rendered in accent_hex
        tokens = re.split(r"(\*\*.*?\*\*)", line) if accent_hex and "**" in line else [line]
        for tok in tokens:
            if not tok:
                continue
            is_accent = bool(accent_hex and tok.startswith("**") and tok.endswith("**") and len(tok) > 4)
            chunk = tok[2:-2] if is_accent else tok
            run = p.add_run()
            run.text = chunk
            run.font.name = font_name
            run.font.size = Pt(font_size)
            run.font.bold = True if is_accent else bold
            run.font.italic = italic
            run.font.color.rgb = _rgb(accent_hex if is_accent else color_hex)
            _set_run_tracking(run, letter_spacing_pt)
    return tb


def _add_kicker(slide, left, top, width, text: str, theme: dict[str, str], on_dark: bool = False) -> None:
    """Render an editorial wide-tracked uppercase kicker (11pt, +1.6pt tracking)."""
    color = theme.get("kicker_on_dark", theme["ink_light"]) if on_dark else theme["accent"]
    _add_text(
        slide,
        left,
        top,
        width,
        Inches(0.35),
        text.upper(),
        theme["font_body"],
        11,
        color,
        bold=True,
        letter_spacing_pt=1.6,
    )


def _add_notes(slide, notes_text: str | None) -> None:
    if not notes_text:
        return
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = notes_text


def _prepare_cropped_image(
    image_path: str,
    target_w_in: float,
    target_h_in: float,
    tmp_dir: str,
    add_bottom_scrim: bool = False,
    scrim_alpha: int = 205,
) -> str:
    """Center-crop image to exact aspect ratio (no distortion) and optionally apply a subtle dark scrim."""
    img = Image.open(image_path).convert("RGBA")
    src_w, src_h = img.size
    target_ratio = target_w_in / target_h_in
    src_ratio = src_w / src_h

    if src_ratio > target_ratio:
        new_w = int(src_h * target_ratio)
        left = (src_w - new_w) // 2
        img = img.crop((left, 0, left + new_w, src_h))
    else:
        new_h = int(src_w / target_ratio)
        top = (src_h - new_h) // 2
        img = img.crop((0, top, src_w, top + new_h))

    px_w = max(800, int(target_w_in * 150))
    px_h = max(450, int(target_h_in * 150))
    img = img.resize((px_w, px_h), Image.Resampling.LANCZOS)

    if add_bottom_scrim:
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        start_y = int(px_h * 0.32)
        for y in range(start_y, px_h):
            t = (y - start_y) / max(px_h - start_y, 1)
            alpha = int(scrim_alpha * (t ** 1.15))
            draw.line([(0, y), (px_w, y)], fill=(10, 12, 16, alpha))
        img = Image.alpha_composite(img, overlay)

    out = os.path.join(tmp_dir, f"img_{abs(hash((image_path, target_w_in, target_h_in, add_bottom_scrim)))}.png")
    img.convert("RGB").save(out, "PNG")
    return out


def _add_accent_bar(slide, left, top, width, accent_hex: str) -> None:
    _add_rect(slide, left, top, width, Inches(0.05), accent_hex)


def _add_source_footer(slide, source: str | None, theme: dict[str, str], dark: bool = False) -> None:
    if not source:
        return
    color = theme["muted_light"] if dark else theme["muted"]
    _add_text(
        slide,
        Inches(0.85),
        Inches(6.92),
        Inches(11.6),
        Inches(0.28),
        source,
        theme["font_body"],
        10,
        color,
    )


def _split_stat_and_unit(stat_str: str) -> tuple[str, str]:
    """Split '4.2 hrs' -> ('4.2', ' hrs') or '18 TWh' -> ('18', ' TWh') for typographic scale contrast."""
    m = re.match(r"^([+\-$€£]?\d[\d.,]*%?)\s+(.+)$", stat_str.strip())
    if m:
        return m.group(1), " " + m.group(2)
    return stat_str.strip(), ""


def _lint_spec(spec: dict[str, Any]) -> list[dict[str, Any]]:
    """Run Ogilvy + Tufte pre-flight checks on the deck specification."""
    warnings: list[dict[str, Any]] = []
    slides = spec.get("slides", [])
    prev_type = None

    for i, s in enumerate(slides, start=1):
        stype = s.get("type", "")
        headline = (s.get("headline") or s.get("title") or "").strip().replace("**", "")

        if prev_type and stype == prev_type:
            warnings.append({
                "slide": i,
                "rule": "Visual Rhythm",
                "message": f"Consecutive '{stype}' slides detected. Vary archetypes to maintain emotional pacing.",
            })
        prev_type = stype

        if headline:
            alpha_chars = [c for c in headline if c.isalpha()]
            if len(alpha_chars) >= 6 and headline == headline.upper():
                warnings.append({
                    "slide": i,
                    "rule": "Ogilvy Typography",
                    "message": f"Headline is ALL-CAPS ('{headline[:40]}'). Use sentence case for faster reading.",
                })
            if headline.endswith("."):
                warnings.append({
                    "slide": i,
                    "rule": "Ogilvy Headline",
                    "message": "Headline ends with a period. Remove full stops from headlines to preserve forward momentum.",
                })

        visible_texts: list[str] = []
        for key in ("kicker", "headline", "title", "subtitle", "caption", "stat", "quote", "attribution", "cta"):
            val = s.get(key)
            if isinstance(val, str):
                visible_texts.append(val.replace("**", ""))
        for key in ("points", "before_points", "after_points"):
            vals = s.get(key)
            if isinstance(vals, list):
                visible_texts.extend(str(v) for v in vals)
                if len(vals) > 3:
                    warnings.append({
                        "slide": i,
                        "rule": "Ogilvy 3-Element Rule",
                        "message": f"'{key}' has {len(vals)} items (max recommended: 3). Move detail to speaker notes.",
                    })

        word_count = sum(len(t.split()) for t in visible_texts)
        if word_count > 40:
            warnings.append({
                "slide": i,
                "rule": "Clutter Budget",
                "message": f"Slide has {word_count} visible words (target <= 35). Trim copy and move details to speaker_notes.",
            })

    return warnings


# ---------------------------------------------------------------------------
# Slide Archetype Renderers
# ---------------------------------------------------------------------------

def _render_hero_cover(prs, s: dict[str, Any], theme: dict[str, str], tmp_dir: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    img_path = s.get("image")
    full_bleed = bool(s.get("full_bleed", False))

    if img_path and os.path.exists(img_path) and full_bleed:
        cropped = _prepare_cropped_image(img_path, 13.333, 7.5, tmp_dir, add_bottom_scrim=True, scrim_alpha=215)
        slide.shapes.add_picture(cropped, Inches(0), Inches(0), width=SLIDE_W, height=SLIDE_H)
        if s.get("kicker"):
            _add_kicker(slide, Inches(0.9), Inches(4.25), Inches(10.0), s["kicker"], theme, on_dark=True)
        _add_text(
            slide,
            Inches(0.9),
            Inches(4.65),
            Inches(10.4),
            Inches(1.55),
            s.get("headline", ""),
            theme["font_display"],
            44,
            theme["ink_light"],
            bold=True,
            line_spacing=1.06,
            letter_spacing_pt=-0.4,
            accent_hex=theme.get("kicker_on_dark", theme["accent"]),
        )
        if s.get("subtitle"):
            _add_text(slide, Inches(0.9), Inches(6.28), Inches(10.0), Inches(0.55), s["subtitle"], theme["font_body"], 17, theme["muted_light"], line_spacing=1.2)
    else:
        # Ogilvy classic: Hero visual on top (60% height), editorial headline anchored BELOW
        _set_bg(slide, theme["bg"])
        if img_path and os.path.exists(img_path):
            cropped = _prepare_cropped_image(img_path, 13.333, 4.45, tmp_dir)
            slide.shapes.add_picture(cropped, Inches(0), Inches(0), width=SLIDE_W, height=Inches(4.45))
        else:
            _add_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(4.15), theme["bg_dark"])
            _add_accent_bar(slide, Inches(0.9), Inches(3.8), Inches(1.3), theme["accent"])
            if s.get("kicker"):
                _add_kicker(slide, Inches(0.9), Inches(1.45), Inches(10.0), s["kicker"], theme, on_dark=True)
            if s.get("visual_phrase"):
                _add_text(slide, Inches(0.9), Inches(2.0), Inches(10.4), Inches(1.4), s["visual_phrase"], theme["font_display"], 32, theme["ink_light"], italic=True, line_spacing=1.18)

        _add_text(
            slide,
            Inches(0.9),
            Inches(4.78),
            Inches(10.6),
            Inches(1.35),
            s.get("headline", ""),
            theme["font_display"],
            40,
            theme["ink"],
            bold=True,
            line_spacing=1.06,
            letter_spacing_pt=-0.35,
            accent_hex=theme["accent"],
        )
        if s.get("subtitle"):
            _add_text(slide, Inches(0.9), Inches(6.28), Inches(10.5), Inches(0.55), s["subtitle"], theme["font_body"], 16, theme["muted"])

    _add_notes(slide, s.get("speaker_notes"))


def _render_emotional_moment(prs, s: dict[str, Any], theme: dict[str, str], tmp_dir: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    img_path = s.get("image")
    headline = (s.get("headline") or "").strip()
    caption = (s.get("caption") or "").strip()
    has_text = bool(headline or caption)

    if img_path and os.path.exists(img_path):
        cropped = _prepare_cropped_image(img_path, 13.333, 7.5, tmp_dir, add_bottom_scrim=has_text, scrim_alpha=205)
        slide.shapes.add_picture(cropped, Inches(0), Inches(0), width=SLIDE_W, height=SLIDE_H)
        if has_text:
            _add_accent_bar(slide, Inches(0.95), Inches(5.08), Inches(0.85), theme["accent"])
        if headline:
            _add_text(
                slide,
                Inches(0.95),
                Inches(5.32),
                Inches(10.4),
                Inches(1.35),
                headline,
                theme["font_display"],
                36,
                theme["ink_light"],
                bold=True,
                line_spacing=1.1,
                letter_spacing_pt=-0.3,
            )
        if caption:
            _add_text(slide, Inches(0.95), Inches(6.68), Inches(10.2), Inches(0.42), caption, theme["font_body"], 14, theme["muted_light"])
    else:
        _set_bg(slide, theme["bg_dark"])
        if has_text:
            _add_accent_bar(slide, Inches(1.2), Inches(2.5), Inches(1.0), theme["accent"])
        if headline:
            _add_text(
                slide,
                Inches(1.2),
                Inches(2.8),
                Inches(10.4),
                Inches(2.3),
                headline,
                theme["font_display"],
                42,
                theme["ink_light"],
                bold=True,
                line_spacing=1.12,
                letter_spacing_pt=-0.35,
                accent_hex=theme.get("kicker_on_dark", theme["accent"]),
            )
        if caption:
            _add_text(slide, Inches(1.2), Inches(5.35), Inches(9.8), Inches(0.65), caption, theme["font_body"], 17, theme["muted_light"])

    _add_notes(slide, s.get("speaker_notes"))


def _render_big_stat(prs, s: dict[str, Any], theme: dict[str, str], _tmp_dir: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    dark = bool(s.get("dark", False))
    _set_bg(slide, theme["bg_dark"] if dark else theme["bg"])
    ink = theme["ink_light"] if dark else theme["ink"]
    muted = theme["muted_light"] if dark else theme["muted"]

    if s.get("kicker"):
        _add_kicker(slide, Inches(1.0), Inches(1.0), Inches(10.0), s["kicker"], theme, on_dark=dark)

    # Split numeric figure (128pt bold) from unit (50pt regular) for agency-grade typographic hierarchy
    num_part, unit_part = _split_stat_and_unit(str(s.get("stat", "")))
    tb = slide.shapes.add_textbox(Inches(0.95), Inches(1.55), Inches(11.4), Inches(2.4))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.line_spacing = 1.0

    r_num = p.add_run()
    r_num.text = num_part
    r_num.font.name = theme["font_display"]
    r_num.font.size = Pt(128)
    r_num.font.bold = True
    r_num.font.color.rgb = _rgb(theme["accent"])
    _set_run_tracking(r_num, -1.2)

    if unit_part:
        r_unit = p.add_run()
        r_unit.text = unit_part
        r_unit.font.name = theme["font_body"]
        r_unit.font.size = Pt(50)
        r_unit.font.bold = False
        r_unit.font.color.rgb = _rgb(muted)
        _set_run_tracking(r_unit, -0.3)

    _add_accent_bar(slide, Inches(1.0), Inches(4.32), Inches(1.0), theme["accent"])
    _add_text(
        slide,
        Inches(1.0),
        Inches(4.62),
        Inches(9.8),
        Inches(1.65),
        s.get("headline", ""),
        theme["font_display"],
        28,
        ink,
        bold=False,
        line_spacing=1.24,
        letter_spacing_pt=-0.15,
        accent_hex=theme["accent"],
    )
    _add_source_footer(slide, s.get("source"), theme, dark=dark)
    _add_notes(slide, s.get("speaker_notes"))


def _render_before_after(prs, s: dict[str, Any], theme: dict[str, str], _tmp_dir: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, theme["bg"])

    _add_text(
        slide,
        Inches(0.85),
        Inches(0.62),
        Inches(10.8),
        Inches(1.0),
        s.get("headline", ""),
        theme["font_display"],
        31,
        theme["ink"],
        bold=True,
        line_spacing=1.08,
        letter_spacing_pt=-0.3,
        accent_hex=theme["accent"],
    )

    # Left panel: Before (muted editorial paper)
    _add_rect(slide, Inches(0.85), Inches(1.88), Inches(5.55), Inches(4.78), theme["surface"])
    _add_kicker(slide, Inches(1.25), Inches(2.22), Inches(4.6), s.get("before_label", "Before"), theme, on_dark=False)
    if s.get("before_stat"):
        _add_text(slide, Inches(1.25), Inches(2.7), Inches(4.6), Inches(1.1), s["before_stat"], theme["font_display"], 58, theme["muted"], bold=True, letter_spacing_pt=-0.8)
    if s.get("before_headline"):
        y_bh = Inches(3.85) if s.get("before_stat") else Inches(2.72)
        _add_text(slide, Inches(1.25), y_bh, Inches(4.7), Inches(1.05), s["before_headline"], theme["font_display"], 23, theme["muted"], bold=True, line_spacing=1.15)
    b_pts = s.get("before_points", [])[:3]
    if b_pts:
        y_bp = Inches(4.95) if s.get("before_stat") else Inches(3.98)
        _add_text(slide, Inches(1.25), y_bp, Inches(4.7), Inches(2.3), "\n\n".join(b_pts), theme["font_body"], 15, theme["muted"], line_spacing=1.28)

    # Right panel: After (high-contrast dark card)
    _add_rect(slide, Inches(6.9), Inches(1.88), Inches(5.55), Inches(4.78), theme["bg_dark"])
    _add_accent_bar(slide, Inches(7.3), Inches(2.15), Inches(0.75), theme["accent"])
    _add_kicker(slide, Inches(7.3), Inches(2.32), Inches(4.6), s.get("after_label", "After"), theme, on_dark=True)
    if s.get("after_stat"):
        _add_text(slide, Inches(7.3), Inches(2.75), Inches(4.6), Inches(1.1), s["after_stat"], theme["font_display"], 58, theme["accent"], bold=True, letter_spacing_pt=-0.8)
    if s.get("after_headline"):
        y_ah = Inches(3.88) if s.get("after_stat") else Inches(2.8)
        _add_text(slide, Inches(7.3), y_ah, Inches(4.7), Inches(1.05), s["after_headline"], theme["font_display"], 23, theme["ink_light"], bold=True, line_spacing=1.15)
    a_pts = s.get("after_points", [])[:3]
    if a_pts:
        y_ap = Inches(4.98) if s.get("after_stat") else Inches(4.02)
        _add_text(slide, Inches(7.3), y_ap, Inches(4.7), Inches(2.3), "\n\n".join(a_pts), theme["font_body"], 15, theme["ink_light"], line_spacing=1.28)

    _add_source_footer(slide, s.get("source"), theme, dark=False)
    _add_notes(slide, s.get("speaker_notes"))


def _render_editorial_quote(prs, s: dict[str, Any], theme: dict[str, str], _tmp_dir: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    dark = bool(s.get("dark", True))
    _set_bg(slide, theme["bg_dark"] if dark else theme["bg"])
    ink = theme["ink_light"] if dark else theme["ink"]
    muted = theme["muted_light"] if dark else theme["muted"]

    _add_text(slide, Inches(1.0), Inches(0.85), Inches(1.2), Inches(1.4), "\u201C", theme["font_display"], 130, theme["accent"], bold=True)

    quote_text = s.get("quote", s.get("headline", "")).strip()
    if not quote_text.startswith("\u201C") and not quote_text.startswith('"'):
        quote_text = f"\u201C{quote_text}\u201D"

    _add_text(
        slide,
        Inches(1.25),
        Inches(2.15),
        Inches(10.2),
        Inches(3.2),
        quote_text,
        theme["font_display"],
        33,
        ink,
        italic=True,
        line_spacing=1.32,
        letter_spacing_pt=-0.15,
    )
    if s.get("attribution"):
        _add_accent_bar(slide, Inches(1.25), Inches(5.62), Inches(0.65), theme["accent"])
        _add_text(slide, Inches(1.25), Inches(5.82), Inches(9.5), Inches(0.55), s["attribution"], theme["font_body"], 15, muted)

    _add_notes(slide, s.get("speaker_notes"))


def _render_tufte_chart(prs, s: dict[str, Any], theme: dict[str, str], tmp_dir: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, theme["bg"])

    if s.get("kicker"):
        _add_kicker(slide, Inches(0.85), Inches(0.45), Inches(10.5), s["kicker"], theme, on_dark=False)
    _add_text(
        slide,
        Inches(0.85),
        Inches(0.82),
        Inches(10.6),
        Inches(0.95),
        s.get("headline", ""),
        theme["font_display"],
        28,
        theme["ink"],
        bold=True,
        line_spacing=1.08,
        letter_spacing_pt=-0.25,
        accent_hex=theme["accent"],
    )

    chart_type = s.get("chart_type", "line")
    chart_spec = s["chart"]
    editable = bool(s.get("editable", False))

    if editable and chart_type in ("line", "hbar"):
        _add_native_tufte_chart(slide, chart_type, chart_spec, theme)
    else:
        chart_path = os.path.join(tmp_dir, f"chart_{abs(hash(json.dumps(chart_spec, sort_keys=True)))}.png")
        render_chart(chart_type, chart_spec, chart_path, palette=theme)
        slide.shapes.add_picture(chart_path, Inches(0.85), Inches(1.9), width=Inches(11.6), height=Inches(4.85))

    _add_source_footer(slide, s.get("source"), theme, dark=False)
    _add_notes(slide, s.get("speaker_notes"))


def _add_native_tufte_chart(slide, chart_type: str, spec: dict[str, Any], theme: dict[str, str]) -> None:
    """Create a clean, data-editable native PowerPoint chart adhering to Tufte rules."""
    cdata = CategoryChartData()
    if chart_type == "hbar":
        items = list(spec["items"])
        if spec.get("sort", True):
            items.sort(key=lambda d: float(d["value"]))
        cdata.categories = [d["label"] for d in items]
        cdata.add_series("Value", [float(d["value"]) for d in items])
        chart_shape = slide.shapes.add_chart(
            XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.85), Inches(1.95), Inches(11.4), Inches(4.7), cdata
        )
        chart = chart_shape.chart
        chart.has_legend = False
        chart.has_title = False
        plot = chart.plots[0]
        plot.has_data_labels = True
        plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        plot.data_labels.font.name = theme["font_body"]
        plot.data_labels.font.size = Pt(12)
        plot.data_labels.font.color.rgb = _rgb(theme["ink"])
        series = plot.series[0]
        for idx, item in enumerate(items):
            pt = series.points[idx]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = _rgb(theme["accent"] if item.get("highlight") else theme["context"])
        chart.value_axis.visible = False
        chart.value_axis.has_major_gridlines = False
        chart.category_axis.has_major_gridlines = False
        chart.category_axis.tick_labels.font.name = theme["font_body"]
        chart.category_axis.tick_labels.font.size = Pt(12)
        chart.category_axis.tick_labels.font.color.rgb = _rgb(theme["ink"])
    else:  # line
        cdata.categories = spec["x"]
        for ser in spec["series"]:
            cdata.add_series(ser["name"], [float(v) for v in ser["values"]])
        chart_shape = slide.shapes.add_chart(
            XL_CHART_TYPE.LINE_MARKERS, Inches(0.85), Inches(1.95), Inches(11.4), Inches(4.7), cdata
        )
        chart = chart_shape.chart
        chart.has_legend = True
        chart.has_title = False
        plot = chart.plots[0]
        for ser_obj, ser_spec in zip(plot.series, spec["series"]):
            is_hero = bool(ser_spec.get("highlight", False))
            ser_obj.format.line.color.rgb = _rgb(theme["accent"] if is_hero else theme["context"])
            ser_obj.format.line.width = Pt(3.0 if is_hero else 1.5)
        chart.value_axis.has_major_gridlines = False
        chart.category_axis.has_major_gridlines = False
        chart.value_axis.tick_labels.font.name = theme["font_body"]
        chart.value_axis.tick_labels.font.size = Pt(11)
        chart.category_axis.tick_labels.font.name = theme["font_body"]
        chart.category_axis.tick_labels.font.size = Pt(11)


def _render_small_multiples(prs, s: dict[str, Any], theme: dict[str, str], tmp_dir: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, theme["bg"])

    if s.get("kicker"):
        _add_kicker(slide, Inches(0.85), Inches(0.45), Inches(10.5), s["kicker"], theme, on_dark=False)
    _add_text(
        slide,
        Inches(0.85),
        Inches(0.82),
        Inches(10.6),
        Inches(0.95),
        s.get("headline", ""),
        theme["font_display"],
        28,
        theme["ink"],
        bold=True,
        line_spacing=1.08,
        letter_spacing_pt=-0.25,
        accent_hex=theme["accent"],
    )

    chart_spec = s["chart"]
    chart_path = os.path.join(tmp_dir, f"sm_{abs(hash(json.dumps(chart_spec, sort_keys=True)))}.png")
    render_chart("small_multiples", chart_spec, chart_path, palette=theme)

    slide.shapes.add_picture(chart_path, Inches(0.85), Inches(1.92), width=Inches(11.6), height=Inches(4.8))
    _add_source_footer(slide, s.get("source"), theme, dark=False)
    _add_notes(slide, s.get("speaker_notes"))


def _render_sparkline_metrics(prs, s: dict[str, Any], theme: dict[str, str], tmp_dir: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, theme["bg"])

    if s.get("kicker"):
        _add_kicker(slide, Inches(0.85), Inches(0.5), Inches(10.5), s["kicker"], theme, on_dark=False)
    _add_text(
        slide,
        Inches(0.85),
        Inches(0.88),
        Inches(10.6),
        Inches(0.95),
        s.get("headline", ""),
        theme["font_display"],
        29,
        theme["ink"],
        bold=True,
        line_spacing=1.08,
        letter_spacing_pt=-0.25,
    )

    metrics = s.get("metrics", [])[:4]
    row_h = Inches(1.12)
    start_y = Inches(2.15)

    for idx, m in enumerate(metrics):
        y = start_y + row_h * idx
        is_hero = bool(m.get("highlight", False))
        if idx > 0:
            _add_rect(slide, Inches(0.85), y - Inches(0.1), Inches(11.6), Inches(0.015), theme["grid"])

        _add_text(slide, Inches(0.85), y + Inches(0.2), Inches(3.8), Inches(0.65), m["label"], theme["font_body"], 17, theme["ink"] if is_hero else theme["muted"], bold=is_hero)
        _add_text(slide, Inches(4.7), y + Inches(0.06), Inches(2.3), Inches(0.85), str(m["value"]), theme["font_display"], 34, theme["accent"] if is_hero else theme["ink"], bold=True, align=PP_ALIGN.RIGHT, letter_spacing_pt=-0.4)

        if m.get("values"):
            sp_path = os.path.join(tmp_dir, f"sp_{idx}_{abs(hash(tuple(m['values'])))}.png")
            render_sparkline(m["values"], sp_path, palette=theme, highlight=is_hero)
            slide.shapes.add_picture(sp_path, Inches(7.35), y + Inches(0.1), width=Inches(3.2), height=Inches(0.8))

        if m.get("delta"):
            _add_text(slide, Inches(10.75), y + Inches(0.22), Inches(1.7), Inches(0.55), m["delta"], theme["font_body"], 15, theme["accent"] if is_hero else theme["muted"], bold=is_hero, align=PP_ALIGN.RIGHT)

    _add_source_footer(slide, s.get("source"), theme, dark=False)
    _add_notes(slide, s.get("speaker_notes"))


def _render_split_story(prs, s: dict[str, Any], theme: dict[str, str], tmp_dir: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, theme["bg"])

    svg_src = s.get("svg")
    img_path = s.get("image")
    if is_svg_source(svg_src) or is_svg_source(img_path):
        src = svg_src if is_svg_source(svg_src) else img_path
        _add_rect(slide, Inches(0.65), Inches(0.65), Inches(6.2), Inches(5.85), theme["surface"])
        add_svg_to_slide(slide, src, Inches(0.95), Inches(0.95), Inches(5.6), Inches(5.25), theme, tmp_dir, target_px_width=1400)
    elif img_path and os.path.exists(img_path):
        cropped = _prepare_cropped_image(img_path, 6.2, 5.85, tmp_dir)
        slide.shapes.add_picture(cropped, Inches(0.65), Inches(0.65), width=Inches(6.2), height=Inches(5.85))
    else:
        _add_rect(slide, Inches(0.65), Inches(0.65), Inches(6.2), Inches(5.85), theme["bg_dark"])
        if s.get("visual_stat"):
            _add_text(slide, Inches(1.05), Inches(2.2), Inches(5.4), Inches(1.8), s["visual_stat"], theme["font_display"], 84, theme["accent"], bold=True, letter_spacing_pt=-0.8)
        if s.get("visual_phrase"):
            _add_text(slide, Inches(1.05), Inches(4.15), Inches(5.4), Inches(1.5), s["visual_phrase"], theme["font_display"], 24, theme["ink_light"], italic=True, line_spacing=1.25)

    if s.get("caption"):
        _add_text(slide, Inches(0.65), Inches(6.62), Inches(6.2), Inches(0.45), s["caption"], theme["font_body"], 11, theme["muted"], italic=True)

    if s.get("kicker"):
        _add_kicker(slide, Inches(7.45), Inches(1.0), Inches(5.2), s["kicker"], theme, on_dark=False)
    _add_text(
        slide,
        Inches(7.45),
        Inches(1.42),
        Inches(5.2),
        Inches(1.75),
        s.get("headline", ""),
        theme["font_display"],
        29,
        theme["ink"],
        bold=True,
        line_spacing=1.1,
        letter_spacing_pt=-0.25,
        accent_hex=theme["accent"],
    )
    _add_accent_bar(slide, Inches(7.45), Inches(3.32), Inches(0.8), theme["accent"])

    pts = s.get("points", [])[:3]
    if pts:
        _add_text(slide, Inches(7.45), Inches(3.68), Inches(5.1), Inches(2.9), "\n\n".join(pts), theme["font_body"], 16, theme["muted"], line_spacing=1.32)

    _add_notes(slide, s.get("speaker_notes"))


def _render_closing_cta(prs, s: dict[str, Any], theme: dict[str, str], _tmp_dir: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    dark = bool(s.get("dark", True))
    _set_bg(slide, theme["bg_dark"] if dark else theme["bg"])
    ink = theme["ink_light"] if dark else theme["ink"]
    muted = theme["muted_light"] if dark else theme["muted"]

    _add_accent_bar(slide, Inches(5.95), Inches(2.1), Inches(1.4), theme["accent"])
    _add_text(
        slide,
        Inches(1.4),
        Inches(2.48),
        Inches(10.5),
        Inches(2.15),
        s.get("headline", ""),
        theme["font_display"],
        44,
        ink,
        bold=True,
        align=PP_ALIGN.CENTER,
        line_spacing=1.08,
        letter_spacing_pt=-0.4,
    )
    if s.get("cta"):
        _add_text(
            slide,
            Inches(1.8),
            Inches(4.92),
            Inches(9.7),
            Inches(0.85),
            s["cta"],
            theme["font_body"],
            19,
            theme.get("kicker_on_dark", theme["accent"]) if dark else theme["accent"],
            bold=True,
            align=PP_ALIGN.CENTER,
        )
    if s.get("caption"):
        _add_text(
            slide,
            Inches(1.8),
            Inches(6.22),
            Inches(9.7),
            Inches(0.45),
            s["caption"],
            theme["font_body"],
            13,
            muted,
            align=PP_ALIGN.CENTER,
        )
    _add_notes(slide, s.get("speaker_notes"))


def _render_process_flow(prs, s: dict[str, Any], theme: dict[str, str], _tmp_dir: str) -> None:
    """Clean 3-4 step horizontal process diagram (numbered circles + hairline connector, zero box clutter)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, theme["bg"])

    if s.get("kicker"):
        _add_kicker(slide, Inches(0.85), Inches(0.5), Inches(10.5), s["kicker"], theme, on_dark=False)
    _add_text(
        slide,
        Inches(0.85),
        Inches(0.88),
        Inches(10.6),
        Inches(1.0),
        s.get("headline", ""),
        theme["font_display"],
        30,
        theme["ink"],
        bold=True,
        line_spacing=1.08,
        letter_spacing_pt=-0.25,
        accent_hex=theme["accent"],
    )

    steps = s.get("steps", [])[:4]
    n = max(len(steps), 1)
    total_w = 11.6
    gap = 0.45
    col_w = (total_w - gap * (n - 1)) / n
    start_x = 0.85
    circle_y = 2.75
    circle_d = 0.68

    # Connecting hairline across centers
    if n > 1:
        line_x0 = start_x + circle_d / 2
        line_x1 = start_x + (n - 1) * (col_w + gap) + circle_d / 2
        _add_rect(slide, Inches(line_x0), Inches(circle_y + circle_d / 2 - 0.012), Inches(line_x1 - line_x0), Inches(0.024), theme["grid"])

    for idx, step in enumerate(steps):
        x = start_x + idx * (col_w + gap)
        is_hero = bool(step.get("highlight", False))
        badge = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(circle_y), Inches(circle_d), Inches(circle_d))
        badge.fill.solid()
        badge.fill.fore_color.rgb = _rgb(theme["accent"] if is_hero else theme["bg_dark"])
        badge.line.fill.background()

        _add_text(
            slide,
            Inches(x),
            Inches(circle_y + 0.14),
            Inches(circle_d),
            Inches(0.42),
            f"{idx + 1:02d}",
            theme["font_body"],
            15,
            theme["ink_light"],
            bold=True,
            align=PP_ALIGN.CENTER,
        )
        _add_text(
            slide,
            Inches(x),
            Inches(circle_y + 0.95),
            Inches(col_w),
            Inches(0.85),
            step.get("title", ""),
            theme["font_display"],
            20,
            theme["accent"] if is_hero else theme["ink"],
            bold=True,
            line_spacing=1.12,
        )
        if step.get("detail"):
            _add_text(
                slide,
                Inches(x),
                Inches(circle_y + 1.85),
                Inches(col_w),
                Inches(1.6),
                step["detail"],
                theme["font_body"],
                14,
                theme["muted"],
                line_spacing=1.3,
            )

    _add_source_footer(slide, s.get("source"), theme, dark=False)
    _add_notes(slide, s.get("speaker_notes"))


def _render_timeline(prs, s: dict[str, Any], theme: dict[str, str], _tmp_dir: str) -> None:
    """Minimal editorial horizontal milestone timeline (3-5 milestones, highlighted inflection node)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, theme["bg"])

    if s.get("kicker"):
        _add_kicker(slide, Inches(0.85), Inches(0.5), Inches(10.5), s["kicker"], theme, on_dark=False)
    _add_text(
        slide,
        Inches(0.85),
        Inches(0.88),
        Inches(10.6),
        Inches(1.0),
        s.get("headline", ""),
        theme["font_display"],
        30,
        theme["ink"],
        bold=True,
        line_spacing=1.08,
        letter_spacing_pt=-0.25,
        accent_hex=theme["accent"],
    )

    milestones = s.get("milestones", [])[:5]
    n = max(len(milestones), 1)
    start_x = 0.95
    span_w = 11.2
    step_x = span_w / max(n - 1, 1) if n > 1 else 0
    spine_y = 3.75

    # Horizontal spine
    _add_rect(slide, Inches(start_x), Inches(spine_y), Inches(span_w if n > 1 else 4.0), Inches(0.03), theme["context"])

    col_w = min(2.4, (span_w / n) + 0.25)
    for idx, m in enumerate(milestones):
        cx = start_x + idx * step_x
        is_hero = bool(m.get("highlight", False))
        d = 0.28 if is_hero else 0.18
        node = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - d / 2), Inches(spine_y - d / 2 + 0.015), Inches(d), Inches(d))
        node.fill.solid()
        node.fill.fore_color.rgb = _rgb(theme["accent"] if is_hero else theme["ink"])
        node.line.fill.background()

        # Compute aligned column x inside safe margins for both date and milestone labels
        align = PP_ALIGN.CENTER if (0 < idx < n - 1) else (PP_ALIGN.LEFT if idx == 0 else PP_ALIGN.RIGHT)
        box_x = max(0.85, min(12.25 - col_w, cx - col_w / 2)) if 0 < idx < n - 1 else (0.85 if idx == 0 else 12.25 - col_w)

        # Date above spine
        _add_text(
            slide,
            Inches(box_x),
            Inches(spine_y - 0.85),
            Inches(col_w),
            Inches(0.45),
            m.get("date", ""),
            theme["font_body"],
            14,
            theme["accent"] if is_hero else theme["muted"],
            bold=True,
            align=align,
        )
        # Milestone title & micro-caption below spine
        _add_text(
            slide,
            Inches(box_x),
            Inches(spine_y + 0.42),
            Inches(col_w),
            Inches(0.85),
            m.get("title", ""),
            theme["font_display"],
            18,
            theme["accent"] if is_hero else theme["ink"],
            bold=True,
            align=align,
            line_spacing=1.12,
        )
        if m.get("detail"):
            _add_text(
                slide,
                Inches(box_x),
                Inches(spine_y + 1.25),
                Inches(col_w),
                Inches(1.1),
                m["detail"],
                theme["font_body"],
                13,
                theme["muted"],
                align=align,
                line_spacing=1.28,
            )

    _add_source_footer(slide, s.get("source"), theme, dark=False)
    _add_notes(slide, s.get("speaker_notes"))


def _render_tufte_table(prs, s: dict[str, Any], theme: dict[str, str], _tmp_dir: str) -> None:
    """Tufte-styled minimal table: zero vertical borders, zero zebra stripes, hairline rules only."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_bg(slide, theme["bg"])

    if s.get("kicker"):
        _add_kicker(slide, Inches(0.85), Inches(0.48), Inches(10.5), s["kicker"], theme, on_dark=False)
    _add_text(
        slide,
        Inches(0.85),
        Inches(0.85),
        Inches(10.6),
        Inches(0.95),
        s.get("headline", ""),
        theme["font_display"],
        29,
        theme["ink"],
        bold=True,
        line_spacing=1.08,
        letter_spacing_pt=-0.25,
        accent_hex=theme["accent"],
    )

    headers = s.get("headers", [])
    rows = s.get("rows", [])[:6]
    highlight_row = s.get("highlight_row")  # 0-based index
    n_cols = max(len(headers), 1)

    left_x = 0.85
    table_w = 11.6
    # First column wider (34%), remaining columns equal
    first_w = table_w * 0.34 if n_cols > 1 else table_w
    other_w = (table_w - first_w) / max(n_cols - 1, 1) if n_cols > 1 else 0
    col_widths = [first_w] + [other_w] * (n_cols - 1)

    header_y = 2.08
    # Column headers
    cx = left_x
    for ci, htext in enumerate(headers):
        _add_text(
            slide,
            Inches(cx),
            Inches(header_y),
            Inches(col_widths[ci] - 0.12),
            Inches(0.4),
            str(htext).upper(),
            theme["font_body"],
            11,
            theme["muted"],
            bold=True,
            align=PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.RIGHT,
            letter_spacing_pt=1.0,
        )
        cx += col_widths[ci]

    # Strong header bottom rule (Tufte booktabs convention)
    _add_rect(slide, Inches(left_x), Inches(header_y + 0.45), Inches(table_w), Inches(0.025), theme["ink"])

    row_h = min(0.76, 3.85 / max(len(rows), 1))
    cur_y = header_y + 0.56
    for ri, rvals in enumerate(rows):
        is_hero = (highlight_row is not None and ri == int(highlight_row))
        if is_hero:
            _add_rect(slide, Inches(left_x), Inches(cur_y - 0.06), Inches(table_w), Inches(row_h - 0.04), theme["surface"])
        cx = left_x
        for ci, val in enumerate(rvals[:n_cols]):
            _add_text(
                slide,
                Inches(cx),
                Inches(cur_y + 0.08),
                Inches(col_widths[ci] - 0.12),
                Inches(row_h - 0.16),
                str(val),
                theme["font_body"],
                16,
                theme["accent"] if is_hero else (theme["ink"] if ci == 0 else theme["muted"]),
                bold=is_hero or (ci == 0),
                align=PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.RIGHT,
            )
            cx += col_widths[ci]
        # Whisper-thin horizontal hairline
        _add_rect(slide, Inches(left_x), Inches(cur_y + row_h - 0.08), Inches(table_w), Inches(0.012), theme["grid"])
        cur_y += row_h

    _add_source_footer(slide, s.get("source"), theme, dark=False)
    _add_notes(slide, s.get("speaker_notes"))


def _render_visual_diagram(prs, s: dict[str, Any], theme: dict[str, str], tmp_dir: str) -> None:
    """Editorial non-chart conceptual diagram slide powered by theme-aware SVG + native svgBlip."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    dark = bool(s.get("dark", False))
    _set_bg(slide, theme["bg_dark"] if dark else theme["bg"])
    ink = theme["ink_light"] if dark else theme["ink"]
    muted = theme["muted_light"] if dark else theme["muted"]

    if s.get("kicker"):
        _add_kicker(slide, Inches(0.85), Inches(0.45), Inches(10.5), s["kicker"], theme, on_dark=dark)
    _add_text(
        slide,
        Inches(0.85),
        Inches(0.82),
        Inches(10.6),
        Inches(0.95),
        s.get("headline", ""),
        theme["font_display"],
        29,
        ink,
        bold=True,
        line_spacing=1.08,
        letter_spacing_pt=-0.25,
        accent_hex=theme.get("kicker_on_dark", theme["accent"]) if dark else theme["accent"],
    )

    svg_src = s.get("svg") or s.get("image")
    if svg_src and is_svg_source(svg_src):
        add_svg_to_slide(
            slide,
            svg_src,
            Inches(0.85),
            Inches(1.88),
            Inches(11.6),
            Inches(4.55),
            theme,
            tmp_dir,
            target_px_width=2000,
        )

    if s.get("caption"):
        _add_text(slide, Inches(0.85), Inches(6.52), Inches(11.6), Inches(0.35), s["caption"], theme["font_body"], 13, muted, italic=True)
    _add_source_footer(slide, s.get("source"), theme, dark=dark)
    _add_notes(slide, s.get("speaker_notes"))


RENDERERS = {
    "hero_cover": _render_hero_cover,
    "emotional_moment": _render_emotional_moment,
    "big_stat": _render_big_stat,
    "before_after": _render_before_after,
    "editorial_quote": _render_editorial_quote,
    "tufte_chart": _render_tufte_chart,
    "small_multiples": _render_small_multiples,
    "sparkline_metrics": _render_sparkline_metrics,
    "split_story": _render_split_story,
    "process_flow": _render_process_flow,
    "timeline": _render_timeline,
    "tufte_table": _render_tufte_table,
    "visual_diagram": _render_visual_diagram,
    "closing_cta": _render_closing_cta,
}


def build_presentation(spec: dict[str, Any], output_path: str | Path) -> dict[str, Any]:
    """Build a visual storytelling PPTX from spec and return metadata + lint warnings."""
    template_path = spec.get("template_path")
    theme_name = spec.get("theme", "editorial_warm")

    if template_path:
        extracted = extract_theme_from_pptx(template_path)
        theme = dict(extracted["theme"])
        theme_name = f"template:{Path(template_path).name}"
    else:
        if theme_name not in THEMES:
            raise ValueError(f"Unknown theme '{theme_name}'. Choose from: {list(THEMES.keys())}")
        theme = dict(THEMES[theme_name])

    if isinstance(spec.get("theme_overrides"), dict):
        theme.update(spec["theme_overrides"])

    warnings = _lint_spec(spec)

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    with tempfile.TemporaryDirectory(prefix="visual_pptx_") as tmp_dir:
        for idx, slide_spec in enumerate(spec.get("slides", []), start=1):
            stype = slide_spec.get("type", "").strip()
            if stype not in RENDERERS:
                raise ValueError(
                    f"Slide {idx}: unknown type '{stype}'. Supported archetypes: {list(RENDERERS.keys())}"
                )
            RENDERERS[stype](prs, slide_spec, theme, tmp_dir)

        out = str(output_path)
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        prs.save(out)

    return {
        "output_path": os.path.abspath(str(output_path)),
        "slide_count": len(prs.slides),
        "theme": theme_name,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build an Ogilvy + Tufte visual storytelling PPTX.")
    parser.add_argument("--spec", required=True, help="Path to JSON deck specification")
    parser.add_argument("--output", required=True, help="Output .pptx file path")
    args = parser.parse_args()

    with open(args.spec, "r", encoding="utf-8") as f:
        spec = json.load(f)

    result = build_presentation(spec, args.output)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
