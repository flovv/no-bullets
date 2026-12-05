#!/usr/bin/env python3
"""
Ogilvy + Tufte Slide Deck Auditor.

Inspects any .pptx file and scores each slide for visual clutter, text density,
headline hygiene, typography legibility, and visual storytelling balance.

Usage:
    python3 audit_deck.py --input path/to/deck.pptx
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


def audit_pptx(pptx_path: str | Path) -> dict[str, Any]:
    """Audit a .pptx file against Ogilvy & Tufte visual presentation rules."""
    prs = Presentation(str(pptx_path))
    slide_reports: list[dict[str, Any]] = []
    total_score = 0

    for idx, slide in enumerate(prs.slides, start=1):
        words = 0
        bullet_lines = 0
        text_boxes = 0
        images = 0
        charts = 0
        tables = 0
        min_font_pt: float | None = None
        largest_text = ""
        largest_font_pt = 0.0
        issues: list[str] = []

        for shape in slide.shapes:
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                images += 1
            elif shape.has_chart:
                charts += 1
            elif shape.has_table:
                tables += 1

            if shape.has_text_frame:
                raw_text = shape.text_frame.text.strip()
                if not raw_text:
                    continue
                text_boxes += 1
                words += len(raw_text.split())
                for p in shape.text_frame.paragraphs:
                    ptext = p.text.strip()
                    if not ptext:
                        continue
                    if len(ptext) > 0:
                        bullet_lines += 1
                    for run in p.runs:
                        if run.font.size is not None:
                            pt = run.font.size.pt
                            if min_font_pt is None or pt < min_font_pt:
                                min_font_pt = pt
                            if pt > largest_font_pt and len(ptext) > 2:
                                largest_font_pt = pt
                                largest_text = ptext

        score = 100

        # 1. Word count / clutter check
        if words > 60:
            score -= 35
            issues.append(f"Severe text wall ({words} words; target <= 35). Move prose to speaker notes.")
        elif words > 35:
            score -= 18
            issues.append(f"High word count ({words} words; target <= 35). Trim copy.")

        # 2. Ogilvy headline checks
        if largest_text:
            alpha = [c for c in largest_text if c.isalpha()]
            if len(alpha) >= 6 and largest_text == largest_text.upper():
                score -= 10
                issues.append(f"ALL-CAPS headline slows reading (Ogilvy rule): '{largest_text[:45]}'")
            if largest_text.endswith("."):
                score -= 5
                issues.append("Headline ends with a period; remove full stops from headlines (Ogilvy rule).")

        # 3. Element count / clutter check (allow structured Tufte sparkline strips with >= 3 mini-images)
        total_elements = text_boxes + images + charts + tables
        is_sparkline_grid = images >= 3 and words <= 50
        if not is_sparkline_grid and total_elements > 6:
            score -= 15
            issues.append(f"Too many competing elements ({total_elements}). Aim for <= 3 focal elements.")

        # 4. Typography legibility (ignore small 9-11pt source footnotes if only 1 small box, flag < 10pt)
        if min_font_pt is not None and min_font_pt < 9.5:
            score -= 10
            issues.append(f"Sub-10pt font detected ({min_font_pt:.1f}pt). Keep body >= 14pt and footnotes >= 10pt.")

        # 5. Bullet/line bloat
        if not is_sparkline_grid and bullet_lines > 6 and tables == 0:
            score -= 15
            issues.append(f"List/paragraph bloat ({bullet_lines} lines). Replace bullets with a visual or split across slides.")

        # 6. Native PowerPoint pie/3D chart check (Tufte ban)
        for shape in slide.shapes:
            if shape.has_chart:
                ctype_name = str(shape.chart.chart_type).upper()
                if "PIE" in ctype_name or "DOUGHNUT" in ctype_name or "3D" in ctype_name:
                    score -= 25
                    issues.append(f"Tufte violation: native {ctype_name} chart. Replace with sorted horizontal bar or slopegraph.")

        score = max(0, score)
        total_score += score
        slide_reports.append({
            "slide": idx,
            "score": score,
            "words": words,
            "elements": total_elements,
            "images": images,
            "charts": charts,
            "headline_detected": largest_text[:80],
            "issues": issues,
        })

    n_slides = len(slide_reports)
    avg_score = round(total_score / n_slides, 1) if n_slides else 0.0
    visual_slides = sum(1 for r in slide_reports if (r["images"] > 0 or r["charts"] > 0))
    avg_words = round(sum(r["words"] for r in slide_reports) / n_slides, 1) if n_slides else 0.0

    return {
        "file": str(pptx_path),
        "slide_count": n_slides,
        "overall_score": avg_score,
        "average_words_per_slide": avg_words,
        "visual_slide_ratio": round(visual_slides / n_slides, 2) if n_slides else 0.0,
        "slides": slide_reports,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit a PPTX file against Ogilvy + Tufte guidelines.")
    parser.add_argument("--input", required=True, help="Path to .pptx file")
    args = parser.parse_args()
    print(json.dumps(audit_pptx(args.input), indent=2))


if __name__ == "__main__":
    main()
