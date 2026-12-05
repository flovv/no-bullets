#!/usr/bin/env python3
"""
Theme-aware SVG engine for visual-storytelling-pptx.

Supports both .svg file paths and inline <svg>...</svg> markup:
- Substitutes theme color tokens ({{accent}}, {{ink}}, {{muted}}, {{bg}}, etc.)
- Rasterizes crisp 300-DPI transparent PNG fallbacks via CairoSVG
- Embeds native OOXML asvg:svgBlip vector parts alongside the PNG fallback so
  PowerPoint 2019+/365 preserves infinite vector sharpness and "Convert to Shape"
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any

import cairosvg
from lxml import etree
from PIL import Image
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.util import Emu


SVG_EXT_URI = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
ASVG_NS = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def is_svg_source(value: str | None) -> bool:
    """Return True if value is inline <svg...> markup or a path ending in .svg."""
    if not value or not isinstance(value, str):
        return False
    s = value.strip()
    return s.startswith("<svg") or s.startswith("<?xml") or s.lower().endswith(".svg")


def load_and_theme_svg(svg_source: str, theme: dict[str, str] | None = None) -> bytes:
    """Load SVG text from a file path or inline markup and substitute {{token}} placeholders."""
    s = svg_source.strip()
    if s.startswith("<svg") or s.startswith("<?xml"):
        svg_text = s
    else:
        svg_text = Path(s).read_text(encoding="utf-8")

    if theme:
        for key, val in theme.items():
            if isinstance(val, str):
                svg_text = svg_text.replace("{{" + key + "}}", val)

    return svg_text.encode("utf-8")


def render_svg_to_png(
    svg_source: str,
    out_path: str | Path,
    theme: dict[str, str] | None = None,
    scale: float = 3.0,
    output_width: int | None = None,
) -> tuple[str, bytes]:
    """Rasterize themed SVG to a crisp high-DPI transparent PNG. Returns (png_path, themed_svg_bytes)."""
    svg_bytes = load_and_theme_svg(svg_source, theme=theme)
    out = str(out_path)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    kwargs: dict[str, Any] = {"bytestring": svg_bytes, "write_to": out}
    if output_width:
        kwargs["output_width"] = int(output_width)
    else:
        kwargs["scale"] = float(scale)
    cairosvg.svg2png(**kwargs)
    return out, svg_bytes


def _attach_svg_blip(slide, pic_shape, svg_bytes: bytes) -> None:
    """Attach a native OOXML asvg:svgBlip vector part to an existing picture shape."""
    package = slide.part.package
    digest = hashlib.sha1(svg_bytes).hexdigest()[:12]
    partname = PackURI(f"/ppt/media/vector_{digest}.svg")

    # Reuse existing part if identical SVG already embedded in package
    existing = next((p for p in package.iter_parts() if p.partname == partname), None)
    if existing is not None:
        svg_part = existing
    else:
        svg_part = Part(partname, "image/svg+xml", package, svg_bytes)

    r_id = slide.part.relate_to(svg_part, RT.IMAGE)

    blip = pic_shape._element.find(f".//{{{A_NS}}}blip")
    if blip is None:
        return
    ext_lst = blip.find(f"{{{A_NS}}}extLst")
    if ext_lst is None:
        ext_lst = etree.SubElement(blip, f"{{{A_NS}}}extLst")

    ext = etree.SubElement(ext_lst, f"{{{A_NS}}}ext", uri=SVG_EXT_URI)
    svg_blip = etree.SubElement(
        ext,
        f"{{{ASVG_NS}}}svgBlip",
        nsmap={"asvg": ASVG_NS, "r": R_NS},
    )
    svg_blip.set(f"{{{R_NS}}}embed", r_id)


def add_svg_to_slide(
    slide,
    svg_source: str,
    left: int,
    top: int,
    max_width: int,
    max_height: int,
    theme: dict[str, str] | None,
    tmp_dir: str,
    target_px_width: int = 1800,
):
    """Contain-fit and center an SVG inside (left, top, max_width, max_height) with native svgBlip + PNG fallback."""
    digest = hashlib.sha1(svg_source.encode("utf-8")).hexdigest()[:12]
    png_path = os.path.join(tmp_dir, f"svg_{digest}.png")
    png_path, svg_bytes = render_svg_to_png(
        svg_source,
        png_path,
        theme=theme,
        output_width=target_px_width,
    )

    with Image.open(png_path) as im:
        pw, ph = im.size
    aspect = pw / max(ph, 1)
    box_aspect = max_width / max(max_height, 1)

    if aspect >= box_aspect:
        final_w = int(max_width)
        final_h = int(round(max_width / aspect))
    else:
        final_h = int(max_height)
        final_w = int(round(max_height * aspect))

    final_left = int(left + (max_width - final_w) / 2)
    final_top = int(top + (max_height - final_h) / 2)

    pic = slide.shapes.add_picture(png_path, Emu(final_left), Emu(final_top), width=Emu(final_w), height=Emu(final_h))
    _attach_svg_blip(slide, pic, svg_bytes)
    return pic
