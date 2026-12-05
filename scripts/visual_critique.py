#!/usr/bin/env python3
"""
EvoPresent-inspired Visual Render & Aesthetic Critique Engine for PPTX decks.

Renders each slide to PNG (using LibreOffice + pdftoppm if available, or a fast
pure-Python PIL layout renderer fallback) and computes quantitative visual
aesthetics & defect checks:
- Whitespace / Negative Space Ratio (target 35%–80%)
- Shape Overlap / Collision Detection (text-on-text or text-on-chart overlaps)
- Margin & Edge Bleed Hygiene
- Visual Clutter / Edge Density (inspired by memorability research, arXiv:1808.00607)
- Combined Ogilvy + Tufte + Visual Aesthetic Score (0–100) with concrete fix hints

Usage:
    python3 visual_critique.py --input deck.pptx --out-dir ./previews
"""

from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from audit_deck import audit_pptx


def _emu_to_px(emu: int, slide_emu: int, px_total: int) -> int:
    return int(round((emu / max(slide_emu, 1)) * px_total))


def _get_shape_rgb(shape, default=(240, 240, 240)) -> tuple[int, int, int]:
    try:
        rgb = shape.fill.fore_color.rgb
        return (rgb[0], rgb[1], rgb[2])
    except Exception:
        return default


def _get_slide_bg_rgb(slide, default=(250, 249, 246)) -> tuple[int, int, int]:
    try:
        rgb = slide.background.fill.fore_color.rgb
        return (rgb[0], rgb[1], rgb[2])
    except Exception:
        return default


def _render_via_libreoffice(pptx_path: Path, out_dir: Path) -> list[Path] | None:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    pdftoppm = shutil.which("pdftoppm")
    if not soffice or not pdftoppm:
        return None
    try:
        with tempfile.TemporaryDirectory(prefix="lo_pptx_") as tmp:
            subprocess.run(
                [soffice, "--headless", "--convert-to", "pdf", "--outdir", tmp, str(pptx_path)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=60,
            )
            pdf_path = Path(tmp) / f"{pptx_path.stem}.pdf"
            if not pdf_path.exists():
                return None
            out_dir.mkdir(parents=True, exist_ok=True)
            prefix = out_dir / "slide"
            subprocess.run(
                [pdftoppm, "-png", "-r", "150", str(pdf_path), str(prefix)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=60,
            )
            return sorted(out_dir.glob("slide-*.png"))
    except Exception:
        return None


def _load_pil_font(font_name: str | None, size_px: int, bold: bool = False, italic: bool = False):
    """Map PPTX font family + weight/style to installed Liberation Serif/Sans TTF."""
    name_l = (font_name or "").lower()
    is_serif = any(k in name_l for k in ("georgia", "serif", "garamond", "times", "charter", "playfair", "cambria", "lora"))
    family = "LiberationSerif" if is_serif else "LiberationSans"
    if bold and italic:
        style = "BoldItalic"
    elif bold:
        style = "Bold"
    elif italic:
        style = "Italic"
    else:
        style = "Regular"
    ttf = f"/usr/share/fonts/truetype/liberation/{family}-{style}.ttf"
    try:
        return ImageFont.truetype(ttf, max(10, min(size_px, 148)))
    except Exception:
        return ImageFont.load_default()


def _get_run_spc_px(run, px_per_pt: float) -> float:
    try:
        spc = run._r.rPr.get("spc") if run._r.rPr is not None else None
        if spc is not None:
            return (int(spc) / 100.0) * px_per_pt
    except Exception:
        pass
    return 0.0


def _draw_tracked_text(draw: ImageDraw.ImageDraw, x: float, y: float, text: str, font, fill, tracking_px: float) -> float:
    if abs(tracking_px) < 0.3:
        draw.text((x, y), text, fill=fill, font=font)
        bbox = draw.textbbox((0, 0), text, font=font)
        return float(bbox[2] - bbox[0])
    cx = x
    for ch in text:
        draw.text((cx, y), ch, fill=fill, font=font)
        bbox = draw.textbbox((0, 0), ch, font=font)
        cx += (bbox[2] - bbox[0]) + tracking_px
    return cx - x


def _measure_tracked(draw: ImageDraw.ImageDraw, text: str, font, tracking_px: float) -> float:
    if not text:
        return 0.0
    if abs(tracking_px) < 0.3:
        bbox = draw.textbbox((0, 0), text, font=font)
        return float(bbox[2] - bbox[0])
    total = 0.0
    for ch in text:
        bbox = draw.textbbox((0, 0), ch, font=font)
        total += (bbox[2] - bbox[0]) + tracking_px
    return max(0.0, total - tracking_px)


def _render_via_pil(prs: Presentation, out_dir: Path, width: int = 1280, height: int = 720) -> list[Path]:
    """Typography-faithful pure-Python slide preview renderer (Serif/Sans, Bold/Italic, tracking, alignment)."""
    from pptx.enum.text import PP_ALIGN

    out_dir.mkdir(parents=True, exist_ok=True)
    slide_w = int(prs.slide_width)
    slide_h = int(prs.slide_height)
    px_per_pt = width / (13.333 * 72.0)  # 1280px / 960pt = 1.333 px/pt
    paths: list[Path] = []

    for idx, slide in enumerate(prs.slides, start=1):
        bg_rgb = _get_slide_bg_rgb(slide)
        canvas = Image.new("RGB", (width, height), bg_rgb)
        draw = ImageDraw.Draw(canvas)

        for shape in slide.shapes:
            x0 = _emu_to_px(int(shape.left), slide_w, width)
            y0 = _emu_to_px(int(shape.top), slide_h, height)
            w = max(1, _emu_to_px(int(shape.width), slide_w, width))
            h = max(1, _emu_to_px(int(shape.height), slide_h, height))
            x1, y1 = x0 + w, y0 + h

            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    pic = Image.open(io.BytesIO(shape.image.blob)).convert("RGBA")
                    pic = pic.resize((w, h), Image.Resampling.LANCZOS)
                    canvas.paste(pic, (x0, y0), pic)
                except Exception:
                    draw.rectangle([x0, y0, x1, y1], fill=(200, 200, 200))
            elif shape.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
                fill_rgb = _get_shape_rgb(shape, default=bg_rgb)
                try:
                    from pptx.enum.shapes import MSO_SHAPE
                    is_oval = (shape.auto_shape_type == MSO_SHAPE.OVAL)
                except Exception:
                    is_oval = False
                if is_oval:
                    draw.ellipse([x0, y0, x1, y1], fill=fill_rgb)
                else:
                    draw.rectangle([x0, y0, x1, y1], fill=fill_rgb)

            if shape.has_text_frame and shape.text_frame.text.strip():
                cur_y = float(y0 + 3)
                default_rgb = (22, 24, 29) if sum(bg_rgb) > 380 else (245, 245, 244)
                for p in shape.text_frame.paragraphs:
                    if not p.text.strip():
                        cur_y += 14
                        continue
                    ls = float(p.line_spacing) if isinstance(p.line_spacing, (int, float)) else 1.15
                    align = p.alignment

                    # Tokenize paragraph runs into styled words for accurate multi-run wrapping
                    styled_words: list[tuple[str, Any, tuple[int, int, int], float, int]] = []
                    for r in p.runs:
                        if not r.text:
                            continue
                        pt = r.font.size.pt if r.font.size is not None else 16.0
                        size_px = int(round(pt * px_per_pt))
                        font = _load_pil_font(r.font.name, size_px, bold=bool(r.font.bold), italic=bool(r.font.italic))
                        try:
                            c = r.font.color.rgb
                            col = (c[0], c[1], c[2])
                        except Exception:
                            col = default_rgb
                        spc_px = _get_run_spc_px(r, px_per_pt)
                        # Preserve leading/trailing spaces on split runs (e.g., "4.2" + " hrs")
                        parts = r.text.split(" ")
                        for pi, part in enumerate(parts):
                            prefix = " " if pi > 0 else ""
                            token = prefix + part
                            if token:
                                styled_words.append((token, font, col, spc_px, size_px))

                    # Wrap styled words into lines fitting within box width
                    lines_out: list[list[tuple[str, Any, tuple[int, int, int], float, int]]] = []
                    cur_line: list[tuple[str, Any, tuple[int, int, int], float, int]] = []
                    cur_w = 0.0
                    max_w = max(w - 8, 40)
                    for item in styled_words:
                        tok, fnt, col, spc, spx = item
                        tok_draw = tok.lstrip(" ") if not cur_line else tok
                        tw = _measure_tracked(draw, tok_draw, fnt, spc)
                        if cur_line and (cur_w + tw) > max_w:
                            lines_out.append(cur_line)
                            tok_draw = tok.lstrip(" ")
                            tw = _measure_tracked(draw, tok_draw, fnt, spc)
                            cur_line = [(tok_draw, fnt, col, spc, spx)]
                            cur_w = tw
                        else:
                            cur_line.append((tok_draw, fnt, col, spc, spx))
                            cur_w += tw
                    if cur_line:
                        lines_out.append(cur_line)

                    for line_items in lines_out:
                        line_w = sum(_measure_tracked(draw, t, f, sp) for t, f, _, sp, _ in line_items)
                        max_spx = max(spx for _, _, _, _, spx in line_items)
                        if align == PP_ALIGN.CENTER:
                            lx = x0 + (w - line_w) / 2.0
                        elif align == PP_ALIGN.RIGHT:
                            lx = x1 - 4 - line_w
                        else:
                            lx = x0 + 4.0
                        for t, f, col, sp, spx in line_items:
                            # Align smaller unit text cleanly to baseline of giant stat numbers
                            y_offset = (max_spx - spx) * 0.72
                            adv = _draw_tracked_text(draw, lx, cur_y + y_offset, t, f, col, sp)
                            lx += adv
                        cur_y += max_spx * ls

        out_path = out_dir / f"slide-{idx:02d}.png"
        canvas.save(out_path, "PNG")
        paths.append(out_path)
    return paths


def _box_overlap_area(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> int:
    ix0 = max(a[0], b[0])
    iy0 = max(a[1], b[1])
    ix1 = min(a[2], b[2])
    iy1 = min(a[3], b[3])
    if ix1 <= ix0 or iy1 <= iy0:
        return 0
    return (ix1 - ix0) * (iy1 - iy0)


def _check_geometry(slide, slide_w: int, slide_h: int) -> tuple[list[str], int]:
    """Detect unintended text/chart collisions and tight edge margins."""
    issues: list[str] = []
    penalty = 0
    fg_boxes: list[tuple[str, tuple[int, int, int, int]]] = []

    margin_x = int(slide_w * 0.025)  # ~0.33"
    margin_y = int(slide_h * 0.035)  # ~0.26"

    for shape in slide.shapes:
        x0, y0 = int(shape.left), int(shape.top)
        w, h = int(shape.width), int(shape.height)
        x1, y1 = x0 + w, y0 + h
        area_ratio = (w * h) / max(slide_w * slide_h, 1)

        # Skip full-bleed backgrounds, panel cards, and thin accent bars/dividers
        is_full_bleed = area_ratio > 0.55
        is_thin_rule = (h / max(slide_h, 1)) < 0.015 or (w / max(slide_w, 1)) < 0.015
        is_panel_rect = shape.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE and not (shape.has_text_frame and shape.text_frame.text.strip())
        if is_full_bleed or is_thin_rule or is_panel_rect:
            continue

        label = "text" if shape.has_text_frame and shape.text_frame.text.strip() else "visual"
        fg_boxes.append((label, (x0, y0, x1, y1)))

        if label == "text":
            if x0 < margin_x or y0 < margin_y or x1 > (slide_w - margin_x) or y1 > (slide_h - margin_y):
                issues.append("Text element sits too close to slide edge (< 0.3\" safe margin).")
                penalty += 8

    # Pairwise overlap check on foreground text & chart boxes
    collisions = 0
    for i in range(len(fg_boxes)):
        for j in range(i + 1, len(fg_boxes)):
            l1, b1 = fg_boxes[i]
            l2, b2 = fg_boxes[j]
            ov = _box_overlap_area(b1, b2)
            if ov <= 0:
                continue
            min_area = min((b1[2] - b1[0]) * (b1[3] - b1[1]), (b2[2] - b2[0]) * (b2[3] - b2[1]))
            if min_area > 0 and (ov / min_area) > 0.18:
                collisions += 1

    if collisions > 0:
        issues.append(f"Detected {collisions} foreground element overlap(s) (text/visual collision).")
        penalty += min(25, collisions * 12)

    return issues, penalty


def _analyze_image_aesthetics(img_path: Path) -> dict[str, Any]:
    """Compute whitespace ratio and edge-density clutter from a rendered slide PNG."""
    img = Image.open(img_path).convert("RGB")
    arr = np.asarray(img, dtype=np.int16)

    # Match against any of the 4 corner canvas tones (handles split-tone / two-panel slides accurately)
    corners = np.array([arr[4, 4], arr[4, -5], arr[-5, 4], arr[-5, -5]])
    dists = [np.abs(arr - c).mean(axis=2) for c in corners]
    min_dist = np.minimum.reduce(dists)
    whitespace_ratio = float((min_dist < 14.0).mean())

    # Edge density as a proxy for visual clutter / feature congestion (arXiv:1808.00607)
    edges = img.convert("L").filter(ImageFilter.FIND_EDGES)
    edge_arr = np.asarray(edges, dtype=np.float32)
    edge_density = float((edge_arr > 28.0).mean())

    return {
        "whitespace_ratio": round(whitespace_ratio, 3),
        "edge_density": round(edge_density, 4),
    }


def _rel_luminance(rgb: tuple[float, float, float]) -> float:
    def _lin(c: float) -> float:
        v = c / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * _lin(rgb[0]) + 0.7152 * _lin(rgb[1]) + 0.0722 * _lin(rgb[2])


def _contrast_ratio(c1: tuple[float, float, float], c2: tuple[float, float, float]) -> float:
    l1, l2 = _rel_luminance(c1), _rel_luminance(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _check_text_contrast(slide, img_path: Path, slide_w: int, slide_h: int) -> tuple[list[str], int]:
    """Check WCAG contrast of every text box against the actual rendered pixels behind it."""
    issues: list[str] = []
    penalty = 0
    arr = np.asarray(Image.open(img_path).convert("RGB"), dtype=np.float32)
    h_px, w_px, _ = arr.shape

    for shape in slide.shapes:
        if not (shape.has_text_frame and shape.text_frame.text.strip()):
            continue
        first_run = next((r for p in shape.text_frame.paragraphs for r in p.runs if r.text.strip()), None)
        if first_run is None:
            continue
        try:
            c = first_run.font.color.rgb
            fg = (float(c[0]), float(c[1]), float(c[2]))
        except Exception:
            continue
        pt = first_run.font.size.pt if first_run.font.size is not None else 16.0
        x0 = max(0, min(w_px - 2, _emu_to_px(int(shape.left), slide_w, w_px)))
        y0 = max(0, min(h_px - 2, _emu_to_px(int(shape.top), slide_h, h_px)))
        x1 = max(x0 + 2, min(w_px, _emu_to_px(int(shape.left + shape.width), slide_w, w_px)))
        y1 = max(y0 + 2, min(h_px, _emu_to_px(int(shape.top + shape.height), slide_h, h_px)))

        patch = arr[y0:y1, x0:x1]
        if patch.size == 0:
            continue
        # Sample border pixels of the text box (pure background, unaffected by text glyphs)
        border = np.concatenate([patch[0, :], patch[-1, :], patch[:, 0], patch[:, -1]], axis=0)
        bg = tuple(float(v) for v in np.median(border, axis=0))
        ratio = _contrast_ratio(fg, bg)
        threshold = 3.0 if pt >= 24 else 4.0
        if ratio < threshold:
            snippet = shape.text_frame.text.strip().replace("\n", " ")[:32]
            issues.append(f"Low text contrast ({ratio:.1f}:1 < {threshold:.1f}:1) on '{snippet}'.")
            penalty += 10
    return issues, min(penalty, 25)


def critique_deck(pptx_path: str | Path, out_dir: str | Path | None = None) -> dict[str, Any]:
    """Run full Ogilvy/Tufte + EvoPresent-style visual aesthetic critique on a PPTX."""
    pptx_p = Path(pptx_path)
    structural = audit_pptx(pptx_p)
    prs = Presentation(str(pptx_p))
    slide_w, slide_h = int(prs.slide_width), int(prs.slide_height)

    save_dir = Path(out_dir) if out_dir else pptx_p.parent / f"{pptx_p.stem}_previews"
    rendered = _render_via_libreoffice(pptx_p, save_dir)
    renderer_used = "libreoffice"
    if not rendered:
        rendered = _render_via_pil(prs, save_dir)
        renderer_used = "pil_preview"

    combined_slides: list[dict[str, Any]] = []
    total_aesthetic = 0.0

    for idx, slide in enumerate(prs.slides, start=1):
        s_report = structural["slides"][idx - 1]
        img_path = rendered[idx - 1] if idx - 1 < len(rendered) else None
        vis_metrics = _analyze_image_aesthetics(img_path) if img_path and img_path.exists() else {}
        geom_issues, geom_penalty = _check_geometry(slide, slide_w, slide_h)
        contrast_issues, contrast_penalty = (
            _check_text_contrast(slide, img_path, slide_w, slide_h) if img_path and img_path.exists() else ([], 0)
        )

        vis_issues = list(geom_issues) + list(contrast_issues)
        vis_penalty = geom_penalty + contrast_penalty

        ws = vis_metrics.get("whitespace_ratio", 0.5)
        ed = vis_metrics.get("edge_density", 0.05)

        has_full_bleed_img = any(
            sh.shape_type == MSO_SHAPE_TYPE.PICTURE and (int(sh.width) * int(sh.height)) / max(slide_w * slide_h, 1) > 0.55
            for sh in slide.shapes
        )
        if not has_full_bleed_img and ws < 0.25:
            vis_issues.append(f"Low whitespace ({ws*100:.0f}%; target >= 35%). Increase open breathing room.")
            vis_penalty += 15
        if not has_full_bleed_img and ed > 0.14:
            vis_issues.append(f"High visual clutter / edge density ({ed:.3f}). Simplify graphics or text density.")
            vis_penalty += 12

        aesthetic_score = max(0, round(0.6 * s_report["score"] + 0.4 * max(0, 100 - vis_penalty), 1))
        total_aesthetic += aesthetic_score

        combined_slides.append({
            "slide": idx,
            "aesthetic_score": aesthetic_score,
            "content_score": s_report["score"],
            "words": s_report["words"],
            "whitespace_ratio": ws,
            "edge_density": ed,
            "preview_png": str(img_path.resolve()) if img_path else None,
            "defects": s_report["issues"] + vis_issues,
        })

    n = len(combined_slides)
    return {
        "file": str(pptx_p.resolve()),
        "renderer": renderer_used,
        "slide_count": n,
        "overall_aesthetic_score": round(total_aesthetic / n, 1) if n else 0.0,
        "overall_content_score": structural["overall_score"],
        "average_words_per_slide": structural["average_words_per_slide"],
        "slides": combined_slides,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Visual render & aesthetic critique for PPTX decks.")
    parser.add_argument("--input", required=True, help="Path to .pptx file")
    parser.add_argument("--out-dir", default=None, help="Directory to save slide preview PNGs")
    args = parser.parse_args()
    print(json.dumps(critique_deck(args.input, args.out_dir), indent=2))


if __name__ == "__main__":
    main()
