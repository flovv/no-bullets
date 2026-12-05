#!/usr/bin/env python3
"""
Tufte-compliant high-DPI chart renderer for visual storytelling slides.

Enforces Edward Tufte's principles:
- Maximize data-ink ratio (no top/right spines, no chart borders, no heavy grids)
- Direct endpoint / bar-tip labeling (no legends)
- Grayscale by default, single intentional accent color for the story's hero series
- Lie Factor = 1.0 (bar charts always start at zero; small multiples share y-scales)
- No 3D effects, no pie charts, no chartjunk
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


DEFAULT_PALETTE = {
    "bg": "#FAF9F6",
    "ink": "#16181D",
    "muted": "#6B7280",
    "context": "#C5C8CE",
    "grid": "#EAECEF",
    "accent": "#C84B31",
}


def _configure_style(palette: dict[str, str]) -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Liberation Sans", "Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
        "axes.edgecolor": palette["grid"],
        "axes.linewidth": 0.6,
        "text.color": palette["ink"],
        "axes.labelcolor": palette["muted"],
        "xtick.color": palette["muted"],
        "ytick.color": palette["muted"],
        "figure.facecolor": palette["bg"],
        "axes.facecolor": palette["bg"],
    })


def _fmt_value(val: float, fmt: str = "{:.0f}") -> str:
    try:
        return fmt.format(val)
    except Exception:
        return str(val)


def render_line_chart(
    spec: dict[str, Any],
    out_path: str | Path,
    palette: dict[str, str] | None = None,
    figsize: tuple[float, float] = (10.5, 4.6),
    dpi: int = 300,
) -> str:
    """Render a direct-labeled Tufte line chart."""
    pal = {**DEFAULT_PALETTE, **(palette or {})}
    _configure_style(pal)

    x_labels = spec["x"]
    x_idx = np.arange(len(x_labels))
    series_list = spec["series"]
    val_fmt = spec.get("value_format", "{:.0f}")
    y_unit = spec.get("y_unit", "")
    annotation = spec.get("annotation")

    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor(pal["bg"])
    ax.set_facecolor(pal["bg"])

    # Remove all non-data-ink spines except a whisper-thin bottom axis
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(pal["context"])
    ax.spines["bottom"].set_linewidth(0.7)

    # Subtle horizontal gridlines only if requested (default: very faint)
    ax.yaxis.grid(True, color=pal["grid"], linewidth=0.5, linestyle="-", zorder=0)
    ax.xaxis.grid(False)
    ax.tick_params(axis="y", length=0, labelsize=10)
    ax.tick_params(axis="x", length=3, width=0.6, color=pal["context"], labelsize=10, pad=6)

    y_all = []
    # Draw context series first, hero series last so it sits on top
    ordered = sorted(series_list, key=lambda s: bool(s.get("highlight", False)))
    end_positions: list[tuple[float, str, bool]] = []

    for s in ordered:
        vals = np.array(s["values"], dtype=float)
        y_all.extend(vals.tolist())
        is_hero = bool(s.get("highlight", False))
        color = pal["accent"] if is_hero else pal["context"]
        lw = 3.0 if is_hero else 1.5
        zorder = 4 if is_hero else 2

        ax.plot(x_idx, vals, color=color, linewidth=lw, zorder=zorder, solid_capstyle="round")
        # Mark start and end points
        ax.scatter(
            [x_idx[0], x_idx[-1]],
            [vals[0], vals[-1]],
            color=color,
            s=38 if is_hero else 18,
            zorder=zorder + 1,
        )
        end_positions.append((float(vals[-1]), s["name"], is_hero))

    # Avoid overlapping direct end labels by nudging close y-values
    y_min, y_max = min(y_all), max(y_all)
    y_span = max(y_max - y_min, 1e-6)
    min_gap = y_span * 0.08
    end_positions.sort(key=lambda t: t[0])
    adjusted_y: list[float] = []
    for y_val, _, _ in end_positions:
        if adjusted_y and (y_val - adjusted_y[-1]) < min_gap:
            adjusted_y.append(adjusted_y[-1] + min_gap)
        else:
            adjusted_y.append(y_val)

    for (raw_y, name, is_hero), label_y in zip(end_positions, adjusted_y):
        color = pal["accent"] if is_hero else pal["muted"]
        weight = "bold" if is_hero else "normal"
        val_str = _fmt_value(raw_y, val_fmt)
        ax.text(
            x_idx[-1] + 0.14,
            label_y,
            f"{val_str}  {name}",
            color=color,
            fontsize=11 if is_hero else 9.5,
            fontweight=weight,
            va="center",
            ha="left",
        )

    # Optional narrative callout annotation on the hero curve
    if annotation:
        ax_i = int(annotation["x_index"])
        ay_val = float(annotation["y_value"])
        atext = annotation["text"]
        dx = float(annotation.get("dx", 0.0))
        dy = float(annotation.get("dy", y_span * 0.18))
        ax.annotate(
            atext,
            xy=(ax_i, ay_val),
            xytext=(ax_i + dx, ay_val + dy),
            fontsize=10,
            fontweight="bold",
            color=pal["ink"],
            ha=annotation.get("ha", "center"),
            va="bottom",
            arrowprops=dict(arrowstyle="-", color=pal["accent"], lw=1.0),
            zorder=6,
        )
        ax.scatter([ax_i], [ay_val], color=pal["accent"], s=65, edgecolor=pal["bg"], linewidth=1.5, zorder=6)

    ax.set_xticks(x_idx)
    ax.set_xticklabels(x_labels)
    ax.set_xlim(-0.15, len(x_labels) - 1 + max(1.6, len(x_labels) * 0.28))

    if spec.get("y_zero", False):
        ax.set_ylim(bottom=0, top=max(y_max * 1.15, max(adjusted_y) + y_span * 0.1))
    else:
        ax.set_ylim(y_min - y_span * 0.12, max(y_max, max(adjusted_y)) + y_span * 0.22)

    if y_unit:
        ax.text(0, 1.03, y_unit, transform=ax.transAxes, fontsize=9.5, color=pal["muted"], ha="left")

    plt.tight_layout(pad=0.6)
    out_path = str(out_path)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=dpi, facecolor=pal["bg"])
    plt.close(fig)
    return out_path


def render_hbar_chart(
    spec: dict[str, Any],
    out_path: str | Path,
    palette: dict[str, str] | None = None,
    figsize: tuple[float, float] = (10.5, 4.6),
    dpi: int = 300,
) -> str:
    """Render a sorted Tufte horizontal bar chart with direct labels and zero baseline."""
    pal = {**DEFAULT_PALETTE, **(palette or {})}
    _configure_style(pal)

    items = list(spec["items"])
    if spec.get("sort", True):
        items.sort(key=lambda d: float(d["value"]))  # ascending so largest is at top

    labels = [d["label"] for d in items]
    values = [float(d["value"]) for d in items]
    highlights = [bool(d.get("highlight", False)) for d in items]
    val_fmt = spec.get("value_format", "{:.0f}")
    x_unit = spec.get("x_unit", "")

    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor(pal["bg"])
    ax.set_facecolor(pal["bg"])

    y_pos = np.arange(len(labels))
    colors = [pal["accent"] if h else pal["context"] for h in highlights]

    ax.barh(y_pos, values, height=0.58, color=colors, edgecolor="none", zorder=3)

    # Erase all spines and x-axis (direct value labels eliminate redundant axis ticks)
    for spine in ("top", "right", "bottom"):
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color(pal["context"])
    ax.spines["left"].set_linewidth(0.7)

    ax.set_xticks([])
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=11.5)
    ax.tick_params(axis="y", length=0, pad=10)

    # Bold hero y-tick labels
    for tick_label, is_hero in zip(ax.get_yticklabels(), highlights):
        tick_label.set_color(pal["ink"] if is_hero else pal["muted"])
        tick_label.set_fontweight("bold" if is_hero else "normal")

    max_v = max(values) if values else 1.0
    # Lie Factor = 1.0: bar baseline ALWAYS starts at 0
    ax.set_xlim(0, max_v * 1.22)

    for y, v, is_hero in zip(y_pos, values, highlights):
        ax.text(
            v + max_v * 0.02,
            y,
            _fmt_value(v, val_fmt),
            va="center",
            ha="left",
            fontsize=11.5,
            fontweight="bold" if is_hero else "normal",
            color=pal["accent"] if is_hero else pal["muted"],
        )

    if x_unit:
        ax.text(0, 1.03, x_unit, transform=ax.transAxes, fontsize=9.5, color=pal["muted"], ha="left")

    plt.tight_layout(pad=0.6)
    out_path = str(out_path)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=dpi, facecolor=pal["bg"])
    plt.close(fig)
    return out_path


def render_slopegraph(
    spec: dict[str, Any],
    out_path: str | Path,
    palette: dict[str, str] | None = None,
    figsize: tuple[float, float] = (9.5, 4.8),
    dpi: int = 300,
) -> str:
    """Render a Tufte slopegraph comparing Before vs. After across items."""
    pal = {**DEFAULT_PALETTE, **(palette or {})}
    _configure_style(pal)

    left_title = spec.get("left_label", "Before")
    right_title = spec.get("right_label", "After")
    items = spec["items"]
    val_fmt = spec.get("value_format", "{:.0f}")

    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor(pal["bg"])
    ax.set_facecolor(pal["bg"])
    ax.axis("off")

    all_vals = [float(d["start"]) for d in items] + [float(d["end"]) for d in items]
    y_min, y_max = min(all_vals), max(all_vals)
    y_span = max(y_max - y_min, 1e-6)

    # Vertical guide pillars
    ax.plot([0, 0], [y_min - y_span * 0.05, y_max + y_span * 0.05], color=pal["grid"], lw=1.0, zorder=1)
    ax.plot([1, 1], [y_min - y_span * 0.05, y_max + y_span * 0.05], color=pal["grid"], lw=1.0, zorder=1)

    # Column headers
    ax.text(0, y_max + y_span * 0.14, left_title, ha="center", va="bottom", fontsize=12, fontweight="bold", color=pal["muted"])
    ax.text(1, y_max + y_span * 0.14, right_title, ha="center", va="bottom", fontsize=12, fontweight="bold", color=pal["ink"])

    ordered = sorted(items, key=lambda d: bool(d.get("highlight", False)))
    for d in ordered:
        s_val = float(d["start"])
        e_val = float(d["end"])
        is_hero = bool(d.get("highlight", False))
        color = pal["accent"] if is_hero else pal["context"]
        text_color = pal["accent"] if is_hero else pal["muted"]
        lw = 3.0 if is_hero else 1.4
        z = 4 if is_hero else 2

        ax.plot([0, 1], [s_val, e_val], color=color, lw=lw, zorder=z)
        ax.scatter([0, 1], [s_val, e_val], color=color, s=45 if is_hero else 20, zorder=z + 1)

        ax.text(
            -0.05,
            s_val,
            f"{d['label']}  {_fmt_value(s_val, val_fmt)}",
            ha="right",
            va="center",
            fontsize=11 if is_hero else 9.5,
            fontweight="bold" if is_hero else "normal",
            color=text_color,
        )
        ax.text(
            1.05,
            e_val,
            f"{_fmt_value(e_val, val_fmt)}  {d['label']}",
            ha="left",
            va="center",
            fontsize=11 if is_hero else 9.5,
            fontweight="bold" if is_hero else "normal",
            color=text_color,
        )

    ax.set_xlim(-0.75, 1.75)
    ax.set_ylim(y_min - y_span * 0.12, y_max + y_span * 0.24)

    plt.tight_layout(pad=0.4)
    out_path = str(out_path)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=dpi, facecolor=pal["bg"])
    plt.close(fig)
    return out_path


def render_small_multiples(
    spec: dict[str, Any],
    out_path: str | Path,
    palette: dict[str, str] | None = None,
    figsize: tuple[float, float] = (11.2, 4.7),
    dpi: int = 300,
) -> str:
    """Render a Tufte Small Multiples grid with strictly shared y-scale."""
    pal = {**DEFAULT_PALETTE, **(palette or {})}
    _configure_style(pal)

    panels = spec["panels"]
    x_labels = spec["x"]
    x_idx = np.arange(len(x_labels))
    val_fmt = spec.get("value_format", "{:.0f}")
    n = len(panels)
    cols = int(spec.get("cols", min(3, n)))
    rows = int(np.ceil(n / cols))

    all_vals = [float(v) for p in panels for v in p["values"]]
    y_min = 0.0 if spec.get("y_zero", True) else min(all_vals) * 0.9
    y_max = max(all_vals) * 1.18

    fig, axes = plt.subplots(rows, cols, figsize=figsize, dpi=dpi, sharex=True, sharey=True)
    fig.patch.set_facecolor(pal["bg"])
    axes_flat = np.array(axes).reshape(-1)

    for idx, ax in enumerate(axes_flat):
        ax.set_facecolor(pal["bg"])
        if idx >= n:
            ax.axis("off")
            continue

        p = panels[idx]
        vals = np.array(p["values"], dtype=float)
        is_hero = bool(p.get("highlight", False))
        color = pal["accent"] if is_hero else pal["ink"]
        fill_alpha = 0.14 if is_hero else 0.05

        for spine in ("top", "right", "left"):
            ax.spines[spine].set_visible(False)
        ax.spines["bottom"].set_color(pal["grid"])
        ax.spines["bottom"].set_linewidth(0.7)

        # Ghost lines of all other panels for instant comparison (Tufte context layer)
        for j, other in enumerate(panels):
            if j != idx:
                ax.plot(x_idx, other["values"], color=pal["grid"], lw=0.9, zorder=1)

        ax.plot(x_idx, vals, color=color, lw=2.4 if is_hero else 1.7, zorder=3)
        ax.fill_between(x_idx, y_min, vals, color=color, alpha=fill_alpha, zorder=2)
        ax.scatter([x_idx[-1]], [vals[-1]], color=color, s=28, zorder=4)

        # Panel title + final value right-aligned
        ax.set_title(
            p["title"],
            loc="left",
            fontsize=11,
            fontweight="bold" if is_hero else "normal",
            color=pal["accent"] if is_hero else pal["ink"],
            pad=8,
        )
        ax.text(
            1.0,
            1.04,
            _fmt_value(float(vals[-1]), val_fmt),
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=11,
            fontweight="bold",
            color=pal["accent"] if is_hero else pal["muted"],
        )

        ax.set_ylim(y_min, y_max)
        ax.set_yticks([])
        ax.set_xticks([0, len(x_labels) - 1])
        ax.set_xticklabels([x_labels[0], x_labels[-1]], fontsize=8.5, color=pal["muted"])
        ax.tick_params(axis="x", length=0, pad=4)

    plt.subplots_adjust(wspace=0.25, hspace=0.45, left=0.03, right=0.97, top=0.88, bottom=0.08)
    out_path = str(out_path)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=dpi, facecolor=pal["bg"])
    plt.close(fig)
    return out_path


def render_sparkline(
    values: list[float],
    out_path: str | Path,
    palette: dict[str, str] | None = None,
    highlight: bool = True,
    figsize: tuple[float, float] = (3.2, 0.85),
    dpi: int = 300,
) -> str:
    """Render an axis-free Tufte sparkline with marked start/end points."""
    pal = {**DEFAULT_PALETTE, **(palette or {})}
    _configure_style(pal)

    vals = np.array(values, dtype=float)
    x = np.arange(len(vals))
    color = pal["accent"] if highlight else pal["ink"]

    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor(pal["bg"])
    ax.set_facecolor(pal["bg"])
    ax.axis("off")

    # Subtle IQR normal band (Tufte sparkline convention)
    q25, q75 = np.percentile(vals, [25, 75])
    ax.axhspan(q25, q75, color=pal["grid"], alpha=0.8, zorder=1)
    ax.plot(x, vals, color=color, lw=2.0, zorder=3)
    ax.scatter([x[-1]], [vals[-1]], color=color, s=36, zorder=4)
    ax.scatter([x[0]], [vals[0]], color=pal["muted"], s=18, zorder=4)

    y_min, y_max = vals.min(), vals.max()
    pad = max((y_max - y_min) * 0.18, 1e-4)
    ax.set_ylim(y_min - pad, y_max + pad)
    ax.set_xlim(-0.3, len(vals) - 0.7)

    plt.subplots_adjust(left=0.02, right=0.98, top=0.95, bottom=0.05)
    out_path = str(out_path)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=dpi, facecolor=pal["bg"])
    plt.close(fig)
    return out_path


def render_scatter_chart(
    spec: dict[str, Any],
    out_path: str | Path,
    palette: dict[str, str] | None = None,
    figsize: tuple[float, float] = (10.5, 4.6),
    dpi: int = 300,
) -> str:
    """Render a Tufte range-frame scatterplot (axes bounded strictly to [min, max])."""
    pal = {**DEFAULT_PALETTE, **(palette or {})}
    _configure_style(pal)

    points = spec["points"]
    xs = np.array([float(p["x"]) for p in points], dtype=float)
    ys = np.array([float(p["y"]) for p in points], dtype=float)
    x_min, x_max = float(xs.min()), float(xs.max())
    y_min, y_max = float(ys.min()), float(ys.max())
    x_span = max(x_max - x_min, 1e-6)
    y_span = max(y_max - y_min, 1e-6)

    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor(pal["bg"])
    ax.set_facecolor(pal["bg"])

    # Tufte Range-Frame: spines exist ONLY over the actual data [min, max] range
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_bounds(x_min, x_max)
    ax.spines["left"].set_bounds(y_min, y_max)
    ax.spines["bottom"].set_color(pal["muted"])
    ax.spines["left"].set_color(pal["muted"])
    ax.spines["bottom"].set_linewidth(0.8)
    ax.spines["left"].set_linewidth(0.8)

    # Optional quadrant / median reference lines
    if spec.get("x_ref") is not None:
        xr = float(spec["x_ref"])
        ax.axvline(xr, color=pal["grid"], lw=1.0, ls="--", zorder=1)
        if spec.get("x_ref_label"):
            ax.text(xr, y_max + y_span * 0.06, spec["x_ref_label"], fontsize=8.5, color=pal["muted"], ha="center")
    if spec.get("y_ref") is not None:
        yr = float(spec["y_ref"])
        ax.axhline(yr, color=pal["grid"], lw=1.0, ls="--", zorder=1)
        if spec.get("y_ref_label"):
            ax.text(x_max + x_span * 0.03, yr, spec["y_ref_label"], fontsize=8.5, color=pal["muted"], va="center", ha="left")

    # Plot context points first, hero points on top
    ordered = sorted(points, key=lambda p: bool(p.get("highlight", False)))
    for p in ordered:
        is_hero = bool(p.get("highlight", False))
        px, py = float(p["x"]), float(p["y"])
        color = pal["accent"] if is_hero else pal["context"]
        size = 95 if is_hero else 48
        ax.scatter([px], [py], color=color, s=size, edgecolor=pal["bg"], linewidth=1.2, zorder=4 if is_hero else 2)
        if p.get("label") and (is_hero or p.get("show_label", False)):
            dx = float(p.get("dx", x_span * 0.02))
            dy = float(p.get("dy", y_span * 0.03))
            ax.text(
                px + dx,
                py + dy,
                p["label"],
                fontsize=10.5 if is_hero else 8.8,
                fontweight="bold" if is_hero else "normal",
                color=pal["accent"] if is_hero else pal["muted"],
                va="bottom",
                ha="left",
                zorder=5,
            )

    ax.set_xlim(x_min - x_span * 0.08, x_max + x_span * 0.16)
    ax.set_ylim(y_min - y_span * 0.10, y_max + y_span * 0.16)
    ax.set_xticks([x_min, x_max])
    ax.set_yticks([y_min, y_max])
    x_fmt = spec.get("x_format", "{:.0f}")
    y_fmt = spec.get("y_format", "{:.0f}")
    ax.set_xticklabels([_fmt_value(x_min, x_fmt), _fmt_value(x_max, x_fmt)], fontsize=9.5)
    ax.set_yticklabels([_fmt_value(y_min, y_fmt), _fmt_value(y_max, y_fmt)], fontsize=9.5)
    ax.tick_params(length=4, width=0.7, color=pal["muted"])

    if spec.get("x_label"):
        ax.set_xlabel(spec["x_label"], fontsize=10, color=pal["muted"], labelpad=6)
    if spec.get("y_label"):
        ax.text(0, 1.04, spec["y_label"], transform=ax.transAxes, fontsize=9.5, color=pal["muted"], ha="left")

    plt.tight_layout(pad=0.6)
    out_path = str(out_path)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=dpi, facecolor=pal["bg"])
    plt.close(fig)
    return out_path


def render_dumbbell_chart(
    spec: dict[str, Any],
    out_path: str | Path,
    palette: dict[str, str] | None = None,
    figsize: tuple[float, float] = (10.5, 4.6),
    dpi: int = 300,
) -> str:
    """Render a Tufte dot-range / dumbbell gap chart comparing two states across categories."""
    pal = {**DEFAULT_PALETTE, **(palette or {})}
    _configure_style(pal)

    items = list(spec["items"])
    if spec.get("sort", True):
        items.sort(key=lambda d: abs(float(d["end"]) - float(d["start"])))

    start_name = spec.get("start_label", "Before")
    end_name = spec.get("end_label", "After")
    val_fmt = spec.get("value_format", "{:.0f}")

    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor(pal["bg"])
    ax.set_facecolor(pal["bg"])

    all_vals = [float(d["start"]) for d in items] + [float(d["end"]) for d in items]
    x_min, x_max = min(all_vals), max(all_vals)
    x_span = max(x_max - x_min, 1e-6)
    y_pos = np.arange(len(items))

    for spine in ("top", "right", "bottom", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_xticks([])
    ax.set_yticks(y_pos)
    ax.set_yticklabels([d["label"] for d in items], fontsize=11)
    ax.tick_params(axis="y", length=0, pad=10)

    for tick_label, d in zip(ax.get_yticklabels(), items):
        is_hero = bool(d.get("highlight", False))
        tick_label.set_color(pal["ink"] if is_hero else pal["muted"])
        tick_label.set_fontweight("bold" if is_hero else "normal")

    for y, d in zip(y_pos, items):
        sv, ev = float(d["start"]), float(d["end"])
        is_hero = bool(d.get("highlight", False))
        line_col = pal["accent"] if is_hero else pal["context"]
        end_col = pal["accent"] if is_hero else pal["ink"]

        ax.plot([sv, ev], [y, y], color=line_col, lw=2.8 if is_hero else 1.8, zorder=2)
        ax.scatter([sv], [y], color=pal["bg"], edgecolor=pal["muted"], linewidth=1.8, s=75, zorder=3)
        ax.scatter([ev], [y], color=end_col, s=95 if is_hero else 75, zorder=4)

        # Direct value labels on outer sides of dots
        left_v, right_v = (sv, ev) if sv <= ev else (ev, sv)
        left_is_end = (ev < sv)
        ax.text(
            left_v - x_span * 0.03,
            y,
            _fmt_value(left_v, val_fmt),
            va="center",
            ha="right",
            fontsize=9.5,
            fontweight="bold" if (left_is_end and is_hero) else "normal",
            color=end_col if left_is_end else pal["muted"],
        )
        ax.text(
            right_v + x_span * 0.03,
            y,
            _fmt_value(right_v, val_fmt),
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold" if ((not left_is_end) and is_hero) else "normal",
            color=end_col if (not left_is_end) else pal["muted"],
        )

        # Right-aligned delta column
        if d.get("delta"):
            ax.text(
                x_max + x_span * 0.22,
                y,
                str(d["delta"]),
                va="center",
                ha="right",
                fontsize=10.5,
                fontweight="bold" if is_hero else "normal",
                color=pal["accent"] if is_hero else pal["muted"],
            )

    # Inline top direct-key cue above the top row (no legend box!)
    top_d = items[-1]
    top_y = len(items) - 1 + 0.45
    ax.text(float(top_d["start"]), top_y, start_name, ha="center", va="bottom", fontsize=9.5, color=pal["muted"], fontweight="bold")
    ax.text(float(top_d["end"]), top_y, end_name, ha="center", va="bottom", fontsize=9.5, color=pal["accent"] if top_d.get("highlight") else pal["ink"], fontweight="bold")

    ax.set_xlim(x_min - x_span * 0.16, x_max + x_span * 0.28)
    ax.set_ylim(-0.6, len(items) - 0.15)

    plt.tight_layout(pad=0.6)
    out_path = str(out_path)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=dpi, facecolor=pal["bg"])
    plt.close(fig)
    return out_path


def render_waterfall_chart(
    spec: dict[str, Any],
    out_path: str | Path,
    palette: dict[str, str] | None = None,
    figsize: tuple[float, float] = (10.5, 4.6),
    dpi: int = 300,
) -> str:
    """Render a Tufte bridge / waterfall chart with floating bars and hairline connectors."""
    pal = {**DEFAULT_PALETTE, **(palette or {})}
    _configure_style(pal)

    steps = spec["steps"]
    val_fmt = spec.get("value_format", "{:+.0f}")
    total_fmt = spec.get("total_format", "{:.0f}")
    y_unit = spec.get("y_unit", "")

    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor(pal["bg"])
    ax.set_facecolor(pal["bg"])

    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(pal["context"])
    ax.spines["bottom"].set_linewidth(0.8)
    ax.set_yticks([])

    x_idx = np.arange(len(steps))
    running = 0.0
    tops: list[float] = []
    bottoms: list[float] = []
    heights: list[float] = []
    colors: list[str] = []
    labels_txt: list[str] = []
    end_levels: list[float] = []

    for st in steps:
        val = float(st["value"])
        kind = st.get("type", "delta")
        is_hero = bool(st.get("highlight", False))
        if kind == "total":
            b, h = 0.0, val
            running = val
            col = pal["ink"]
            ltxt = _fmt_value(val, total_fmt)
        else:
            b = running if val >= 0 else running + val
            h = abs(val)
            running += val
            col = pal["accent"] if (is_hero or val > 0) else pal["context"]
            ltxt = _fmt_value(val, val_fmt)
        bottoms.append(b)
        heights.append(h)
        tops.append(b + h)
        colors.append(col)
        labels_txt.append(ltxt)
        end_levels.append(running)

    bar_w = 0.56
    ax.bar(x_idx, heights, bottom=bottoms, width=bar_w, color=colors, edgecolor="none", zorder=3)

    # Whisper-thin horizontal connector hairlines between steps
    for i in range(len(steps) - 1):
        lvl = end_levels[i]
        ax.plot([x_idx[i] + bar_w / 2, x_idx[i + 1] - bar_w / 2], [lvl, lvl], color=pal["context"], lw=0.8, ls="--", zorder=2)

    y_max = max(tops + [1.0])
    y_min = min(bottoms + [0.0])
    y_span = max(y_max - y_min, 1e-6)

    for i, (st, top_v, ltxt, col) in enumerate(zip(steps, tops, labels_txt, colors)):
        is_bold = st.get("type") == "total" or bool(st.get("highlight", False))
        ax.text(
            x_idx[i],
            top_v + y_span * 0.03,
            ltxt,
            ha="center",
            va="bottom",
            fontsize=11 if is_bold else 10,
            fontweight="bold" if is_bold else "normal",
            color=col if col != pal["context"] else pal["muted"],
        )

    ax.set_xticks(x_idx)
    ax.set_xticklabels([st["label"] for st in steps], fontsize=10, color=pal["ink"])
    ax.tick_params(axis="x", length=0, pad=8)
    ax.set_ylim(min(0.0, y_min - y_span * 0.08), y_max + y_span * 0.18)

    if y_unit:
        ax.text(0, 1.03, y_unit, transform=ax.transAxes, fontsize=9.5, color=pal["muted"], ha="left")

    plt.tight_layout(pad=0.6)
    out_path = str(out_path)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=dpi, facecolor=pal["bg"])
    plt.close(fig)
    return out_path


def render_bullet_chart(
    spec: dict[str, Any],
    out_path: str | Path,
    palette: dict[str, str] | None = None,
    figsize: tuple[float, float] = (10.5, 4.6),
    dpi: int = 300,
) -> str:
    """Render a Stephen Few / Tufte bullet graph comparing Actual vs. Target across bands."""
    pal = {**DEFAULT_PALETTE, **(palette or {})}
    _configure_style(pal)

    items = list(reversed(spec["items"]))  # top-down order
    val_fmt = spec.get("value_format", "{:.0f}")

    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor(pal["bg"])
    ax.set_facecolor(pal["bg"])

    y_pos = np.arange(len(items))
    for spine in ("top", "right", "bottom", "left"):
        ax.spines[spine].set_visible(False)
    ax.set_xticks([])
    ax.set_yticks(y_pos)
    ax.set_yticklabels([d["label"] for d in items], fontsize=11)
    ax.tick_params(axis="y", length=0, pad=12)

    for tick_label, d in zip(ax.get_yticklabels(), items):
        is_hero = bool(d.get("highlight", False))
        tick_label.set_color(pal["ink"] if is_hero else pal["muted"])
        tick_label.set_fontweight("bold" if is_hero else "normal")

    # Normalize each KPI strip to [0, 1] using its max range so mixed-unit KPIs align cleanly
    for y, d in zip(y_pos, items):
        ranges = sorted(float(r) for r in d.get("ranges", [float(d["target"]) * 0.6, float(d["target"]) * 0.9, float(d["target"]) * 1.2]))
        rmax = max(ranges[-1], float(d["actual"]), float(d["target"]), 1e-6)
        is_hero = bool(d.get("highlight", False))

        # 3 subtle qualitative background bands (outer to inner)
        band_alphas = [0.22, 0.42, 0.65]
        for r_val, alpha in zip(reversed(ranges), band_alphas):
            ax.barh(y, r_val / rmax, height=0.52, color=pal["context"], alpha=alpha, edgecolor="none", zorder=1)

        # Actual performance inner bar
        actual_norm = float(d["actual"]) / rmax
        ax.barh(y, actual_norm, height=0.22, color=pal["accent"] if is_hero else pal["ink"], edgecolor="none", zorder=3)

        # Target marker vertical tick
        target_norm = float(d["target"]) / rmax
        ax.plot([target_norm, target_norm], [y - 0.24, y + 0.24], color=pal["ink"], lw=2.6, zorder=4)

        # Direct actual / target readout on the right
        fmt = d.get("format", val_fmt)
        readout = f"{_fmt_value(float(d['actual']), fmt)}  (target {_fmt_value(float(d['target']), fmt)})"
        ax.text(
            1.04,
            y,
            readout,
            va="center",
            ha="left",
            fontsize=10,
            fontweight="bold" if is_hero else "normal",
            color=pal["accent"] if is_hero else pal["muted"],
        )

    ax.set_xlim(0, 1.48)
    ax.set_ylim(-0.6, len(items) - 0.35)

    plt.tight_layout(pad=0.6)
    out_path = str(out_path)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=dpi, facecolor=pal["bg"])
    plt.close(fig)
    return out_path


def render_chart(
    chart_type: str,
    spec: dict[str, Any],
    out_path: str | Path,
    palette: dict[str, str] | None = None,
) -> str:
    """Dispatch chart rendering by Tufte chart type."""
    ct = chart_type.lower().strip()
    if ct in ("pie", "donut", "3d", "3d_bar", "3d_pie", "radar", "spider", "gauge"):
        raise ValueError(
            f"Chart type '{ct}' is banned under Tufte guidelines (perceptual distortion / chartjunk). "
            "Use 'line', 'hbar', 'slopegraph', 'small_multiples', 'sparkline', 'scatter', 'dumbbell', 'waterfall', or 'bullet'."
        )
    if ct == "line":
        return render_line_chart(spec, out_path, palette=palette)
    if ct == "hbar":
        return render_hbar_chart(spec, out_path, palette=palette)
    if ct == "slopegraph":
        return render_slopegraph(spec, out_path, palette=palette)
    if ct == "small_multiples":
        return render_small_multiples(spec, out_path, palette=palette)
    if ct == "sparkline":
        return render_sparkline(spec["values"], out_path, palette=palette, highlight=spec.get("highlight", True))
    if ct == "scatter":
        return render_scatter_chart(spec, out_path, palette=palette)
    if ct == "dumbbell":
        return render_dumbbell_chart(spec, out_path, palette=palette)
    if ct == "waterfall":
        return render_waterfall_chart(spec, out_path, palette=palette)
    if ct == "bullet":
        return render_bullet_chart(spec, out_path, palette=palette)
    raise ValueError(
        f"Unsupported chart_type '{chart_type}'. Supported: "
        "line, hbar, slopegraph, small_multiples, sparkline, scatter, dumbbell, waterfall, bullet."
    )
