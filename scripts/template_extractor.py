#!/usr/bin/env python3
"""
Brand Theme Extractor for existing .pptx / .potx templates.

Parses OOXML theme parts (ppt/theme/theme1.xml) and slide masters to extract
a company's color palette (accent, dark/light backgrounds, ink) and font pairing
(major display font + minor body font) into a visual-storytelling-pptx theme dict.

Usage:
    python3 template_extractor.py --template brand.pptx
"""

from __future__ import annotations

import argparse
import json
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


A_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def _read_color_elem(parent: ET.Element | None) -> str | None:
    if parent is None:
        return None
    srgb = parent.find(f"{A_NS}srgbClr")
    if srgb is not None and srgb.get("val"):
        return "#" + srgb.get("val").upper()
    sys_clr = parent.find(f"{A_NS}sysClr")
    if sys_clr is not None and sys_clr.get("lastClr"):
        return "#" + sys_clr.get("lastClr").upper()
    return None


def _luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _mix_hex(c1: str, c2: str, t: float) -> str:
    h1, h2 = c1.lstrip("#"), c2.lstrip("#")
    r = int(int(h1[0:2], 16) * (1 - t) + int(h2[0:2], 16) * t)
    g = int(int(h1[2:4], 16) * (1 - t) + int(h2[2:4], 16) * t)
    b = int(int(h1[4:6], 16) * (1 - t) + int(h2[4:6], 16) * t)
    return f"#{r:02X}{g:02X}{b:02X}"


def extract_theme_from_pptx(template_path: str | Path) -> dict[str, Any]:
    """Extract a visual-storytelling-pptx theme dict from an existing .pptx/.potx file."""
    path = Path(template_path)
    if not path.exists():
        raise FileNotFoundError(f"Template not found: {path}")

    colors: dict[str, str] = {}
    font_display = "Georgia"
    font_body = "Helvetica Neue"

    with zipfile.ZipFile(path, "r") as zf:
        theme_files = sorted(n for n in zf.namelist() if n.startswith("ppt/theme/theme") and n.endswith(".xml"))
        if theme_files:
            root = ET.fromstring(zf.read(theme_files[0]))
            clr_scheme = root.find(f".//{A_NS}clrScheme")
            if clr_scheme is not None:
                for tag in ("dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3"):
                    val = _read_color_elem(clr_scheme.find(f"{A_NS}{tag}"))
                    if val:
                        colors[tag] = val

            font_scheme = root.find(f".//{A_NS}fontScheme")
            if font_scheme is not None:
                maj = font_scheme.find(f"{A_NS}majorFont/{A_NS}latin")
                min_f = font_scheme.find(f"{A_NS}minorFont/{A_NS}latin")
                if maj is not None and maj.get("typeface") and not maj.get("typeface").startswith("+"):
                    font_display = maj.get("typeface")
                if min_f is not None and min_f.get("typeface") and not min_f.get("typeface").startswith("+"):
                    font_body = min_f.get("typeface")

    # Map OOXML scheme cleanly to editorial storytelling theme tokens
    lt1 = colors.get("lt1", "#FAF9F6")
    dk1 = colors.get("dk1", "#16181D")
    dk2 = colors.get("dk2", dk1)
    accent = colors.get("accent1", "#C84B31")

    # Ensure bg is light editorial canvas and bg_dark is deep dark
    bg = lt1 if _luminance(lt1) > 0.7 else "#FAF9F6"
    bg_dark = dk2 if _luminance(dk2) < 0.25 else (dk1 if _luminance(dk1) < 0.25 else "#16181D")
    ink = dk1 if _luminance(dk1) < 0.3 else "#16181D"
    ink_light = lt1 if _luminance(lt1) > 0.8 else "#FAF9F6"

    theme = {
        "bg": bg,
        "bg_dark": bg_dark,
        "surface": _mix_hex(bg, ink, 0.05),
        "ink": ink,
        "ink_light": ink_light,
        "muted": _mix_hex(ink, bg, 0.42),
        "muted_light": _mix_hex(ink_light, bg_dark, 0.30),
        "context": _mix_hex(ink, bg, 0.72),
        "grid": _mix_hex(ink, bg, 0.88),
        "accent": accent,
        "kicker_on_dark": _mix_hex(accent, "#FFFFFF", 0.65),
        "font_display": font_display,
        "font_body": font_body,
    }

    return {
        "source_template": str(path.resolve()),
        "raw_scheme_colors": colors,
        "theme": theme,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract a brand theme from an existing PPTX/POTX template.")
    parser.add_argument("--template", required=True, help="Path to .pptx or .potx file")
    args = parser.parse_args()
    print(json.dumps(extract_theme_from_pptx(args.template), indent=2))


if __name__ == "__main__":
    main()
