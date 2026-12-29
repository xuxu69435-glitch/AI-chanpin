#!/usr/bin/env python3
"""
bench/make_cases.py - Synthetic scientific curve/bar/stem benchmark generator.

Requires numpy, pillow, and matplotlib (local benchmark harness only; not required by digitize.py).

CLI:
    python bench/make_cases.py --out <output_dir>
    python bench/make_cases.py --out <output_dir> --only example
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image


def save_truth_csv(path: Path, rows: List[Tuple[str, float, float]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["series", "x", "y"])
        for s, x, y in rows:
            w.writerow([s, f"{x:.6g}", f"{y:.6g}"])


def save_figure(fig: plt.Figure, out_dir: Path, fmt: str = "png", dpi: int = 120, jpg_quality: int = 85) -> Path:
    if fmt == "png":
        p = out_dir / "plot.png"
        fig.savefig(p, dpi=dpi, facecolor="white")
        plt.close(fig)
        return p
    else:
        tmp = out_dir / "_tmp.png"
        p = out_dir / "plot.jpg"
        fig.savefig(tmp, dpi=dpi, facecolor="white")
        plt.close(fig)
        with Image.open(tmp) as im:
            im.convert("RGB").save(p, format="JPEG", quality=jpg_quality)
        tmp.unlink(missing_ok=True)
        return p


def build_meta(
    style: str,
    case_id: str,
    title: str,
    x_label: str,
    y_label: str,
    x_min: float,
    x_max: float,
    y_min: Optional[float],
    y_max: Optional[float],
    x_ticks: List[float],
    y_ticks: List[float],
    y_type: str,
    series_spec: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Emit meta.json in 3 distinct schema styles to stress-test loose meta parsing."""
    if style == "canonical":
        return {
            "case_id": case_id,
            "title": title,
            "x_axis": {
                "label": x_label,
                "type": "linear",
                "min": x_min,
                "max": x_max,
                "ticks": x_ticks,
            },
            "y_axis": {
                "label": y_label,
                "type": y_type,
                "min": y_min,
                "max": y_max,
                "ticks": y_ticks,
            },
            "series": [
                {"name": s["name"], "color": s["meta_color"], "type": s["meta_type"]}
                for s in series_spec
            ],
        }
    elif style == "camel_axes":
        return {
            "id": case_id,
            "chart_title": title,
            "axes": {
                "x": {
                    "title": x_label,
                    "scale": "linear",
                    "range": [x_min, x_max],
                    "tickValues": x_ticks,
                },
                "y": {
                    "title": y_label,
                    "scale": "logarithmic" if y_type == "log" else ("axes_fraction" if y_type == "fraction" else "linear"),
                    "limits": [y_min, y_max] if (y_min is not None and y_max is not None) else None,
                    "majorTicks": y_ticks,
                },
            },
            "datasets": [
                {"label": s["name"], "colour": s["meta_color"], "kind": s["meta_type"]}
                for s in series_spec
            ],
        }
    else:  # flat_mpl
        d: Dict[str, Any] = {
            "case_id": case_id,
            "figure_title": title,
            "xlabel": x_label,
            "ylabel": y_label,
            "xlim": [x_min, x_max],
            "xticks": x_ticks,
            "yscale": "log10" if y_type == "log" else ("height_fraction" if y_type == "fraction" else "linear"),
            "lines": [
                {"name": s["name"], "hex": s["meta_color"], "chart_type": s["meta_type"]}
                for s in series_spec
            ],
        }
        if y_min is not None and y_max is not None:
            d["ylim"] = [y_min, y_max]
        if y_ticks:
            d["yticks"] = y_ticks
        return d


def render_case(out_root: Path, cfg: Dict[str, Any]) -> Dict[str, Any]:
    cid = cfg["id"]
    cdir = out_root / cid
    cdir.mkdir(parents=True, exist_ok=True)

    dpi = cfg.get("dpi", 120)
    fmt = cfg.get("fmt", "png")
    jpg_q = cfg.get("jpg_quality", 85)
    y_type = cfg.get("y_type", "linear")
    spines_top_right = cfg.get("top_right_spines", True)
    grid = cfg.get("grid", False)
    legend_loc = cfg.get("legend_loc", "inside")  # inside | outside | none
    style = cfg.get("meta_style", "canonical")

    fig, ax = plt.subplots(figsize=cfg.get("figsize", (6.8, 4.6)))
    truth_rows: List[Tuple[str, float, float]] = []

    x_min, x_max = cfg["xlim"]
    y_min, y_max = cfg["ylim"]

    for s in cfg["series"]:
        stype = s["plot_type"]
        xs = np.asarray(s["x"], dtype=float)
        ys = np.asarray(s["y"], dtype=float)
        col = s["plot_color"]
        lw = s.get("lw", 2.0)
        ls = s.get("ls", "-")
        mk = s.get("marker", None)

        if stype == "line":
            ax.plot(xs, ys, color=col, linewidth=lw, linestyle=ls, marker=mk, markersize=s.get("ms", 5), markevery=s.get("markevery", 12), label=s["name"])
        elif stype == "bar":
            ax.bar(xs, ys, width=s.get("bar_w", 0.35), color=col, label=s["name"], edgecolor="none")
        elif stype == "stem":
            if s.get("with_marker", True):
                markerline, stemlines, baseline = ax.stem(xs, ys, label=s["name"])
                plt.setp(stemlines, color=col, linewidth=lw)
                plt.setp(markerline, color=col, markersize=s.get("ms", 5.5))
                plt.setp(baseline, visible=False)
            else:
                ax.vlines(xs, y_min if y_type != "linear" or y_min > 0 else 0.0, ys, colors=col, linewidth=lw, label=s["name"])
        elif stype == "scatter":
            ax.scatter(xs, ys, color=col, s=s.get("s", 36), label=s["name"])

        for xv, yv in zip(xs, ys):
            if np.isfinite(xv) and np.isfinite(yv):
                if y_type == "fraction":
                    # Store truth in fraction coordinates [0, 1] (or scaled range if meta specifies min/max)
                    frac = (yv - y_min) / (y_max - y_min)
                    f_lo = cfg.get("meta_y_min", 0.0)
                    f_hi = cfg.get("meta_y_max", 1.0)
                    y_truth = (0.0 if f_lo is None else f_lo) + frac * ((1.0 if f_hi is None else f_hi) - (0.0 if f_lo is None else f_lo))
                    truth_rows.append((s["name"], float(xv), float(y_truth)))
                else:
                    truth_rows.append((s["name"], float(xv), float(yv)))

    if y_type == "log":
        ax.set_yscale("log")
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)

    if cfg.get("xticks") is not None:
        ax.set_xticks(cfg["xticks"])
    if cfg.get("yticks") is not None:
        ax.set_yticks(cfg["yticks"])
    if y_type == "fraction" and cfg.get("hide_y_ticks", False):
        ax.set_yticks([])

    ax.set_xlabel(cfg["xlabel"])
    ax.set_ylabel(cfg["ylabel"])
    if cfg.get("title"):
        ax.set_title(cfg["title"])

    if not spines_top_right:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    if grid:
        ax.grid(True, linestyle="--", alpha=0.45, color="#b0b0b0")

    if legend_loc == "inside":
        ax.legend(loc=cfg.get("legend_pos", "upper right"), frameon=cfg.get("legend_frame", True), fontsize=9)
    elif legend_loc == "outside":
        ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), borderaxespad=0.0, fontsize=9)

    fig.tight_layout()
    img_path = save_figure(fig, cdir, fmt=fmt, dpi=dpi, jpg_quality=jpg_q)

    meta_y_min = cfg.get("meta_y_min", None if y_type == "fraction" else y_min)
    meta_y_max = cfg.get("meta_y_max", None if y_type == "fraction" else y_max)
    meta_y_ticks = [] if y_type == "fraction" else list(cfg.get("yticks") or [])

    meta = build_meta(
        style=style,
        case_id=cid,
        title=cfg.get("title", ""),
        x_label=cfg["xlabel"],
        y_label=cfg["ylabel"],
        x_min=x_min,
        x_max=x_max,
        y_min=meta_y_min,
        y_max=meta_y_max,
        x_ticks=list(cfg.get("xticks") or []),
        y_ticks=meta_y_ticks,
        y_type=y_type,
        series_spec=cfg["series"],
    )

    (cdir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    save_truth_csv(cdir / "truth.csv", truth_rows)

    manifest_entry = {
        "id": cid,
        "image": img_path.name,
        "fmt": fmt,
        "dpi": dpi,
        "y_type": y_type,
        "meta_style": style,
        "tags": cfg.get("tags", []),
    }
    (cdir / "case_info.json").write_text(json.dumps(manifest_entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest_entry


def build_all_configs() -> List[Dict[str, Any]]:
    x100 = np.linspace(0.0, 10.0, 201)
    x50 = np.linspace(0.0, 50.0, 201)
    x_neg = np.linspace(-5.0, 5.0, 201)

    configs: List[Dict[str, Any]] = [
        # 00: Example case (2 smooth curves, linear, clean PNG, canonical meta)
        {
            "id": "example",
            "title": "Adsorption Kinetic Curves at Two Temperatures",
            "xlabel": "Time (min)",
            "ylabel": "Uptake (mmol/g)",
            "xlim": (0.0, 10.0),
            "ylim": (0.0, 5.0),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [0, 1, 2, 3, 4, 5],
            "dpi": 120,
            "fmt": "png",
            "grid": True,
            "legend_loc": "inside",
            "legend_pos": "lower right",
            "meta_style": "canonical",
            "tags": ["example", "line", "png", "linear", "grid"],
            "series": [
                {"name": "298 K", "plot_type": "line", "meta_type": "line", "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": x100, "y": 4.2 * (1.0 - np.exp(-0.55 * x100)), "lw": 2.2},
                {"name": "323 K", "plot_type": "line", "meta_type": "line", "plot_color": "#d62728", "meta_color": "#d62728", "x": x100, "y": 2.9 * (1.0 - np.exp(-0.85 * x100)), "lw": 2.2},
            ],
        },
        # 01: Single line, clean PNG, 100 dpi
        {
            "id": "c01_single_line_png",
            "title": "Single Spectral Peak",
            "xlabel": "Wavelength (nm)",
            "ylabel": "Absorbance (a.u.)",
            "xlim": (0.0, 50.0),
            "ylim": (0.0, 1.2),
            "xticks": [0, 10, 20, 30, 40, 50],
            "yticks": [0.0, 0.3, 0.6, 0.9, 1.2],
            "dpi": 100,
            "fmt": "png",
            "grid": False,
            "legend_loc": "inside",
            "meta_style": "canonical",
            "tags": ["line", "png", "linear", "1series"],
            "series": [
                {"name": "Sample A", "plot_type": "line", "meta_type": "line", "plot_color": "#1f77b4", "meta_color": "tab:blue", "x": x50, "y": 0.12 + 0.95 * np.exp(-((x50 - 24.0) ** 2) / 48.0), "lw": 2.0},
            ],
        },
        # 02: 3 lines with crossing, camel_axes meta, grid on
        {
            "id": "c02_three_lines_crossing",
            "title": "Crossing Reaction Profiles",
            "xlabel": "Reaction Time (h)",
            "ylabel": "Conversion (%)",
            "xlim": (0.0, 10.0),
            "ylim": (0.0, 100.0),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [0, 20, 40, 60, 80, 100],
            "dpi": 150,
            "fmt": "png",
            "grid": True,
            "legend_loc": "inside",
            "legend_pos": "upper right",
            "meta_style": "camel_axes",
            "tags": ["line", "png", "linear", "3series", "crossing", "grid"],
            "series": [
                {"name": "Catalyst A", "plot_type": "line", "meta_type": "curve", "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": x100, "y": 15.0 + 78.0 * (1.0 - np.exp(-0.35 * x100)), "lw": 2.0},
                {"name": "Catalyst B", "plot_type": "line", "meta_type": "curve", "plot_color": "#ff7f0e", "meta_color": "tab:orange", "x": x100, "y": 88.0 * np.exp(-0.18 * x100) + 6.0, "lw": 2.0},
                {"name": "Catalyst C", "plot_type": "line", "meta_type": "curve", "plot_color": "#2ca02c", "meta_color": "C2", "x": x100, "y": 50.0 + 30.0 * np.sin(0.65 * x100), "lw": 2.0},
            ],
        },
        # 03: 4 lines, legend outside, flat_mpl meta
        {
            "id": "c03_four_lines_outside_legend",
            "title": "Multi-Series Decay Curves",
            "xlabel": "Cycle Number",
            "ylabel": "Retention (%)",
            "xlim": (0.0, 50.0),
            "ylim": (40.0, 105.0),
            "xticks": [0, 10, 20, 30, 40, 50],
            "yticks": [40, 60, 80, 100],
            "dpi": 120,
            "fmt": "png",
            "grid": True,
            "legend_loc": "outside",
            "meta_style": "flat_mpl",
            "tags": ["line", "png", "linear", "4series", "legend_outside"],
            "series": [
                {"name": "Batch 1", "plot_type": "line", "meta_type": "line", "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": x50, "y": 100.0 - 0.25 * x50, "lw": 1.8},
                {"name": "Batch 2", "plot_type": "line", "meta_type": "line", "plot_color": "#d62728", "meta_color": "#d62728", "x": x50, "y": 98.0 - 0.55 * x50, "lw": 1.8},
                {"name": "Batch 3", "plot_type": "line", "meta_type": "line", "plot_color": "#2ca02c", "meta_color": "#2ca02c", "x": x50, "y": 96.0 - 0.85 * x50, "lw": 1.8},
                {"name": "Batch 4", "plot_type": "line", "meta_type": "line", "plot_color": "#9467bd", "meta_color": "tab:purple", "x": x50, "y": 94.0 - 1.02 * x50, "lw": 1.8},
            ],
        },
        # 04: Log y-axis, 2 curves, PNG 150 dpi
        {
            "id": "c04_log_y_two_lines",
            "title": "Log-Scale Leakage Current",
            "xlabel": "Voltage (V)",
            "ylabel": "Current Density (A/cm2)",
            "xlim": (0.0, 10.0),
            "ylim": (1e-4, 1e1),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [1e-4, 1e-3, 1e-2, 1e-1, 1e0, 1e1],
            "y_type": "log",
            "dpi": 150,
            "fmt": "png",
            "grid": True,
            "legend_loc": "inside",
            "legend_pos": "lower right",
            "meta_style": "canonical",
            "tags": ["line", "png", "log"],
            "series": [
                {"name": "Device A", "plot_type": "line", "meta_type": "line", "plot_color": "#d62728", "meta_color": "tab:red", "x": x100, "y": 2e-4 * np.exp(0.95 * x100), "lw": 2.2},
                {"name": "Device B", "plot_type": "line", "meta_type": "line", "plot_color": "#1f77b4", "meta_color": "tab:blue", "x": x100, "y": 1.5e-3 * np.exp(0.45 * x100), "lw": 2.2},
            ],
        },
        # 05: Log y-axis, camel_axes meta, no top/right spines
        {
            "id": "c05_log_y_open_frame",
            "title": "Exponential Decay (Open Frame)",
            "xlabel": "Time (s)",
            "ylabel": "Signal Intensity",
            "xlim": (0.0, 50.0),
            "ylim": (1e-2, 1e2),
            "xticks": [0, 10, 20, 30, 40, 50],
            "yticks": [1e-2, 1e-1, 1e0, 1e1, 1e2],
            "y_type": "log",
            "top_right_spines": False,
            "dpi": 120,
            "fmt": "png",
            "grid": False,
            "legend_loc": "inside",
            "meta_style": "camel_axes",
            "tags": ["line", "png", "log", "open_frame"],
            "series": [
                {"name": "Fast Decay", "plot_type": "line", "meta_type": "line", "plot_color": "#2ca02c", "meta_color": "#2ca02c", "x": x50, "y": 80.0 * np.exp(-0.15 * x50) + 0.02, "lw": 2.0},
                {"name": "Slow Decay", "plot_type": "line", "meta_type": "line", "plot_color": "#ff7f0e", "meta_color": "#ff7f0e", "x": x50, "y": 40.0 * np.exp(-0.045 * x50), "lw": 2.0},
            ],
        },
        # 06: Fraction y-axis (box height ratio [0, 1], hidden y ticks)
        {
            "id": "c06_fraction_y_box_height",
            "title": "Normalized Spectrum (Box Height Fraction)",
            "xlabel": "2-Theta (deg)",
            "ylabel": "Relative Intensity (box fraction)",
            "xlim": (0.0, 50.0),
            "ylim": (0.0, 1.0),
            "xticks": [0, 10, 20, 30, 40, 50],
            "yticks": [],
            "hide_y_ticks": True,
            "y_type": "fraction",
            "meta_y_min": None,
            "meta_y_max": None,
            "dpi": 120,
            "fmt": "png",
            "grid": False,
            "legend_loc": "inside",
            "meta_style": "canonical",
            "tags": ["line", "png", "fraction"],
            "series": [
                {"name": "Spectrum 1", "plot_type": "line", "meta_type": "line", "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": x50, "y": 0.15 + 0.72 * np.exp(-((x50 - 18.0) ** 2) / 14.0) + 0.42 * np.exp(-((x50 - 36.0) ** 2) / 22.0), "lw": 2.0},
                {"name": "Spectrum 2", "plot_type": "line", "meta_type": "line", "plot_color": "#d62728", "meta_color": "#d62728", "x": x50, "y": 0.08 + 0.55 * np.exp(-((x50 - 28.0) ** 2) / 30.0), "lw": 2.0},
            ],
        },
        # 07: Fraction y-axis scaled to [0, 100], flat_mpl meta
        {
            "id": "c07_fraction_y_percent",
            "title": "Relative Transmittance (% of Box Height)",
            "xlabel": "Wavenumber Index",
            "ylabel": "Transmittance (%)",
            "xlim": (0.0, 10.0),
            "ylim": (0.0, 100.0),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [],
            "hide_y_ticks": True,
            "y_type": "fraction",
            "meta_y_min": 0.0,
            "meta_y_max": 100.0,
            "dpi": 150,
            "fmt": "png",
            "grid": False,
            "legend_loc": "inside",
            "legend_pos": "lower left",
            "meta_style": "flat_mpl",
            "tags": ["line", "png", "fraction"],
            "series": [
                {"name": "Film A", "plot_type": "line", "meta_type": "line", "plot_color": "#9467bd", "meta_color": "#9467bd", "x": x100, "y": 88.0 - 55.0 * np.exp(-((x100 - 4.5) ** 2) / 1.8), "lw": 2.2},
            ],
        },
        # 08: Grouped bar chart (2 series, 6 categories)
        {
            "id": "c08_grouped_bar_two",
            "title": "Yield Comparison by Catalyst",
            "xlabel": "Condition ID",
            "ylabel": "Yield (%)",
            "xlim": (0.0, 7.0),
            "ylim": (0.0, 100.0),
            "xticks": [1, 2, 3, 4, 5, 6],
            "yticks": [0, 20, 40, 60, 80, 100],
            "dpi": 120,
            "fmt": "png",
            "grid": True,
            "legend_loc": "inside",
            "legend_pos": "upper left",
            "meta_style": "canonical",
            "tags": ["bar", "png", "linear", "grouped"],
            "series": [
                {"name": "Control", "plot_type": "bar", "meta_type": "bar", "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": np.array([1, 2, 3, 4, 5, 6]) - 0.18, "y": np.array([32.0, 48.0, 41.0, 55.0, 63.0, 49.0]), "bar_w": 0.32},
                {"name": "Treated", "plot_type": "bar", "meta_type": "bar", "plot_color": "#ff7f0e", "meta_color": "#ff7f0e", "x": np.array([1, 2, 3, 4, 5, 6]) + 0.18, "y": np.array([58.0, 74.0, 69.0, 86.0, 91.0, 78.0]), "bar_w": 0.32},
            ],
        },
        # 09: Grouped bar chart (3 series, 5 categories, camel_axes meta)
        {
            "id": "c09_grouped_bar_three",
            "title": "Three-Method Throughput",
            "xlabel": "Dataset",
            "ylabel": "Score",
            "xlim": (0.2, 5.8),
            "ylim": (0.0, 1.0),
            "xticks": [1, 2, 3, 4, 5],
            "yticks": [0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
            "dpi": 150,
            "fmt": "png",
            "grid": False,
            "legend_loc": "outside",
            "meta_style": "camel_axes",
            "tags": ["bar", "png", "linear", "grouped", "3series"],
            "series": [
                {"name": "Baseline", "plot_type": "bar", "meta_type": "column", "plot_color": "#1f77b4", "meta_color": "tab:blue", "x": np.array([1, 2, 3, 4, 5]) - 0.25, "y": np.array([0.42, 0.55, 0.38, 0.61, 0.49]), "bar_w": 0.22},
                {"name": "Method X", "plot_type": "bar", "meta_type": "column", "plot_color": "#2ca02c", "meta_color": "tab:green", "x": np.array([1, 2, 3, 4, 5]), "y": np.array([0.68, 0.72, 0.64, 0.79, 0.75]), "bar_w": 0.22},
                {"name": "Method Y", "plot_type": "bar", "meta_type": "column", "plot_color": "#d62728", "meta_color": "tab:red", "x": np.array([1, 2, 3, 4, 5]) + 0.25, "y": np.array([0.84, 0.89, 0.81, 0.93, 0.87]), "bar_w": 0.22},
            ],
        },
        # 10: Single bar chart with negative & positive values
        {
            "id": "c10_bar_signed_values",
            "title": "Enthalpy Change Across Samples",
            "xlabel": "Sample Index",
            "ylabel": "Delta H (kJ/mol)",
            "xlim": (0.0, 7.0),
            "ylim": (-40.0, 60.0),
            "xticks": [1, 2, 3, 4, 5, 6],
            "yticks": [-40, -20, 0, 20, 40, 60],
            "dpi": 120,
            "fmt": "png",
            "grid": True,
            "legend_loc": "inside",
            "legend_pos": "upper right",
            "meta_style": "canonical",
            "tags": ["bar", "png", "linear", "signed"],
            "series": [
                {"name": "Delta H", "plot_type": "bar", "meta_type": "bar", "plot_color": "#2ca02c", "meta_color": "#2ca02c", "x": np.array([1, 2, 3, 4, 5, 6]), "y": np.array([25.0, -18.0, 42.0, -29.0, 35.0, 14.0]), "bar_w": 0.45},
            ],
        },
        # 11: Stem plot with circular markers (ax.stem)
        {
            "id": "c11_stem_with_markers",
            "title": "Discrete Spectral Lines (Stem + Marker)",
            "xlabel": "m/z",
            "ylabel": "Intensity",
            "xlim": (0.0, 100.0),
            "ylim": (0.0, 100.0),
            "xticks": [0, 20, 40, 60, 80, 100],
            "yticks": [0, 20, 40, 60, 80, 100],
            "dpi": 120,
            "fmt": "png",
            "grid": False,
            "legend_loc": "inside",
            "meta_style": "canonical",
            "tags": ["stem", "png", "linear"],
            "series": [
                {"name": "Ion Peaks", "plot_type": "stem", "meta_type": "stem", "with_marker": True, "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": np.array([12.0, 25.0, 39.0, 54.0, 68.0, 83.0, 92.0]), "y": np.array([28.0, 84.0, 45.0, 92.0, 37.0, 66.0, 22.0]), "lw": 1.8},
            ],
        },
        # 12: Stem / vlines without markers (2 series, thin vertical sticks)
        {
            "id": "c12_vlines_two_series",
            "title": "Stick Spectrum Comparison",
            "xlabel": "Energy (eV)",
            "ylabel": "Oscillator Strength",
            "xlim": (0.0, 10.0),
            "ylim": (0.0, 1.0),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
            "dpi": 150,
            "fmt": "png",
            "grid": True,
            "legend_loc": "inside",
            "meta_style": "flat_mpl",
            "tags": ["stem", "png", "linear", "vlines"],
            "series": [
                {"name": "Calc", "plot_type": "stem", "meta_type": "vline", "with_marker": False, "plot_color": "#d62728", "meta_color": "#d62728", "x": np.array([1.5, 3.2, 5.1, 7.0, 8.6]), "y": np.array([0.45, 0.82, 0.35, 0.74, 0.52]), "lw": 2.2},
                {"name": "Exp", "plot_type": "stem", "meta_type": "vline", "with_marker": False, "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": np.array([2.2, 4.1, 6.0, 7.8, 9.2]), "y": np.array([0.62, 0.48, 0.88, 0.41, 0.30]), "lw": 2.2},
            ],
        },
        # 13: Dashed & dash-dot lines
        {
            "id": "c13_dashed_lines",
            "title": "Dashed Model Curves",
            "xlabel": "Temperature (K)",
            "ylabel": "Conductivity (S/m)",
            "xlim": (0.0, 50.0),
            "ylim": (0.0, 10.0),
            "xticks": [0, 10, 20, 30, 40, 50],
            "yticks": [0, 2, 4, 6, 8, 10],
            "dpi": 150,
            "fmt": "png",
            "grid": False,
            "legend_loc": "inside",
            "legend_pos": "upper left",
            "meta_style": "canonical",
            "tags": ["line", "png", "dashed"],
            "series": [
                {"name": "Theory A", "plot_type": "line", "meta_type": "line", "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": x50, "y": 1.2 + 0.14 * x50 + 0.8 * np.sin(0.15 * x50), "lw": 2.0, "ls": "--"},
                {"name": "Theory B", "plot_type": "line", "meta_type": "line", "plot_color": "#d62728", "meta_color": "#d62728", "x": x50, "y": 8.5 - 0.11 * x50, "lw": 2.0, "ls": "-."},
            ],
        },
        # 14: Lines with markers
        {
            "id": "c14_lines_with_markers",
            "title": "Experimental Curves with Markers",
            "xlabel": "Pressure (bar)",
            "ylabel": "Capacity (cm3/g)",
            "xlim": (0.0, 10.0),
            "ylim": (0.0, 250.0),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [0, 50, 100, 150, 200, 250],
            "dpi": 120,
            "fmt": "png",
            "grid": True,
            "legend_loc": "inside",
            "legend_pos": "lower right",
            "meta_style": "camel_axes",
            "tags": ["line", "png", "markers"],
            "series": [
                {"name": "MOF-1", "plot_type": "line", "meta_type": "line", "plot_color": "#2ca02c", "meta_color": "#2ca02c", "x": x100, "y": 210.0 * (x100 / (1.8 + x100)), "lw": 1.8, "marker": "o", "ms": 5, "markevery": 15},
                {"name": "MOF-2", "plot_type": "line", "meta_type": "line", "plot_color": "#9467bd", "meta_color": "#9467bd", "x": x100, "y": 145.0 * (x100 / (2.5 + x100)), "lw": 1.8, "marker": "s", "ms": 5, "markevery": 15},
            ],
        },
        # 15: No top/right spines, linear, no grid
        {
            "id": "c15_no_top_right_spines",
            "title": "Minimal Axis Style",
            "xlabel": "Dose (mg/kg)",
            "ylabel": "Response (%)",
            "xlim": (-5.0, 5.0),
            "ylim": (-1.5, 1.5),
            "xticks": [-5, -2.5, 0, 2.5, 5],
            "yticks": [-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5],
            "top_right_spines": False,
            "dpi": 120,
            "fmt": "png",
            "grid": False,
            "legend_loc": "inside",
            "legend_pos": "upper left",
            "meta_style": "canonical",
            "tags": ["line", "png", "open_frame"],
            "series": [
                {"name": "Sigmoid", "plot_type": "line", "meta_type": "line", "plot_color": "#d62728", "meta_color": "#d62728", "x": x_neg, "y": np.tanh(0.75 * x_neg), "lw": 2.2},
                {"name": "Cosine", "plot_type": "line", "meta_type": "line", "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": x_neg, "y": 0.85 * np.cos(0.7 * x_neg), "lw": 2.2},
            ],
        },
        # 16: Low DPI = 72, thin linewidth = 1.2
        {
            "id": "c16_low_dpi_72_thin",
            "title": "Low Resolution Curve (72 DPI)",
            "xlabel": "Time (ms)",
            "ylabel": "Amplitude",
            "xlim": (0.0, 10.0),
            "ylim": (0.0, 10.0),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [0, 2, 4, 6, 8, 10],
            "dpi": 72,
            "fmt": "png",
            "grid": False,
            "legend_loc": "inside",
            "meta_style": "canonical",
            "tags": ["line", "png", "dpi72", "thin"],
            "series": [
                {"name": "Thin Blue", "plot_type": "line", "meta_type": "line", "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": x100, "y": 1.5 + 0.72 * x100, "lw": 1.2},
                {"name": "Thin Red", "plot_type": "line", "meta_type": "line", "plot_color": "#d62728", "meta_color": "#d62728", "x": x100, "y": 8.2 - 0.55 * x100, "lw": 1.2},
            ],
        },
        # 17: High DPI = 200, thick linewidth = 3.0
        {
            "id": "c17_high_dpi_200_thick",
            "title": "High Resolution Thick Curves (200 DPI)",
            "xlabel": "Frequency (Hz)",
            "ylabel": "Gain (dB)",
            "xlim": (0.0, 50.0),
            "ylim": (-20.0, 20.0),
            "xticks": [0, 10, 20, 30, 40, 50],
            "yticks": [-20, -10, 0, 10, 20],
            "dpi": 200,
            "fmt": "png",
            "grid": True,
            "legend_loc": "inside",
            "meta_style": "flat_mpl",
            "tags": ["line", "png", "dpi200", "thick"],
            "series": [
                {"name": "Filter A", "plot_type": "line", "meta_type": "line", "plot_color": "#ff7f0e", "meta_color": "#ff7f0e", "x": x50, "y": 14.0 * np.sin(0.14 * x50), "lw": 3.0},
                {"name": "Filter B", "plot_type": "line", "meta_type": "line", "plot_color": "#17becf", "meta_color": "tab:cyan", "x": x50, "y": -12.0 + 0.55 * x50, "lw": 3.0},
            ],
        },
        # 18: Similar colors (tab:blue vs navy)
        {
            "id": "c18_similar_colors_blues",
            "title": "Similar Blue Hues Separation",
            "xlabel": "Distance (mm)",
            "ylabel": "Flux",
            "xlim": (0.0, 10.0),
            "ylim": (0.0, 100.0),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [0, 20, 40, 60, 80, 100],
            "dpi": 150,
            "fmt": "png",
            "grid": True,
            "legend_loc": "inside",
            "legend_pos": "upper right",
            "meta_style": "canonical",
            "tags": ["line", "png", "similar_colors"],
            "series": [
                {"name": "Tab Blue", "plot_type": "line", "meta_type": "line", "plot_color": "#1f77b4", "meta_color": "tab:blue", "x": x100, "y": 25.0 + 6.0 * x100, "lw": 2.2},
                {"name": "Navy", "plot_type": "line", "meta_type": "line", "plot_color": "#000080", "meta_color": "navy", "x": x100, "y": 78.0 - 5.2 * x100 + 8.0 * np.sin(0.8 * x100), "lw": 2.2},
            ],
        },
        # 19: Black series + red series
        {
            "id": "c19_black_and_red_series",
            "title": "Black Reference Curve with Sample",
            "xlabel": "Step",
            "ylabel": "Loss",
            "xlim": (0.0, 10.0),
            "ylim": (0.0, 5.0),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [0, 1, 2, 3, 4, 5],
            "dpi": 120,
            "fmt": "png",
            "grid": False,
            "legend_loc": "inside",
            "meta_style": "canonical",
            "tags": ["line", "png", "black_series"],
            "series": [
                {"name": "Reference", "plot_type": "line", "meta_type": "line", "plot_color": "#000000", "meta_color": "black", "x": x100, "y": 4.2 * np.exp(-0.32 * x100) + 0.4, "lw": 2.2},
                {"name": "Modified", "plot_type": "line", "meta_type": "line", "plot_color": "#d62728", "meta_color": "#d62728", "x": x100, "y": 3.5 * np.exp(-0.55 * x100) + 0.3, "lw": 2.2},
            ],
        },
        # 20: JPEG quality 95 (2 curves)
        {
            "id": "c20_jpg_q95_lines",
            "title": "JPEG High Quality (q=95)",
            "xlabel": "Time (min)",
            "ylabel": "Concentration (mM)",
            "xlim": (0.0, 10.0),
            "ylim": (0.0, 10.0),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [0, 2, 4, 6, 8, 10],
            "dpi": 120,
            "fmt": "jpg",
            "jpg_quality": 95,
            "grid": True,
            "legend_loc": "inside",
            "meta_style": "canonical",
            "tags": ["line", "jpg", "q95"],
            "series": [
                {"name": "Species X", "plot_type": "line", "meta_type": "line", "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": x100, "y": 8.5 * (1.0 - np.exp(-0.4 * x100)) + 0.5, "lw": 2.0},
                {"name": "Species Y", "plot_type": "line", "meta_type": "line", "plot_color": "#2ca02c", "meta_color": "#2ca02c", "x": x100, "y": 9.0 * np.exp(-0.3 * x100) + 0.3, "lw": 2.0},
            ],
        },
        # 21: JPEG quality 85 (log y-axis)
        {
            "id": "c21_jpg_q85_log",
            "title": "JPEG Medium Quality Log Plot (q=85)",
            "xlabel": "Cycle",
            "ylabel": "Error",
            "xlim": (0.0, 50.0),
            "ylim": (1e-3, 1e1),
            "xticks": [0, 10, 20, 30, 40, 50],
            "yticks": [1e-3, 1e-2, 1e-1, 1e0, 1e1],
            "y_type": "log",
            "dpi": 120,
            "fmt": "jpg",
            "jpg_quality": 85,
            "grid": True,
            "legend_loc": "inside",
            "meta_style": "camel_axes",
            "tags": ["line", "jpg", "q85", "log"],
            "series": [
                {"name": "Train", "plot_type": "line", "meta_type": "line", "plot_color": "#d62728", "meta_color": "#d62728", "x": x50, "y": 6.0 * np.exp(-0.14 * x50) + 2e-3, "lw": 2.2},
                {"name": "Val", "plot_type": "line", "meta_type": "line", "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": x50, "y": 5.0 * np.exp(-0.08 * x50) + 2e-2, "lw": 2.2},
            ],
        },
        # 22: JPEG quality 60 (heavy compression)
        {
            "id": "c22_jpg_q60_compressed",
            "title": "JPEG Heavy Compression (q=60)",
            "xlabel": "Position (cm)",
            "ylabel": "Temperature (C)",
            "xlim": (0.0, 10.0),
            "ylim": (20.0, 100.0),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [20, 40, 60, 80, 100],
            "dpi": 120,
            "fmt": "jpg",
            "jpg_quality": 60,
            "grid": False,
            "legend_loc": "inside",
            "legend_pos": "lower right",
            "meta_style": "flat_mpl",
            "tags": ["line", "jpg", "q60"],
            "series": [
                {"name": "Probe 1", "plot_type": "line", "meta_type": "line", "plot_color": "#ff7f0e", "meta_color": "tab:orange", "x": x100, "y": 30.0 + 55.0 * np.sin(0.28 * x100) ** 2, "lw": 2.4},
                {"name": "Probe 2", "plot_type": "line", "meta_type": "line", "plot_color": "#9467bd", "meta_color": "tab:purple", "x": x100, "y": 28.0 + 4.8 * x100, "lw": 2.4},
            ],
        },
        # 23: JPEG quality 85 grouped bar chart
        {
            "id": "c23_jpg_q85_bars",
            "title": "JPEG Grouped Bars (q=85)",
            "xlabel": "Group",
            "ylabel": "Efficiency (%)",
            "xlim": (0.0, 6.0),
            "ylim": (0.0, 100.0),
            "xticks": [1, 2, 3, 4, 5],
            "yticks": [0, 20, 40, 60, 80, 100],
            "dpi": 120,
            "fmt": "jpg",
            "jpg_quality": 85,
            "grid": True,
            "legend_loc": "inside",
            "meta_style": "canonical",
            "tags": ["bar", "jpg", "q85", "grouped"],
            "series": [
                {"name": "Old", "plot_type": "bar", "meta_type": "bar", "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": np.array([1, 2, 3, 4, 5]) - 0.17, "y": np.array([45.0, 52.0, 61.0, 48.0, 57.0]), "bar_w": 0.30},
                {"name": "New", "plot_type": "bar", "meta_type": "bar", "plot_color": "#d62728", "meta_color": "#d62728", "x": np.array([1, 2, 3, 4, 5]) + 0.17, "y": np.array([72.0, 81.0, 85.0, 77.0, 89.0]), "bar_w": 0.30},
            ],
        },
        # 24: Curve with deliberate wide missing gap (NaN gap > 12% width)
        {
            "id": "c24_gapped_curve",
            "title": "Signal with Sensor Dropout Gap",
            "xlabel": "Time (s)",
            "ylabel": "Voltage (mV)",
            "xlim": (0.0, 10.0),
            "ylim": (0.0, 10.0),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [0, 2, 4, 6, 8, 10],
            "dpi": 120,
            "fmt": "png",
            "grid": False,
            "legend_loc": "inside",
            "meta_style": "canonical",
            "tags": ["line", "png", "gap"],
            "series": [
                {
                    "name": "Channel 1",
                    "plot_type": "line",
                    "meta_type": "line",
                    "plot_color": "#2ca02c",
                    "meta_color": "#2ca02c",
                    "x": x100,
                    "y": np.where((x100 > 4.0) & (x100 < 5.8), np.nan, 2.0 + 0.65 * x100 + 0.8 * np.sin(1.2 * x100)),
                    "lw": 2.2,
                },
            ],
        },
        # 25: Scatter plot (2 series)
        {
            "id": "c25_scatter_two",
            "title": "Two-Group Scatter",
            "xlabel": "Feature X",
            "ylabel": "Feature Y",
            "xlim": (0.0, 10.0),
            "ylim": (0.0, 10.0),
            "xticks": [0, 2, 4, 6, 8, 10],
            "yticks": [0, 2, 4, 6, 8, 10],
            "dpi": 120,
            "fmt": "png",
            "grid": True,
            "legend_loc": "inside",
            "meta_style": "canonical",
            "tags": ["scatter", "png"],
            "series": [
                {"name": "Cluster A", "plot_type": "scatter", "meta_type": "scatter", "plot_color": "#1f77b4", "meta_color": "#1f77b4", "x": np.array([1.2, 2.1, 3.0, 4.1, 5.2, 6.0]), "y": np.array([2.2, 3.4, 4.1, 5.5, 6.2, 7.1]), "s": 42},
                {"name": "Cluster B", "plot_type": "scatter", "meta_type": "scatter", "plot_color": "#d62728", "meta_color": "#d62728", "x": np.array([2.5, 3.8, 5.0, 6.5, 7.8, 8.9]), "y": np.array([1.5, 2.0, 2.8, 3.3, 4.1, 4.9]), "s": 42},
            ],
        },
    ]
    return configs


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate synthetic curve/bar/stem benchmark cases.")
    parser.add_argument("--out", required=True, help="Output directory for generated benchmark cases")
    parser.add_argument("--only", default=None, help="Generate only the specified case id (e.g. 'example')")
    args = parser.parse_args()

    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    configs = build_all_configs()
    if args.only:
        configs = [c for c in configs if c["id"] == args.only]
        if not configs:
            raise SystemExit(f"Case id '{args.only}' not found.")

    manifest = []
    for cfg in configs:
        manifest.append(render_case(out_root, cfg))

    if not args.only:
        (out_root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {len(manifest)} benchmark case(s) in {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
