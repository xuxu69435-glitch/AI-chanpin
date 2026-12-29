#!/usr/bin/env python3
"""
digitize.py - Pure-Python curve/bar/stem image digitizer and editable SVG redrawer.

CLI:
    python3 digitize.py <image> <meta.json> <outdir> [--case /input/case.json] [--inspect-meta] [--debug] [--tol FLOAT]
    python3 digitize.py --inspect-meta <meta.json>

Core algorithm uses Python 3 standard library only.
Pillow is used opportunistically for image decoding (PNG/JPG/etc.); when Pillow is
unavailable, a built-in pure-Python PNG decoder handles 8-bit non-interlaced PNGs
(RGB, RGBA, Grayscale, Grayscale+Alpha, Palette).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import statistics
import struct
import sys
import time
import traceback
import xml.sax.saxutils as saxutils
import zlib
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCRIPT_VERSION = "1.0.0"

# Matplotlib tab10 / C0-C9 palette + common CSS/matplotlib named colors
TAB10_HEX = [
    "#1f77b4",  # C0 / tab:blue
    "#ff7f0e",  # C1 / tab:orange
    "#2ca02c",  # C2 / tab:green
    "#d62728",  # C3 / tab:red
    "#9467bd",  # C4 / tab:purple
    "#8c564b",  # C5 / tab:brown
    "#e377c2",  # C6 / tab:pink
    "#7f7f7f",  # C7 / tab:gray
    "#bcbd22",  # C8 / tab:olive
    "#17becf",  # C9 / tab:cyan
]

NAMED_COLORS: Dict[str, str] = {
    # Matplotlib single-letter codes
    "b": "#0000ff",
    "g": "#008000",
    "r": "#ff0000",
    "c": "#00bfbf",
    "m": "#bf00bf",
    "y": "#bfbf00",
    "k": "#000000",
    "w": "#ffffff",
    # Matplotlib tab10
    "tab:blue": "#1f77b4",
    "tab:orange": "#ff7f0e",
    "tab:green": "#2ca02c",
    "tab:red": "#d62728",
    "tab:purple": "#9467bd",
    "tab:brown": "#8c564b",
    "tab:pink": "#e377c2",
    "tab:gray": "#7f7f7f",
    "tab:grey": "#7f7f7f",
    "tab:olive": "#bcbd22",
    "tab:cyan": "#17becf",
    # Matplotlib C0..C9
    **{f"c{i}": TAB10_HEX[i] for i in range(10)},
    # CSS / common scientific plot color names
    "black": "#000000",
    "white": "#ffffff",
    "red": "#ff0000",
    "green": "#008000",
    "blue": "#0000ff",
    "yellow": "#ffff00",
    "cyan": "#00ffff",
    "aqua": "#00ffff",
    "magenta": "#ff00ff",
    "fuchsia": "#ff00ff",
    "orange": "#ffa500",
    "purple": "#800080",
    "brown": "#a52a2a",
    "pink": "#ffc0cb",
    "gray": "#808080",
    "grey": "#808080",
    "darkgray": "#a9a9a9",
    "darkgrey": "#a9a9a9",
    "dimgray": "#696969",
    "dimgrey": "#696969",
    "lightgray": "#d3d3d3",
    "lightgrey": "#d3d3d3",
    "silver": "#c0c0c0",
    "navy": "#000080",
    "darkblue": "#00008b",
    "mediumblue": "#0000cd",
    "royalblue": "#4169e1",
    "steelblue": "#4682b4",
    "dodgerblue": "#1e90ff",
    "deepskyblue": "#00bfff",
    "skyblue": "#87ceeb",
    "teal": "#008080",
    "darkcyan": "#008b8b",
    "turquoise": "#40e0d0",
    "darkgreen": "#006400",
    "forestgreen": "#228b22",
    "seagreen": "#2e8b57",
    "mediumseagreen": "#3cb371",
    "limegreen": "#32cd32",
    "lime": "#00ff00",
    "olive": "#808000",
    "darkred": "#8b0000",
    "firebrick": "#b22222",
    "crimson": "#dc143c",
    "indianred": "#cd5c5c",
    "salmon": "#fa8072",
    "coral": "#ff7f50",
    "tomato": "#ff6347",
    "orangered": "#ff4500",
    "darkorange": "#ff8c00",
    "gold": "#ffd700",
    "goldenrod": "#daa520",
    "darkgoldenrod": "#b8860b",
    "chocolate": "#d2691e",
    "sienna": "#a0522d",
    "saddlebrown": "#8b4513",
    "maroon": "#800000",
    "indigo": "#4b0082",
    "darkviolet": "#9400d3",
    "blueviolet": "#8a2be2",
    "mediumpurple": "#9370db",
    "violet": "#ee82ee",
    "orchid": "#da70d6",
    "deeppink": "#ff1493",
    "hotpink": "#ff69b4",
    "slategray": "#708090",
    "slategrey": "#708090",
    "darkslategray": "#2f4f4f",
    "darkslategrey": "#2f4f4f",
    # Chinese basic color names
    "红": "#d62728",
    "红色": "#d62728",
    "蓝": "#1f77b4",
    "蓝色": "#1f77b4",
    "深蓝": "#000080",
    "绿": "#2ca02c",
    "绿色": "#2ca02c",
    "橙": "#ff7f0e",
    "橙色": "#ff7f0e",
    "紫": "#9467bd",
    "紫色": "#9467bd",
    "黑": "#000000",
    "黑色": "#000000",
    "灰": "#7f7f7f",
    "灰色": "#7f7f7f",
    "青": "#17becf",
    "青色": "#17becf",
    "棕": "#8c564b",
    "棕色": "#8c564b",
    "粉": "#e377c2",
    "粉色": "#e377c2",
    "黄": "#bcbd22",
    "黄色": "#bcbd22",
}


# ---------------------------------------------------------------------------
# Color helpers
# ---------------------------------------------------------------------------


def rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    r, g, b = (max(0, min(255, int(round(c)))) for c in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def hex_to_rgb(h: str) -> Tuple[int, int, int]:
    s = h.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    elif len(s) == 8:
        s = s[:6]
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def parse_color(val: Any) -> Optional[str]:
    """Parse hex, rgb()/rgba(), [r,g,b] (0-1 or 0-255), or named color to '#rrggbb'."""
    if val is None:
        return None
    if isinstance(val, (list, tuple)) and len(val) >= 3:
        try:
            nums = [float(val[0]), float(val[1]), float(val[2])]
            if all(0.0 <= c <= 1.0 for c in nums) and any(0.0 < c < 1.0 for c in nums):
                nums = [c * 255.0 for c in nums]
            elif all(0.0 <= c <= 1.0 for c in nums) and all(isinstance(x, float) for x in val[:3]):
                nums = [c * 255.0 for c in nums]
            return rgb_to_hex((int(round(nums[0])), int(round(nums[1])), int(round(nums[2]))))
        except Exception:
            return None
    if isinstance(val, dict):
        if all(k in val for k in ("r", "g", "b")):
            return parse_color([val["r"], val["g"], val["b"]])
        if "hex" in val:
            return parse_color(val["hex"])
        return None
    if not isinstance(val, str):
        return None
    s = val.strip()
    if not s:
        return None
    low = s.lower().replace(" ", "")
    if low in NAMED_COLORS:
        return NAMED_COLORS[low]
    if s in NAMED_COLORS:
        return NAMED_COLORS[s]
    m = re.fullmatch(r"#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})", low)
    if m:
        hx = m.group(1)
        if len(hx) == 3:
            hx = "".join(ch * 2 for ch in hx)
        elif len(hx) == 8:
            hx = hx[:6]
        return f"#{hx.lower()}"
    m_rgb = re.fullmatch(r"rgba?\(([^)]+)\)", low)
    if m_rgb:
        parts = m_rgb.group(1).split(",")
        if len(parts) >= 3:
            try:
                nums = []
                for p in parts[:3]:
                    if p.endswith("%"):
                        nums.append(float(p[:-1]) * 2.55)
                    else:
                        nums.append(float(p))
                if all(0.0 <= c <= 1.0 for c in nums) and any("." in p for p in parts[:3]):
                    nums = [c * 255.0 for c in nums]
                return rgb_to_hex((int(round(nums[0])), int(round(nums[1])), int(round(nums[2]))))
            except Exception:
                return None
    return None


def parse_number(val: Any) -> Optional[float]:
    """Parse float including scientific notation and 10^k / 10**k strings."""
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        if math.isfinite(val):
            return float(val)
        return None
    if isinstance(val, dict):
        for k in ("value", "val", "num", "number"):
            if k in val:
                return parse_number(val[k])
        return None
    if not isinstance(val, str):
        return None
    s = val.strip().replace("−", "-").replace("–", "-").replace(",", "")
    if not s:
        return None
    # Strip LaTeX math wrappers
    s = s.strip("$")
    # Handle 10^{n} or 10^n or 10**n
    m = re.fullmatch(r"10\s*(?:\^|\*\*)\s*\{?\s*([+-]?\d+(?:\.\d+)?)\s*\}?", s)
    if m:
        return 10.0 ** float(m.group(1))
    # Handle a x 10^{n}
    m2 = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)\s*(?:×|x|\*|\\times)\s*10\s*(?:\^|\*\*)\s*\{?\s*([+-]?\d+(?:\.\d+)?)\s*\}?", s)
    if m2:
        return float(m2.group(1)) * (10.0 ** float(m2.group(2)))
    # Handle percentage
    if s.endswith("%"):
        try:
            return float(s[:-1])
        except ValueError:
            return None
    try:
        v = float(s)
        return v if math.isfinite(v) else None
    except ValueError:
        return None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Pure-Python PNG decoder + optional Pillow loader
# ---------------------------------------------------------------------------


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_png_pure_python(path: Path) -> Tuple[int, int, bytes]:
    """
    Pure-Python 8-bit non-interlaced PNG decoder returning (width, height, rgb_bytes).
    Supports color types: 0 (Grayscale), 2 (RGB), 3 (Palette), 4 (Gray+Alpha), 6 (RGBA).
    Alpha is composited onto a white (255, 255, 255) background.
    """
    data = path.read_bytes()
    if len(data) < 8 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Not a valid PNG signature")

    pos = 8
    width = height = bit_depth = color_type = interlace = None
    palette: Optional[bytes] = None
    trns: Optional[bytes] = None
    idat_chunks: List[bytes] = []

    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        cdata = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, comp, filt, interlace = struct.unpack(">IIBBBBB", cdata)
            if comp != 0 or filt != 0:
                raise ValueError(f"Unsupported PNG compression/filter method: {comp}/{filt}")
            if interlace != 0:
                raise ValueError("Interlaced PNG is not supported by built-in decoder; install Pillow")
            if bit_depth != 8:
                raise ValueError(f"PNG bit depth {bit_depth} not supported by built-in decoder (only 8-bit); install Pillow")
        elif ctype == b"PLTE":
            palette = cdata
        elif ctype == b"tRNS":
            trns = cdata
        elif ctype == b"IDAT":
            idat_chunks.append(cdata)
        elif ctype == b"IEND":
            break

    if width is None or height is None or color_type is None:
        raise ValueError("Missing IHDR chunk in PNG")

    channels_map = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    if color_type not in channels_map:
        raise ValueError(f"Unsupported PNG color type {color_type}")
    bpp = channels_map[color_type]
    raw = zlib.decompress(b"".join(idat_chunks))
    stride = width * bpp
    expected = height * (stride + 1)
    if len(raw) < expected:
        raise ValueError(f"Truncated PNG image data ({len(raw)} < {expected})")

    out_rgb = bytearray(width * height * 3)
    prev = bytearray(stride)
    cur = bytearray(stride)
    rpos = 0

    for y in range(height):
        ftype = raw[rpos]
        rpos += 1
        row_in = raw[rpos : rpos + stride]
        rpos += stride
        if ftype == 0:
            cur[:] = row_in
        elif ftype == 1:  # Sub
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                cur[i] = (row_in[i] + a) & 0xFF
        elif ftype == 2:  # Up
            for i in range(stride):
                cur[i] = (row_in[i] + prev[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                cur[i] = (row_in[i] + ((a + b) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                cur[i] = (row_in[i] + _paeth(a, b, c)) & 0xFF
        else:
            raise ValueError(f"Unknown PNG filter type {ftype}")

        dst_off = y * width * 3
        if color_type == 2:  # RGB
            out_rgb[dst_off : dst_off + width * 3] = cur
        elif color_type == 6:  # RGBA -> composite on white
            for x in range(width):
                si = x * 4
                di = dst_off + x * 3
                a = cur[si + 3]
                if a == 255:
                    out_rgb[di] = cur[si]
                    out_rgb[di + 1] = cur[si + 1]
                    out_rgb[di + 2] = cur[si + 2]
                elif a == 0:
                    out_rgb[di] = 255
                    out_rgb[di + 1] = 255
                    out_rgb[di + 2] = 255
                else:
                    ia = 255 - a
                    out_rgb[di] = (cur[si] * a + 255 * ia) // 255
                    out_rgb[di + 1] = (cur[si + 1] * a + 255 * ia) // 255
                    out_rgb[di + 2] = (cur[si + 2] * a + 255 * ia) // 255
        elif color_type == 0:  # Grayscale
            for x in range(width):
                v = cur[x]
                di = dst_off + x * 3
                out_rgb[di] = v
                out_rgb[di + 1] = v
                out_rgb[di + 2] = v
        elif color_type == 4:  # Gray + Alpha
            for x in range(width):
                v = cur[x * 2]
                a = cur[x * 2 + 1]
                cval = (v * a + 255 * (255 - a)) // 255
                di = dst_off + x * 3
                out_rgb[di] = cval
                out_rgb[di + 1] = cval
                out_rgb[di + 2] = cval
        elif color_type == 3:  # Palette
            if palette is None:
                raise ValueError("Missing PLTE chunk for palette PNG")
            trns_len = len(trns) if trns else 0
            for x in range(width):
                idx = cur[x]
                pi = idx * 3
                r, g, b = palette[pi], palette[pi + 1], palette[pi + 2]
                di = dst_off + x * 3
                if trns and idx < trns_len and trns[idx] < 255:
                    a = trns[idx]
                    ia = 255 - a
                    out_rgb[di] = (r * a + 255 * ia) // 255
                    out_rgb[di + 1] = (g * a + 255 * ia) // 255
                    out_rgb[di + 2] = (b * a + 255 * ia) // 255
                else:
                    out_rgb[di] = r
                    out_rgb[di + 1] = g
                    out_rgb[di + 2] = b

        prev, cur = cur, prev

    return width, height, bytes(out_rgb)


def load_image_rgb(path: Path) -> Tuple[int, int, bytes, str]:
    """Load image to (width, height, rgb_bytes, decoder_info)."""
    pil_err = None
    try:
        from PIL import Image  # type: ignore

        with Image.open(path) as im:
            if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                rgba = im.convert("RGBA")
                bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                comp = Image.alpha_composite(bg, rgba).convert("RGB")
                w, h = comp.size
                rgb = comp.tobytes()
            else:
                conv = im.convert("RGB")
                w, h = conv.size
                rgb = conv.tobytes()
            import PIL  # type: ignore

            return w, h, rgb, f"pillow-{getattr(PIL, '__version__', 'unknown')}"
    except ImportError:
        pass
    except Exception as exc:
        pil_err = str(exc)

    # Fallback to pure-Python PNG decoder
    head = path.read_bytes()[:8]
    if head == b"\x89PNG\r\n\x1a\n":
        w, h, rgb = decode_png_pure_python(path)
        return w, h, rgb, "builtin-png"
    if pil_err:
        raise RuntimeError(f"Pillow failed to decode image ({pil_err}) and file is not PNG.")
    raise RuntimeError(
        f"Pillow is not installed and input '{path.name}' is not a PNG file (JPEG/other formats require Pillow)."
    )


# ---------------------------------------------------------------------------
# Loose meta.json normalization
# ---------------------------------------------------------------------------


def _first_key(d: Dict[str, Any], keys: Sequence[str]) -> Tuple[Optional[str], Any]:
    for k in keys:
        if k in d and d[k] is not None:
            return k, d[k]
    # Case-insensitive fallback
    lower_map = {str(k).lower(): k for k in d.keys()}
    for k in keys:
        lk = k.lower()
        if lk in lower_map:
            orig = lower_map[lk]
            if d[orig] is not None:
                return orig, d[orig]
    return None, None


def _normalize_axis_type(raw: Any, default: str = "linear") -> str:
    if raw is None:
        return default
    s = str(raw).strip().lower().replace("-", "_").replace(" ", "_")
    if s in ("log", "log10", "logarithmic", "log_10", "logscale", "log_scale", "对数", "对数轴"):
        return "log"
    if s in (
        "fraction",
        "relative",
        "normalized",
        "ratio",
        "axes_fraction",
        "proportion",
        "percent_of_height",
        "height_fraction",
        "relative_height",
        "box_fraction",
        "height_ratio",
        "normalized_height",
        "比例",
        "高度比例",
        "坐标框高度比例",
    ):
        return "fraction"
    if s in ("linear", "lin", "normal", "standard", "线性", "线性轴", ""):
        return "linear"
    return default


def _normalize_series_type(raw: Any, default: str = "line") -> str:
    if raw is None:
        return default
    s = str(raw).strip().lower().replace("-", "_").replace(" ", "_")
    if any(tok in s for tok in ("bar", "column", "hist", "竖棒", "柱")):
        return "bar"
    if any(tok in s for tok in ("stem", "stick", "vline", "spike", "impulse", "竖线", "棒线")):
        return "stem"
    if any(tok in s for tok in ("scatter", "point", "dot", "marker_only", "散点")):
        return "scatter"
    if any(tok in s for tok in ("line", "curve", "plot", "折线", "曲线", "solid", "dashed")):
        return "line"
    return default


def _normalize_axis(
    raw_axis: Any,
    axis_name: str,
    root: Dict[str, Any],
    warnings: List[str],
) -> Dict[str, Any]:
    out: Dict[str, Any] = {
        "label": "",
        "type": "linear",
        "min": None,
        "max": None,
        "ticks": [],
        "tick_labels": [],
    }
    used_axis_keys = set()
    adict: Dict[str, Any] = raw_axis if isinstance(raw_axis, dict) else {}

    # Label
    k, v = _first_key(adict, ("label", "name", "title", "text", "caption"))
    if k:
        used_axis_keys.add(k)
        out["label"] = str(v)
    else:
        rk, rv = _first_key(root, (f"{axis_name}label", f"{axis_name}_label", f"{axis_name}Label", f"{axis_name}_title"))
        if rk:
            out["label"] = str(rv)

    # Type / scale
    k, v = _first_key(adict, ("type", "scale", "mode", "axis_type", "scale_type"))
    if k:
        used_axis_keys.add(k)
        out["type"] = _normalize_axis_type(v)
    else:
        rk, rv = _first_key(root, (f"{axis_name}scale", f"{axis_name}_scale", f"{axis_name}_type", f"{axis_name}Scale", f"{axis_name}Type"))
        if rk:
            out["type"] = _normalize_axis_type(rv)

    # Range / min / max
    k, v = _first_key(adict, ("range", "limits", "lim", f"{axis_name}lim", "bounds", "domain", "extent"))
    if k:
        used_axis_keys.add(k)
        if isinstance(v, (list, tuple)) and len(v) >= 2:
            out["min"] = parse_number(v[0])
            out["max"] = parse_number(v[1])
        elif isinstance(v, dict):
            _, mn = _first_key(v, ("min", "start", "low", "lower", "from"))
            _, mx = _first_key(v, ("max", "end", "high", "upper", "to"))
            out["min"] = parse_number(mn)
            out["max"] = parse_number(mx)
    else:
        rk, rv = _first_key(root, (f"{axis_name}lim", f"{axis_name}_lim", f"{axis_name}_range", f"{axis_name}range", f"{axis_name}_limits"))
        if rk and isinstance(rv, (list, tuple)) and len(rv) >= 2:
            out["min"] = parse_number(rv[0])
            out["max"] = parse_number(rv[1])

    kmin, vmin = _first_key(adict, ("min", "start", "low", "lower", "vmin"))
    if kmin:
        used_axis_keys.add(kmin)
        if out["min"] is None:
            out["min"] = parse_number(vmin)
    kmax, vmax = _first_key(adict, ("max", "end", "high", "upper", "vmax"))
    if kmax:
        used_axis_keys.add(kmax)
        if out["max"] is None:
            out["max"] = parse_number(vmax)

    if out["min"] is None:
        _, rv = _first_key(root, (f"{axis_name}min", f"{axis_name}_min", f"{axis_name}Min"))
        if rv is not None:
            out["min"] = parse_number(rv)
    if out["max"] is None:
        _, rv = _first_key(root, (f"{axis_name}max", f"{axis_name}_max", f"{axis_name}Max"))
        if rv is not None:
            out["max"] = parse_number(rv)

    # Ticks & tick_labels
    k, v = _first_key(adict, ("ticks", "tick_values", "tickValues", "major_ticks", "majorTicks", "values"))
    if k:
        used_axis_keys.add(k)
        raw_ticks = v
    else:
        _, raw_ticks = _first_key(root, (f"{axis_name}ticks", f"{axis_name}_ticks", f"{axis_name}Ticks", f"{axis_name}_tick_values"))

    k_lbl, raw_labels = _first_key(adict, ("tick_labels", "tickLabels", "labels", "major_tick_labels"))
    if k_lbl:
        used_axis_keys.add(k_lbl)
    else:
        _, raw_labels = _first_key(root, (f"{axis_name}tick_labels", f"{axis_name}_tick_labels", f"{axis_name}TickLabels"))

    parsed_ticks: List[float] = []
    derived_labels: List[str] = []
    if isinstance(raw_ticks, (list, tuple)):
        for item in raw_ticks:
            num = parse_number(item)
            if num is not None:
                parsed_ticks.append(num)
                if isinstance(item, dict) and "label" in item:
                    derived_labels.append(str(item["label"]))
                elif isinstance(item, str):
                    derived_labels.append(item)
                else:
                    derived_labels.append(_format_tick_label(num, out["type"]))
    out["ticks"] = parsed_ticks
    if isinstance(raw_labels, (list, tuple)) and len(raw_labels) == len(parsed_ticks):
        out["tick_labels"] = [str(x) for x in raw_labels]
    elif derived_labels:
        out["tick_labels"] = derived_labels

    # Record unknown axis keys as warnings
    known_axis_keys = used_axis_keys | {
        "label", "name", "title", "text", "caption",
        "type", "scale", "mode", "axis_type", "scale_type",
        "range", "limits", "lim", f"{axis_name}lim", "bounds", "domain", "extent",
        "min", "start", "low", "lower", "vmin", "max", "end", "high", "upper", "vmax",
        "ticks", "tick_values", "tickValues", "major_ticks", "majorTicks", "values",
        "tick_labels", "tickLabels", "labels", "major_tick_labels",
        "unit", "units", "grid", "minor_ticks", "format", "position", "direction", "inverted",
    }
    for ak in adict.keys():
        if ak not in known_axis_keys:
            warnings.append(f"meta.{axis_name}_axis: unrecognized key '{ak}' ignored")

    return out


def normalize_meta(raw: Any) -> Tuple[Dict[str, Any], List[str]]:
    warnings: List[str] = []
    if not isinstance(raw, dict):
        raise ValueError("meta.json root must be a JSON object")

    axes_obj = raw.get("axes") if isinstance(raw.get("axes"), dict) else {}
    used_root = set()

    kx, raw_x = _first_key(raw, ("x_axis", "xaxis", "x", "xAxis"))
    if kx:
        used_root.add(kx)
    elif axes_obj:
        _, raw_x = _first_key(axes_obj, ("x", "x_axis", "xaxis", "xAxis"))
        used_root.add("axes")

    ky, raw_y = _first_key(raw, ("y_axis", "yaxis", "y", "yAxis"))
    if ky:
        used_root.add(ky)
    elif axes_obj:
        _, raw_y = _first_key(axes_obj, ("y", "y_axis", "yaxis", "yAxis"))
        used_root.add("axes")

    x_axis = _normalize_axis(raw_x, "x", raw, warnings)
    y_axis = _normalize_axis(raw_y, "y", raw, warnings)

    # Title
    kt, title_val = _first_key(raw, ("title", "chart_title", "figure_title", "name"))
    if kt:
        used_root.add(kt)
    title = str(title_val) if title_val is not None else ""

    # Default chart type
    kct, ct_val = _first_key(raw, ("chart_type", "plot_type", "type", "kind"))
    if kct:
        used_root.add(kct)
    default_stype = _normalize_series_type(ct_val, default="line") if ct_val is not None else "line"

    # Series list
    ks, raw_series = _first_key(raw, ("series", "datasets", "lines", "data_series", "curves", "traces", "bars", "groups"))
    if ks:
        used_root.add(ks)

    series_list: List[Dict[str, Any]] = []
    if isinstance(raw_series, list):
        for idx, item in enumerate(raw_series):
            if isinstance(item, str):
                series_list.append({"name": item, "color": None, "type": default_stype, "color_missing": True})
                warnings.append(f"meta.series[{idx}]: string entry '{item}' has no color; will use auto-cluster fallback")
                continue
            if not isinstance(item, dict):
                warnings.append(f"meta.series[{idx}]: non-object entry skipped")
                continue
            used_s = set()
            kn, nv = _first_key(item, ("name", "label", "id", "title"))
            if kn:
                used_s.add(kn)
            sname = str(nv) if nv is not None else f"Series {idx + 1}"

            kc, cv = _first_key(item, ("color", "colour", "rgb", "hex", "stroke", "fill", "line_color", "bar_color"))
            if kc:
                used_s.add(kc)
            parsed_col = parse_color(cv)
            color_missing = parsed_col is None
            if color_missing:
                warnings.append(f"meta.series[{idx}] ('{sname}'): missing or unparseable color '{cv}'; will use fallback")

            kst, stv = _first_key(item, ("type", "kind", "chart_type", "style", "plot_type", "geometry", "chartType"))
            if kst:
                used_s.add(kst)
            stype = _normalize_series_type(stv, default=default_stype) if stv is not None else default_stype

            for sk in item.keys():
                if sk not in used_s and sk not in ("linestyle", "line_style", "marker", "linewidth", "width", "alpha", "legend", "description", "notes"):
                    warnings.append(f"meta.series[{idx}] ('{sname}'): unrecognized key '{sk}' ignored")

            series_list.append(
                {
                    "name": sname,
                    "color": parsed_col,
                    "type": stype,
                    "color_missing": color_missing,
                }
            )
    elif isinstance(raw_series, dict):
        # Allow mapping {"Series A": "#1f77b4", ...}
        for sname, sval in raw_series.items():
            if isinstance(sval, dict):
                _, cv = _first_key(sval, ("color", "colour", "rgb", "hex"))
                _, stv = _first_key(sval, ("type", "kind", "chart_type", "style"))
                parsed_col = parse_color(cv)
                stype = _normalize_series_type(stv, default=default_stype) if stv is not None else default_stype
            else:
                parsed_col = parse_color(sval)
                stype = default_stype
            series_list.append(
                {
                    "name": str(sname),
                    "color": parsed_col,
                    "type": stype,
                    "color_missing": parsed_col is None,
                }
            )

    known_root = {
        "axes",
        "case_id",
        "id",
        "image",
        "image_path",
        "legend",
        "grid",
        "description",
        "notes",
        "source",
        "schema_version",
        "xlabel",
        "x_label",
        "xLabel",
        "x_title",
        "ylabel",
        "y_label",
        "yLabel",
        "y_title",
        "xlim",
        "x_lim",
        "x_range",
        "xrange",
        "x_limits",
        "xmin",
        "x_min",
        "xMin",
        "xmax",
        "x_max",
        "xMax",
        "ylim",
        "y_lim",
        "y_range",
        "yrange",
        "y_limits",
        "ymin",
        "y_min",
        "yMin",
        "ymax",
        "y_max",
        "yMax",
        "xticks",
        "x_ticks",
        "xTicks",
        "x_tick_values",
        "xtick_labels",
        "x_tick_labels",
        "xTickLabels",
        "yticks",
        "y_ticks",
        "yTicks",
        "y_tick_values",
        "ytick_labels",
        "y_tick_labels",
        "yTickLabels",
        "xscale",
        "x_scale",
        "x_type",
        "xScale",
        "xType",
        "yscale",
        "y_scale",
        "y_type",
        "yScale",
        "yType",
        "dpi",
        "width",
        "height",
    } | used_root

    for rk in raw.keys():
        if rk not in known_root:
            warnings.append(f"meta: unrecognized top-level key '{rk}' ignored")

    norm = {
        "x_axis": x_axis,
        "y_axis": y_axis,
        "title": title,
        "series": series_list,
    }
    return norm, warnings


def _format_tick_label(v: float, axis_type: str) -> str:
    if axis_type == "log" and v > 0:
        exp = math.log10(v)
        if abs(exp - round(exp)) < 1e-6:
            return f"10^{int(round(exp))}"
    if abs(v) < 1e-12:
        return "0"
    if abs(v - round(v)) < 1e-9 and abs(v) < 1e6:
        return str(int(round(v)))
    return f"{v:.4g}"


# ---------------------------------------------------------------------------
# Plot frame and tick detection
# ---------------------------------------------------------------------------


def estimate_background(w: int, h: int, rgb: bytes) -> Tuple[int, int, int]:
    """Mode of 5x5 patches in the four corners."""
    samples: List[Tuple[int, int, int]] = []
    patch = min(5, w, h)
    corners = [(0, 0), (max(0, w - patch), 0), (0, max(0, h - patch)), (max(0, w - patch), max(0, h - patch))]
    for cx, cy in corners:
        for y in range(cy, min(h, cy + patch)):
            off = (y * w + cx) * 3
            for x in range(min(patch, w - cx)):
                i = off + x * 3
                samples.append((rgb[i], rgb[i + 1], rgb[i + 2]))
    if not samples:
        return (255, 255, 255)
    # Quantize slightly by 4 to survive JPEG corner ringing, then recover exact median
    q = Counter((r >> 2, g >> 2, b >> 2) for r, g, b in samples)
    top_q = q.most_common(1)[0][0]
    matched = [c for c in samples if (c[0] >> 2, c[1] >> 2, c[2] >> 2) == top_q]
    return (
        int(round(statistics.median(c[0] for c in matched))),
        int(round(statistics.median(c[1] for c in matched))),
        int(round(statistics.median(c[2] for c in matched))),
    )


def _longest_dark_run_row(rgb: bytes, w: int, y: int, lum_thr: int = 120, sat_thr: int = 40, max_gap: int = 2) -> Tuple[int, int, int]:
    """Return (length, x_start, x_end) of longest dark low-saturation run in row y."""
    base = y * w * 3
    best_len = 0
    best_s = 0
    best_e = 0
    cur_s = -1
    cur_last = -1
    gap = 0
    for x in range(w):
        i = base + x * 3
        r = rgb[i]
        g = rgb[i + 1]
        b = rgb[i + 2]
        # Fast brightness & saturation check (integer approx of 0.299r+0.587g+0.114b)
        mx = r if r >= g else g
        if b > mx:
            mx = b
        mn = r if r <= g else g
        if b < mn:
            mn = b
        lum = (77 * r + 150 * g + 29 * b) >> 8
        if lum < lum_thr and (mx - mn) < sat_thr:
            if cur_s < 0:
                cur_s = x
            cur_last = x
            gap = 0
        else:
            if cur_s >= 0:
                gap += 1
                if gap > max_gap:
                    ln = cur_last - cur_s + 1
                    if ln > best_len:
                        best_len = ln
                        best_s = cur_s
                        best_e = cur_last
                    cur_s = -1
                    gap = 0
    if cur_s >= 0:
        ln = cur_last - cur_s + 1
        if ln > best_len:
            best_len = ln
            best_s = cur_s
            best_e = cur_last
    return best_len, best_s, best_e


def _longest_dark_run_col(rgb: bytes, w: int, h: int, x: int, lum_thr: int = 120, sat_thr: int = 40, max_gap: int = 2) -> Tuple[int, int, int]:
    """Return (length, y_start, y_end) of longest dark low-saturation run in column x."""
    stride = w * 3
    best_len = 0
    best_s = 0
    best_e = 0
    cur_s = -1
    cur_last = -1
    gap = 0
    idx = x * 3
    for y in range(h):
        r = rgb[idx]
        g = rgb[idx + 1]
        b = rgb[idx + 2]
        idx += stride
        mx = r if r >= g else g
        if b > mx:
            mx = b
        mn = r if r <= g else g
        if b < mn:
            mn = b
        lum = (77 * r + 150 * g + 29 * b) >> 8
        if lum < lum_thr and (mx - mn) < sat_thr:
            if cur_s < 0:
                cur_s = y
            cur_last = y
            gap = 0
        else:
            if cur_s >= 0:
                gap += 1
                if gap > max_gap:
                    ln = cur_last - cur_s + 1
                    if ln > best_len:
                        best_len = ln
                        best_s = cur_s
                        best_e = cur_last
                    cur_s = -1
                    gap = 0
    if cur_s >= 0:
        ln = cur_last - cur_s + 1
        if ln > best_len:
            best_len = ln
            best_s = cur_s
            best_e = cur_last
    return best_len, best_s, best_e


def _group_line_candidates(cands: List[Tuple[int, int, int, int]]) -> List[Dict[str, Any]]:
    """Group adjacent pixel positions into merged line candidates."""
    if not cands:
        return []
    cands.sort(key=lambda t: t[0])
    groups: List[List[Tuple[int, int, int, int]]] = [[cands[0]]]
    for item in cands[1:]:
        if item[0] - groups[-1][-1][0] <= 4:
            groups[-1].append(item)
        else:
            groups.append([item])
    out = []
    for grp in groups:
        best = max(grp, key=lambda t: t[1])
        pos_min = grp[0][0]
        pos_max = grp[-1][0]
        pos_mid = 0.5 * (pos_min + pos_max)
        out.append(
            {
                "pos": pos_mid,
                "pos_min": pos_min,
                "pos_max": pos_max,
                "length": best[1],
                "start": min(t[2] for t in grp),
                "end": max(t[3] for t in grp),
            }
        )
    return out


def detect_frame(w: int, h: int, rgb: bytes, warnings: List[str]) -> Dict[str, Any]:
    """Detect plot box axes (x_left, x_right, y_top, y_bottom)."""
    min_h_len = int(0.38 * w)
    min_v_len = int(0.32 * h)

    h_groups: List[Dict[str, Any]] = []
    v_groups: List[Dict[str, Any]] = []

    for lum_thr, sat_thr in ((120, 40), (165, 35)):
        h_cands = []
        for y in range(h):
            ln, xs, xe = _longest_dark_run_row(rgb, w, y, lum_thr=lum_thr, sat_thr=sat_thr, max_gap=2)
            if ln >= min_h_len:
                h_cands.append((y, ln, xs, xe))
        v_cands = []
        for x in range(w):
            ln, ys, ye = _longest_dark_run_col(rgb, w, h, x, lum_thr=lum_thr, sat_thr=sat_thr, max_gap=2)
            if ln >= min_v_len:
                v_cands.append((x, ln, ys, ye))
        h_groups = _group_line_candidates(h_cands)
        v_groups = _group_line_candidates(v_cands)
        if h_groups and v_groups:
            break

    if not h_groups or not v_groups:
        raise RuntimeError(
            f"Could not detect plot axes frame (found {len(h_groups)} horizontal, {len(v_groups)} vertical dark lines)."
        )

    # Pick bottom horizontal axis and left vertical axis that meet near a corner
    lower_h = [g for g in h_groups if g["pos"] > 0.45 * h] or h_groups
    left_v = [g for g in v_groups if g["pos"] < 0.55 * w] or v_groups

    best_pair = None
    best_score = -1e18
    for hg in lower_h:
        for vg in left_v:
            corner_dx = abs(hg["start"] - vg["pos"])
            corner_dy = abs(vg["end"] - hg["pos"])
            if corner_dx <= 14 and corner_dy <= 14:
                # Prefer longer axes and closer corner alignment, and lower-left outer frame
                sc = hg["length"] + vg["length"] - 10.0 * (corner_dx + corner_dy) + 0.1 * hg["pos"] - 0.1 * vg["pos"]
                if sc > best_score:
                    best_score = sc
                    best_pair = (hg, vg)

    if best_pair is not None:
        bottom_h, left_axis = best_pair
    else:
        bottom_h = max(lower_h, key=lambda g: (g["pos"], g["length"]))
        left_axis = min(left_v, key=lambda g: (g["pos"], -g["length"]))
        warnings.append("Frame corner alignment was loose; selected lowest horizontal and leftmost vertical axis lines.")

    x_left = float(left_axis["pos"])
    x_left_min = int(left_axis["pos_min"])
    x_left_max = int(left_axis["pos_max"])
    y_bottom = float(bottom_h["pos"])
    y_bottom_min = int(bottom_h["pos_min"])
    y_bottom_max = int(bottom_h["pos_max"])

    # Look for top spine matching [x_left, bottom_h.end]
    top_candidates = [
        g
        for g in h_groups
        if g["pos"] < y_bottom - 0.20 * h
        and abs(g["start"] - x_left) <= 14
        and abs(g["end"] - bottom_h["end"]) <= 14
    ]
    has_top_spine = False
    if top_candidates:
        top_h = min(top_candidates, key=lambda g: g["pos"])
        y_top = float(top_h["pos"])
        y_top_min = int(top_h["pos_min"])
        y_top_max = int(top_h["pos_max"])
        has_top_spine = True
    else:
        # Use top endpoint of left axis spine
        y_top = float(left_axis["start"])
        y_top_min = int(left_axis["start"])
        y_top_max = int(left_axis["start"])
        warnings.append("Top spine not detected; inferred y_top from upper end of left axis spine.")

    # Look for right spine matching [y_top, y_bottom]
    right_candidates = [
        g
        for g in v_groups
        if g["pos"] > x_left + 0.25 * w
        and abs(g["end"] - y_bottom) <= 14
        and abs(g["start"] - y_top) <= 14
    ]
    has_right_spine = False
    if right_candidates:
        right_v = max(right_candidates, key=lambda g: g["pos"])
        x_right = float(right_v["pos"])
        x_right_min = int(right_v["pos_min"])
        x_right_max = int(right_v["pos_max"])
        has_right_spine = True
    else:
        x_right = float(bottom_h["end"])
        x_right_min = int(bottom_h["end"])
        x_right_max = int(bottom_h["end"])
        warnings.append("Right spine not detected; inferred x_right from right end of bottom axis spine.")

    if x_right - x_left < 30 or y_bottom - y_top < 30:
        raise RuntimeError(
            f"Detected plot frame too small: x=[{x_left:.1f}, {x_right:.1f}], y=[{y_top:.1f}, {y_bottom:.1f}]"
        )

    return {
        "x_left": x_left,
        "x_right": x_right,
        "y_top": y_top,
        "y_bottom": y_bottom,
        "x_left_min": x_left_min,
        "x_left_max": x_left_max,
        "x_right_min": x_right_min,
        "x_right_max": x_right_max,
        "y_top_min": y_top_min,
        "y_top_max": y_top_max,
        "y_bottom_min": y_bottom_min,
        "y_bottom_max": y_bottom_max,
        "has_top_spine": has_top_spine,
        "has_right_spine": has_right_spine,
    }


def _is_dark_neutral(r: int, g: int, b: int, lum_thr: int = 135, sat_thr: int = 45) -> bool:
    mx = r if r >= g else g
    if b > mx:
        mx = b
    mn = r if r <= g else g
    if b < mn:
        mn = b
    lum = (77 * r + 150 * g + 29 * b) >> 8
    return lum < lum_thr and (mx - mn) < sat_thr


def _cluster_1d_positions(positions: List[int], max_gap: int = 2, max_width: int = 7) -> List[float]:
    if not positions:
        return []
    positions = sorted(set(positions))
    clusters: List[List[int]] = [[positions[0]]]
    for p in positions[1:]:
        if p - clusters[-1][-1] <= max_gap:
            clusters[-1].append(p)
        else:
            clusters.append([p])
    centers = []
    for cl in clusters:
        if cl[-1] - cl[0] + 1 <= max_width:
            centers.append(0.5 * (cl[0] + cl[-1]))
    return centers


def detect_ticks_and_grid(
    w: int,
    h: int,
    rgb: bytes,
    frame: Dict[str, Any],
    bg: Tuple[int, int, int],
) -> Tuple[List[float], List[float]]:
    """Detect tick positions along bottom (x) and left (y) axes, augmented by gridlines."""
    xl = int(round(frame["x_left"]))
    xr = int(round(frame["x_right"]))
    yt = int(round(frame["y_top"]))
    yb = int(round(frame["y_bottom"]))
    ybm = frame["y_bottom_max"]
    ybn = frame["y_bottom_min"]
    xln = frame["x_left_min"]
    xlm = frame["x_left_max"]

    tick_span = max(6, min(12, int(round(0.014 * max(w, h)))))

    # --- X ticks ---
    def scan_x_band(y_start: int, y_dir: int) -> List[float]:
        cols: List[int] = []
        for x in range(max(0, xl - 2), min(w, xr + 3)):
            cnt = 0
            touch = False
            for d in range(1, tick_span + 1):
                yy = y_start + y_dir * d
                if yy < 0 or yy >= h:
                    break
                i = (yy * w + x) * 3
                if _is_dark_neutral(rgb[i], rgb[i + 1], rgb[i + 2]):
                    cnt += 1
                    if d <= 2:
                        touch = True
                elif cnt > 0:
                    break
            if touch and cnt >= 2:
                cols.append(x)
        return _cluster_1d_positions(cols, max_gap=2, max_width=7)

    x_ticks = scan_x_band(ybm, +1)
    if len(x_ticks) < 2:
        x_in = scan_x_band(ybn, -1)
        if len(x_in) > len(x_ticks):
            x_ticks = x_in

    # --- Y ticks ---
    def scan_y_band(x_start: int, x_dir: int) -> List[float]:
        rows: List[int] = []
        for y in range(max(0, yt - 2), min(h, yb + 3)):
            cnt = 0
            touch = False
            for d in range(1, tick_span + 1):
                xx = x_start + x_dir * d
                if xx < 0 or xx >= w:
                    break
                i = (y * w + xx) * 3
                if _is_dark_neutral(rgb[i], rgb[i + 1], rgb[i + 2]):
                    cnt += 1
                    if d <= 2:
                        touch = True
                elif cnt > 0:
                    break
            if touch and cnt >= 2:
                rows.append(y)
        return _cluster_1d_positions(rows, max_gap=2, max_width=7)

    y_ticks = scan_y_band(xln, -1)
    if len(y_ticks) < 2:
        y_in = scan_y_band(xlm, +1)
        if len(y_in) > len(y_ticks):
            y_ticks = y_in

    # --- Gridline evidence (light-gray horizontal/vertical lines spanning >50% of box) ---
    bgr, bgg, bgb = bg
    box_w = xr - xl
    box_h = yb - yt
    if box_w > 40 and box_h > 40:
        # Horizontal gridlines -> y_ticks
        h_grid_rows: List[int] = []
        step_x = max(1, box_w // 120)
        xs_sample = list(range(xl + 5, xr - 4, step_x))
        need_h = int(0.55 * len(xs_sample))
        for y in range(yt + 4, yb - 3):
            base = y * w * 3
            cnt = 0
            for x in xs_sample:
                i = base + x * 3
                r, g, b = rgb[i], rgb[i + 1], rgb[i + 2]
                mx = r if r >= g else g
                if b > mx:
                    mx = b
                mn = r if r <= g else g
                if b < mn:
                    mn = b
                if (mx - mn) < 22 and (abs(r - bgr) + abs(g - bgg) + abs(b - bgb)) >= 24:
                    cnt += 1
            if cnt >= need_h:
                h_grid_rows.append(y)
        for gy in _cluster_1d_positions(h_grid_rows, max_gap=2, max_width=5):
            if all(abs(gy - t) > 3.0 for t in y_ticks):
                y_ticks.append(gy)

        # Vertical gridlines -> x_ticks
        v_grid_cols: List[int] = []
        step_y = max(1, box_h // 120)
        ys_sample = list(range(yt + 5, yb - 4, step_y))
        need_v = int(0.55 * len(ys_sample))
        for x in range(xl + 4, xr - 3):
            cnt = 0
            for y in ys_sample:
                i = (y * w + x) * 3
                r, g, b = rgb[i], rgb[i + 1], rgb[i + 2]
                mx = r if r >= g else g
                if b > mx:
                    mx = b
                mn = r if r <= g else g
                if b < mn:
                    mn = b
                if (mx - mn) < 22 and (abs(r - bgr) + abs(g - bgg) + abs(b - bgb)) >= 24:
                    cnt += 1
            if cnt >= need_v:
                v_grid_cols.append(x)
        for gx in _cluster_1d_positions(v_grid_cols, max_gap=2, max_width=5):
            if all(abs(gx - t) > 3.0 for t in x_ticks):
                x_ticks.append(gx)

    x_ticks.sort()
    y_ticks.sort()
    return x_ticks, y_ticks


# ---------------------------------------------------------------------------
# Axis calibration (RANSAC 2-point hypothesis + OLS refinement)
# ---------------------------------------------------------------------------


def _ols_fit(xs: List[float], ys: List[float]) -> Tuple[float, float]:
    """Fit y = a * x + b via OLS."""
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx < 1e-12:
        return 0.0, my
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    a = sxy / sxx
    b = my - a * mx
    return a, b


def calibrate_axis(
    axis_meta: Dict[str, Any],
    detected_px: List[float],
    px_low: float,
    px_high: float,
    is_y: bool,
    warnings: List[str],
) -> Dict[str, Any]:
    """
    Calibrate mapping between pixel coordinate p and transformed value u:
      linear:   u = v
      log:      u = log10(v)
      fraction: u = (y_bottom - py) / (y_bottom - y_top), optionally scaled to [min, max]
    Model: p = slope * u + intercept  (or equivalently u = (p - intercept) / slope).
    For x: px_low = x_left, px_high = x_right, slope > 0.
    For y: px_low = y_top,  px_high = y_bottom, slope < 0 (larger val -> smaller py).
    """
    atype = axis_meta["type"]
    amin = axis_meta["min"]
    amax = axis_meta["max"]
    ticks = list(axis_meta["ticks"])
    span_px = px_high - px_low
    axis_label = "y_axis" if is_y else "x_axis"

    # Special case: fraction y-axis
    if atype == "fraction":
        f_min = 0.0 if amin is None else float(amin)
        f_max = 1.0 if amax is None else float(amax)
        if abs(f_max - f_min) < 1e-12:
            f_min, f_max = 0.0, 1.0
        # py = y_bottom - ((v - f_min)/(f_max - f_min)) * (y_bottom - y_top)
        slope = -(px_high - px_low) / (f_max - f_min) if is_y else (px_high - px_low) / (f_max - f_min)
        intercept = (px_high - slope * f_min) if is_y else (px_low - slope * f_min)
        return {
            "type": "fraction",
            "label": axis_meta["label"],
            "method": "box_fraction",
            "slope_px_per_u": slope,
            "intercept_px": intercept,
            "detected_ticks_px": detected_px,
            "matched_ticks": [],
            "residual_px": 0.0,
            "range_data": [f_min, f_max],
        }

    # Filter ticks for log axis
    if atype == "log":
        ticks = [t for t in ticks if t > 0]
        if amin is not None and amin <= 0:
            warnings.append(f"{axis_label}: non-positive log min={amin} ignored")
            amin = None
        if amax is not None and amax <= 0:
            warnings.append(f"{axis_label}: non-positive log max={amax} ignored")
            amax = None

    def to_u(v: float) -> float:
        return math.log10(v) if atype == "log" else float(v)

    def from_u(u: float) -> float:
        return (10.0 ** u) if atype == "log" else float(u)

    # Deduplicate and sort meta ticks
    ticks_sorted = sorted(set(ticks))
    u_ticks = [to_u(t) for t in ticks_sorted]

    # Try RANSAC two-point matching when we have >=2 meta ticks and >=2 detected ticks
    best_match = None
    if len(u_ticks) >= 2 and len(detected_px) >= 2:
        tol_px = max(2.2, 0.004 * span_px)
        # Cap candidate ticks if noisy (keep at most 40 evenly spread or near edges)
        det = detected_px if len(detected_px) <= 40 else detected_px[:40]
        # Candidate pairs
        # For y: increasing u corresponds to DECREASING py
        # For x: increasing u corresponds to INCREASING px
        u_min_meta = to_u(amin) if amin is not None else None
        u_max_meta = to_u(amax) if amax is not None else None
        has_both_bounds = u_min_meta is not None and u_max_meta is not None and u_max_meta > u_min_meta

        best_key = None
        for i1 in range(len(u_ticks)):
            for i2 in range(i1 + 1, len(u_ticks)):
                u1, u2 = u_ticks[i1], u_ticks[i2]
                du = u2 - u1
                if du < 1e-12:
                    continue
                for j1 in range(len(det)):
                    for j2 in range(len(det)):
                        if j1 == j2:
                            continue
                        p1, p2 = det[j1], det[j2]
                        dp = p2 - p1
                        if is_y and dp >= -4.0:
                            continue
                        if (not is_y) and dp <= 4.0:
                            continue
                        slope = dp / du
                        intercept = p1 - slope * u1

                        # Implied frame endpoints in u-space
                        if is_y:
                            u_at_min_end = (px_high - intercept) / slope  # bottom -> min val
                            u_at_max_end = (px_low - intercept) / slope   # top -> max val
                        else:
                            u_at_min_end = (px_low - intercept) / slope   # left -> min val
                            u_at_max_end = (px_high - intercept) / slope  # right -> max val

                        # All meta ticks inside [u_min_meta, u_max_meta] (or all meta ticks if no bounds)
                        # should lie within the frame (allowing small 3px tolerance)
                        p_first = slope * u_ticks[0] + intercept
                        p_last = slope * u_ticks[-1] + intercept
                        p_lo_tick = min(p_first, p_last)
                        p_hi_tick = max(p_first, p_last)
                        # Allow ticks to slightly fall outside only if meta explicitly gave wider ticks,
                        # otherwise strongly penalize out-of-frame ticks.
                        out_of_frame = 0
                        for ut in u_ticks:
                            pt = slope * ut + intercept
                            if pt < px_low - 3.5 or pt > px_high + 3.5:
                                out_of_frame += 1

                        # Reject crazy zoom ratios (box span shouldn't be > 3.5x tick span unless bounds say so)
                        tick_px_span = abs(p_last - p_first)
                        if tick_px_span < 0.25 * span_px or tick_px_span > 1.8 * span_px:
                            continue

                        # Count inliers (each meta tick matched to nearest detected tick within tol_px)
                        inliers: List[Tuple[float, float, float]] = []  # (u, p_det, err)
                        used_det = set()
                        for ut in u_ticks:
                            pred = slope * ut + intercept
                            if pred < px_low - 3.5 or pred > px_high + 3.5:
                                continue
                            # nearest unused detected tick
                            best_d = tol_px + 1.0
                            best_idx = -1
                            for k, pk in enumerate(det):
                                if k in used_det:
                                    continue
                                d = abs(pk - pred)
                                if d < best_d:
                                    best_d = d
                                    best_idx = k
                            if best_idx >= 0 and best_d <= tol_px:
                                used_det.add(best_idx)
                                inliers.append((ut, det[best_idx], best_d))

                        if len(inliers) < 2:
                            continue

                        # Compute symmetry / bounds consistency score to break shift ties
                        bounds_err_px = 0.0
                        if has_both_bounds:
                            pred_min_px = slope * u_min_meta + intercept
                            pred_max_px = slope * u_max_meta + intercept
                            if is_y:
                                bounds_err_px = abs(pred_min_px - px_high) + abs(pred_max_px - px_low)
                            else:
                                bounds_err_px = abs(pred_min_px - px_low) + abs(pred_max_px - px_high)
                            # If meta gave explicit min/max, reject hypotheses wildly contradicting them (>15% box)
                            if bounds_err_px > 0.20 * span_px:
                                continue
                        else:
                            # Margin symmetry penalty: margins at both ends of tick span should be non-negative and roughly balanced
                            m_low = p_lo_tick - px_low
                            m_high = px_high - p_hi_tick
                            bounds_err_px = abs(m_low - m_high) + 5.0 * (max(0.0, -m_low) + max(0.0, -m_high))

                        mean_err = sum(e for _, _, e in inliers) / len(inliers)
                        # Ranking: maximize inliers, minimize out_of_frame, minimize bounds_err_px (bucketed), minimize mean_err
                        # Use small tolerance buckets on bounds_err so exact alignment beats shifted matches
                        key = (
                            len(inliers),
                            -out_of_frame,
                            -round(bounds_err_px, 1),
                            -round(mean_err, 3),
                        )
                        if best_key is None or key > best_key:
                            best_key = key
                            best_match = (inliers, bounds_err_px)

    if best_match is not None:
        inliers, bounds_err_px = best_match
        us = [t[0] for t in inliers]
        ps = [t[1] for t in inliers]
        slope, intercept = _ols_fit(us, ps)
        residuals = [abs((slope * u + intercept) - p) for u, p in zip(us, ps)]
        rms_res = math.sqrt(sum(r * r for r in residuals) / len(residuals))
        # Validate against explicit min/max if provided
        if amin is not None and amax is not None and amax > amin:
            u_min_m = to_u(amin)
            u_max_m = to_u(amax)
            pred_low = slope * (u_max_m if is_y else u_min_m) + intercept
            pred_high = slope * (u_min_m if is_y else u_max_m) + intercept
            edge_diff = max(abs(pred_low - px_low), abs(pred_high - px_high))
            if edge_diff > max(5.0, 0.025 * span_px):
                warnings.append(
                    f"{axis_label}: tick calibration and meta min/max differ by {edge_diff:.1f}px at box edge (likely axis padding); using tick fit."
                )
        if is_y:
            u_edge_min = (px_high - intercept) / slope
            u_edge_max = (px_low - intercept) / slope
        else:
            u_edge_min = (px_low - intercept) / slope
            u_edge_max = (px_high - intercept) / slope
        return {
            "type": atype,
            "label": axis_meta["label"],
            "method": "tick_ransac_ols",
            "slope_px_per_u": slope,
            "intercept_px": intercept,
            "detected_ticks_px": detected_px,
            "matched_ticks": [{"value": from_u(u), "px": round(p, 2)} for u, p in zip(us, ps)],
            "residual_px": round(rms_res, 3),
            "range_data": [from_u(u_edge_min), from_u(u_edge_max)],
        }

    # Fallback: map frame edges to meta min/max (or min/max of meta ticks)
    v_min = amin if amin is not None else (ticks_sorted[0] if len(ticks_sorted) >= 2 else None)
    v_max = amax if amax is not None else (ticks_sorted[-1] if len(ticks_sorted) >= 2 else None)
    if v_min is None or v_max is None or v_max <= v_min:
        raise RuntimeError(
            f"{axis_label}: cannot calibrate axis without at least 2 ticks or valid [min, max] range in meta.json"
        )
    if ticks_sorted:
        warnings.append(f"{axis_label}: tick matching found <2 inliers; falling back to frame-edge range mapping.")
    u_min = to_u(v_min)
    u_max = to_u(v_max)
    if is_y:
        slope = -(px_high - px_low) / (u_max - u_min)
        intercept = px_high - slope * u_min
    else:
        slope = (px_high - px_low) / (u_max - u_min)
        intercept = px_low - slope * u_min
    return {
        "type": atype,
        "label": axis_meta["label"],
        "method": "frame_bounds_fallback",
        "slope_px_per_u": slope,
        "intercept_px": intercept,
        "detected_ticks_px": detected_px,
        "matched_ticks": [],
        "residual_px": None,
        "range_data": [v_min, v_max],
    }


def px_to_data(cal: Dict[str, Any], p: float) -> float:
    u = (p - cal["intercept_px"]) / cal["slope_px_per_u"]
    if cal["type"] == "log":
        return 10.0 ** u
    return u


def data_to_px(cal: Dict[str, Any], v: float) -> float:
    u = math.log10(v) if cal["type"] == "log" else v
    return cal["slope_px_per_u"] * u + cal["intercept_px"]


# ---------------------------------------------------------------------------
# Color classification (BG -> Color blending-segment aware + palette nearest)
# ---------------------------------------------------------------------------


def _auto_detect_missing_colors(
    w: int,
    h: int,
    rgb: bytes,
    frame: Dict[str, Any],
    bg: Tuple[int, int, int],
    series_list: List[Dict[str, Any]],
    warnings: List[str],
) -> None:
    """Fill missing series colors by clustering prominent chromatic colors inside the plot frame."""
    missing = [s for s in series_list if not s.get("color")]
    if not missing:
        return
    xl = int(frame["x_left_max"]) + 4
    xr = int(frame["x_right_min"]) - 4
    yt = int(frame["y_top_max"]) + 4
    yb = int(frame["y_bottom_min"]) - 4
    bgr, bgg, bgb = bg
    existing_rgbs = [hex_to_rgb(s["color"]) for s in series_list if s.get("color")]

    hist: Counter = Counter()
    step = max(1, ((xr - xl) * (yb - yt)) // 120000)
    for y in range(yt, yb):
        base = y * w * 3
        for x in range(xl, xr, step):
            i = base + x * 3
            r, g, b = rgb[i], rgb[i + 1], rgb[i + 2]
            if abs(r - bgr) + abs(g - bgg) + abs(b - bgb) < 45:
                continue
            mx = max(r, g, b)
            mn = min(r, g, b)
            if mx - mn < 25:
                continue
            # Quantize to 16-step bins
            hist[(r >> 4, g >> 4, b >> 4)] += 1

    chosen: List[Tuple[int, int, int]] = list(existing_rgbs)
    for (qr, qg, qb), _ in hist.most_common(40):
        cand = (qr * 16 + 8, qg * 16 + 8, qb * 16 + 8)
        if all((cand[0] - c[0]) ** 2 + (cand[1] - c[1]) ** 2 + (cand[2] - c[2]) ** 2 > 45 ** 2 for c in chosen):
            chosen.append(cand)
            if len(chosen) >= len(existing_rgbs) + len(missing):
                break

    new_cols = chosen[len(existing_rgbs) :]
    for idx, s in enumerate(missing):
        if idx < len(new_cols):
            s["color"] = rgb_to_hex(new_cols[idx])
            warnings.append(f"Auto-assigned color {s['color']} to series '{s['name']}' from image color clusters.")
        else:
            s["color"] = TAB10_HEX[idx % len(TAB10_HEX)]
            warnings.append(f"Fallback default color {s['color']} assigned to series '{s['name']}'.")


def _build_color_classifier(
    series_rgbs: List[Tuple[int, int, int]],
    bg: Tuple[int, int, int],
    tol: float,
):
    """
    Build a fast cached RGB -> series_index classifier.
    Uses both direct RGB distance and blending-segment (BG -> Color) perpendicular
    distance to avoid antialiasing bleed between similar hues (e.g. navy vs tab:blue)
    and to reject neutral gray gridlines/text unless black is an explicit series.
    """
    bgr, bgg, bgb = bg
    has_black_series = any(max(c) < 55 and (max(c) - min(c)) < 25 for c in series_rgbs)

    # Precompute direction vectors from BG -> target color
    # Palette entries: 0..n-1 = series, n = background, n+1 = black/neutral (if not a series), n+2 = grid-gray
    n_series = len(series_rgbs)
    seg_vecs: List[Tuple[float, float, float, float, int]] = []  # (dr, dg, db, norm2, label)
    for idx, (sr, sg, sb) in enumerate(series_rgbs):
        dr, dg, db = sr - bgr, sg - bgg, sb - bgb
        n2 = float(dr * dr + dg * dg + db * db)
        if n2 > 1.0:
            seg_vecs.append((float(dr), float(dg), float(db), n2, idx))

    # Neutral axis (BG -> Black) to absorb gray text/axes/gridlines when black isn't a series
    if not has_black_series:
        dr, dg, db = 0.0 - bgr, 0.0 - bgg, 0.0 - bgb
        n2 = dr * dr + dg * dg + db * db
        if n2 > 1.0:
            seg_vecs.append((dr, dg, db, n2, -1))

    tol_sq = tol * tol
    # Effective perpendicular tolerance for antialiased pixels (stricter than direct tol)
    perp_tol_sq = min(38.0, 0.55 * tol) ** 2
    min_t_series = 0.36
    min_t_black_series = 0.58

    cache: Dict[Tuple[int, int, int], int] = {}

    def classify(r: int, g: int, b: int) -> int:
        key = (r, g, b)
        res = cache.get(key)
        if res is not None:
            return res

        # 1. Background check
        dbgr = r - bgr
        dbgg = g - bgg
        dbgb = b - bgb
        bg_d2 = dbgr * dbgr + dbgg * dbgg + dbgb * dbgb
        if bg_d2 <= 625:  # dist <= 25 from background
            cache[key] = -1
            return -1

        # 2. Check nearest direct RGB distance among series + neutral competitors
        best_direct_idx = -1
        best_direct_d2 = tol_sq
        for idx, (sr, sg, sb) in enumerate(series_rgbs):
            d2 = (r - sr) ** 2 + (g - sg) ** 2 + (b - sb) ** 2
            if d2 < best_direct_d2:
                best_direct_d2 = d2
                best_direct_idx = idx

        # Also check neutral competitors (black & light gray) if no black series
        if not has_black_series:
            # Nearest point on BG->Black line (pure gray)
            # If pixel is very close to neutral gray (max-min <= 18), reject it for chromatic series
            mx = r if r >= g else g
            if b > mx:
                mx = b
            mn = r if r <= g else g
            if b < mn:
                mn = b
            if (mx - mn) <= 18:
                cache[key] = -1
                return -1

        # 3. Blending-segment attribution: find which BG->Color ray the pixel best lies on
        best_seg_label = -1
        best_seg_score = 1e18
        for dr, dg, db, n2, label in seg_vecs:
            t = (dbgr * dr + dbgg * dg + dbgb * db) / n2
            if label == -1:
                if t < 0.08 or t > 1.05:
                    continue
                tc = max(0.0, min(1.0, t))
            else:
                sr, sg, sb = series_rgbs[label]
                is_blk = max(sr, sg, sb) < 55 and (max(sr, sg, sb) - min(sr, sg, sb)) < 25
                tmin = min_t_black_series if is_blk else min_t_series
                if t < tmin or t > 1.15:
                    continue
                tc = max(0.0, min(1.0, t))
            pr = dbgr - tc * dr
            pg = dbgg - tc * dg
            pb = dbgb - tc * db
            perp2 = pr * pr + pg * pg + pb * pb
            if perp2 < best_seg_score:
                best_seg_score = perp2
                best_seg_label = label

        # Combine direct and segment classification:
        # If pixel is strongly aligned with a segment (perp <= perp_tol), trust the segment winner
        # (this prevents navy's light-blue antialiased edge from being stolen by tab:blue!)
        if best_seg_label == -1 and best_seg_score <= 16.0 * 16.0:
            # Clearly lies on neutral BG->Black ray (gray text/grid)
            cache[key] = -1
            return -1

        if best_seg_label >= 0 and best_seg_score <= perp_tol_sq:
            # Verify the direct distance isn't wildly far (e.g., t very small with huge tol)
            cache[key] = best_seg_label
            return best_seg_label

        if best_direct_idx >= 0:
            # Ensure it isn't much closer to neutral gray when black isn't a series
            if best_seg_label == -1 and best_seg_score * 2.0 < best_direct_d2:
                cache[key] = -1
                return -1
            cache[key] = best_direct_idx
            return best_direct_idx

        cache[key] = -1
        return -1

    return classify


def _has_text_to_right(
    w: int, h: int, rgb: bytes, x_end: int, y_mid: float, bg: Tuple[int, int, int]
) -> bool:
    """Check if there are dark neutral text-like pixels shortly to the right of a candidate legend swatch."""
    y0 = max(0, int(round(y_mid)) - 6)
    y1 = min(h - 1, int(round(y_mid)) + 6)
    x0 = min(w - 1, x_end + 3)
    x1 = min(w - 1, x_end + 42)
    if x1 <= x0 + 4:
        return False
    dark_cnt = 0
    dark_cols = set()
    for y in range(y0, y1 + 1):
        base = y * w * 3
        for x in range(x0, x1 + 1):
            i = base + x * 3
            if _is_dark_neutral(rgb[i], rgb[i + 1], rgb[i + 2], lum_thr=140, sat_thr=35):
                dark_cnt += 1
                dark_cols.add(x)
    return dark_cnt >= 14 and len(dark_cols) >= 6


# ---------------------------------------------------------------------------
# Series extraction: line, scatter, bar, stem
# ---------------------------------------------------------------------------


def _collect_series_columns(
    w: int,
    h: int,
    rgb: bytes,
    frame: Dict[str, Any],
    series_rgbs: List[Tuple[int, int, int]],
    bg: Tuple[int, int, int],
    tol: float,
) -> Tuple[List[Dict[int, List[int]]], List[int]]:
    """
    Scan interior of plot frame (inset 3px) and return per-series dict[x -> sorted list of y]
    plus total matched pixel count per series.
    """
    xl = int(math.ceil(frame["x_left_max"])) + 3
    xr = int(math.floor(frame["x_right_min"])) - 3
    yt = int(math.ceil(frame["y_top_max"])) + 3
    yb = int(math.floor(frame["y_bottom_min"])) - 3

    n = len(series_rgbs)
    per_series: List[Dict[int, List[int]]] = [{} for _ in range(n)]
    counts = [0] * n
    classify = _build_color_classifier(series_rgbs, bg, tol)
    bgr, bgg, bgb = bg

    for y in range(yt, yb + 1):
        base = y * w * 3
        for x in range(xl, xr + 1):
            i = base + x * 3
            r = rgb[i]
            g = rgb[i + 1]
            b = rgb[i + 2]
            # Fast background skip
            if abs(r - bgr) + abs(g - bgg) + abs(b - bgb) <= 30:
                continue
            sidx = classify(r, g, b)
            if sidx >= 0:
                d = per_series[sidx]
                lst = d.get(x)
                if lst is None:
                    d[x] = [y]
                else:
                    lst.append(y)
                counts[sidx] += 1

    return per_series, counts


def _vertical_runs(ys: List[int], max_gap: int = 2) -> List[Tuple[float, int, int]]:
    """Convert sorted y-values in one column into (y_center, y_min, y_max) runs."""
    if not ys:
        return []
    runs: List[Tuple[float, int, int]] = []
    s = ys[0]
    prev = ys[0]
    for y in ys[1:]:
        if y - prev <= max_gap:
            prev = y
        else:
            runs.append((0.5 * (s + prev), s, prev))
            s = y
            prev = y
    runs.append((0.5 * (s + prev), s, prev))
    return runs


def _filter_legend_runs(
    col_runs: Dict[int, List[Tuple[float, int, int]]],
    w: int,
    h: int,
    rgb: bytes,
    frame: Dict[str, Any],
    bg: Tuple[int, int, int],
    warnings: List[str],
    sname: str,
) -> Dict[int, List[Tuple[float, int, int]]]:
    """
    Build short horizontal 2D connected components of runs; remove components that look like
    in-plot legend line samples (short flat horizontal strokes with dark text immediately to their right).
    """
    if not col_runs:
        return col_runs
    box_w = frame["x_right"] - frame["x_left"]
    # Build connected components of (x, run_idx)
    visited = set()
    xs_sorted = sorted(col_runs.keys())
    x_set = set(xs_sorted)
    to_remove = set()

    for x0 in xs_sorted:
        for r0_idx in range(len(col_runs[x0])):
            node = (x0, r0_idx)
            if node in visited:
                continue
            comp = []
            stack = [node]
            visited.add(node)
            while stack:
                cx, cri = stack.pop()
                comp.append((cx, cri, col_runs[cx][cri]))
                cy, cymin, cymax = col_runs[cx][cri]
                for dx in (-2, -1, 1, 2):
                    nx = cx + dx
                    if nx not in x_set:
                        continue
                    for nri, (ny, nymin, nymax) in enumerate(col_runs[nx]):
                        if (nx, nri) in visited:
                            continue
                        if nymin <= cymax + 2 and nymax >= cymin - 2:
                            visited.add((nx, nri))
                            stack.append((nx, nri))

            comp_xs = [c[0] for c in comp]
            comp_ys = [c[2][0] for c in comp]
            c_xmin, c_xmax = min(comp_xs), max(comp_xs)
            c_w = c_xmax - c_xmin + 1
            c_yspan = max(comp_ys) - min(comp_ys)
            c_ymid = sum(comp_ys) / len(comp_ys)

            # Legend line sample signature: short (6..55px, <14% box_w), flat (y_span <= 2.5px),
            # and has dark text immediately to its right.
            if 5 <= c_w <= min(60, int(0.15 * box_w)) and c_yspan <= 2.8:
                if _has_text_to_right(w, h, rgb, c_xmax, c_ymid, bg):
                    # Also ensure this component is a small fraction of total x coverage so we never
                    # accidentally remove a whole tiny curve.
                    if c_w < 0.35 * max(1, len(xs_sorted)):
                        for cx, cri, _ in comp:
                            to_remove.add((cx, cri))

    if to_remove:
        warnings.append(f"series '{sname}': filtered {len(to_remove)} legend-sample run(s) adjacent to legend text.")
        cleaned: Dict[int, List[Tuple[float, int, int]]] = {}
        for x, runs in col_runs.items():
            kept = [r for idx, r in enumerate(runs) if (x, idx) not in to_remove]
            if kept:
                cleaned[x] = kept
        return cleaned
    return col_runs


def extract_line_series(
    col_ys: Dict[int, List[int]],
    w: int,
    h: int,
    rgb: bytes,
    frame: Dict[str, Any],
    bg: Tuple[int, int, int],
    x_cal: Dict[str, Any],
    y_cal: Dict[str, Any],
    sname: str,
    warnings: List[str],
) -> Tuple[List[Tuple[float, float]], List[List[Tuple[float, float]]], float, float]:
    """
    Extract a line curve using column vertical-run centroids + Viterbi DP + small-gap interpolation.
    Returns (flat_points, segments_data, interpolated_ratio, x_coverage).
    """
    if not col_ys:
        return [], [], 0.0, 0.0

    box_w = frame["x_right"] - frame["x_left"]
    box_h = frame["y_bottom"] - frame["y_top"]

    col_runs: Dict[int, List[Tuple[float, int, int]]] = {}
    for x, ys in col_ys.items():
        runs = _vertical_runs(ys, max_gap=2)
        # Filter extreme full-height vertical artifacts (e.g. accidental spine overlap)
        runs = [r for r in runs if (r[2] - r[1] + 1) < 0.65 * box_h]
        if runs:
            col_runs[x] = runs

    col_runs = _filter_legend_runs(col_runs, w, h, rgb, frame, bg, warnings, sname)
    if not col_runs:
        return [], [], 0.0, 0.0

    xs = sorted(col_runs.keys())
    # Viterbi DP across present columns to select one continuous path (avoiding isolated legend/noise outliers)
    # Cost of jumping from (x_prev, y_prev) to (x_cur, y_cur):
    #   |y_cur - y_prev| + small penalty if run thickness is abnormal
    # Also allow skipping an outlier column (paying skip_cost) so a single stray pixel doesn't yank the curve.
    n_cols = len(xs)
    # Build DP over states: each column has its candidate runs
    # To keep O(N * K^2) tiny, keep at most 6 runs per column (largest/closest)
    cands: List[List[float]] = []
    for x in xs:
        runs = col_runs[x]
        if len(runs) > 6:
            runs = sorted(runs, key=lambda r: -(r[2] - r[1]))[:6]
        cands.append([r[0] for r in runs])

    # DP with ability to look back up to 5 present columns (so isolated outlier columns are bypassed)
    dp: List[List[float]] = [[0.0] * len(cands[0])]
    parent: List[List[Tuple[int, int]]] = [[(-1, -1)] * len(cands[0])]
    skip_pen = max(8.0, 0.02 * box_h)

    for i in range(1, n_cols):
        xi = xs[i]
        cur_dp = [1e18] * len(cands[i])
        cur_par = [(-1, -1)] * len(cands[i])
        lb = max(0, i - 6)
        for ci, yi in enumerate(cands[i]):
            best_c = 1e18
            best_p = (-1, -1)
            for prev_i in range(i - 1, lb - 1, -1):
                dx = xi - xs[prev_i]
                skipped = i - 1 - prev_i
                base_skip = skipped * skip_pen
                # Max reasonable jump scales with dx
                for pj, yj in enumerate(cands[prev_i]):
                    dy = abs(yi - yj)
                    # Penalize steep jumps relative to dx
                    step_cost = dy + base_skip + (0.0 if dx <= 3 else 0.15 * dx)
                    tot = dp[prev_i][pj] + step_cost
                    if tot < best_c:
                        best_c = tot
                        best_p = (prev_i, pj)
            cur_dp[ci] = best_c
            cur_par[ci] = best_p
        dp.append(cur_dp)
        parent.append(cur_par)

    # Backtrack from the best ending column (within last 5 columns)
    best_end_cost = 1e18
    best_end_state = (n_cols - 1, 0)
    for i in range(max(0, n_cols - 5), n_cols):
        rem_skip = (n_cols - 1 - i) * skip_pen
        for ci, cval in enumerate(dp[i]):
            if cval + rem_skip < best_end_cost:
                best_end_cost = cval + rem_skip
                best_end_state = (i, ci)

    path_px: List[Tuple[int, float]] = []
    ci_col, ci_idx = best_end_state
    while ci_col >= 0:
        path_px.append((xs[ci_col], cands[ci_col][ci_idx]))
        ci_col, ci_idx = parent[ci_col][ci_idx]
    path_px.reverse()

    # Trim isolated outlier spikes at very start/end (e.g. leftover 1-2px noise far from curve)
    if len(path_px) >= 6:
        while len(path_px) >= 5 and abs(path_px[0][1] - path_px[1][1]) > max(25.0, 0.12 * box_h) and (path_px[1][0] - path_px[0][0]) > 8:
            path_px.pop(0)
        while len(path_px) >= 5 and abs(path_px[-1][1] - path_px[-2][1]) > max(25.0, 0.12 * box_h) and (path_px[-1][0] - path_px[-2][0]) > 8:
            path_px.pop()

    # Segment by large gaps (> max_interp_gap) and linearly interpolate small gaps (<= max_interp_gap)
    # Dashed lines typically have 5-25px gaps; 5% of box_w handles dashed lines cleanly
    max_interp_gap = max(12, int(round(0.055 * box_w)))
    raw_segments: List[List[Tuple[int, float]]] = [[path_px[0]]]
    for pt in path_px[1:]:
        if pt[0] - raw_segments[-1][-1][0] > max_interp_gap:
            raw_segments.append([pt])
        else:
            raw_segments[-1].append(pt)

    # Drop tiny isolated 1-2 pixel dust segments if there's a large real segment
    max_seg_span = max(seg[-1][0] - seg[0][0] + 1 for seg in raw_segments)
    if max_seg_span >= 20:
        raw_segments = [seg for seg in raw_segments if (seg[-1][0] - seg[0][0] + 1) >= 4 or len(seg) >= 4]

    interp_segments_px: List[List[Tuple[float, float]]] = []
    total_pts = 0
    interp_pts = 0

    for seg in raw_segments:
        dense: List[Tuple[float, float]] = [(float(seg[0][0]), seg[0][1])]
        total_pts += 1
        for k in range(1, len(seg)):
            x0, y0 = seg[k - 1]
            x1, y1 = seg[k]
            dx = x1 - x0
            if dx > 1:
                for xx in range(x0 + 1, x1):
                    frac = (xx - x0) / dx
                    dense.append((float(xx), y0 + frac * (y1 - y0)))
                    interp_pts += 1
                    total_pts += 1
            dense.append((float(x1), y1))
            total_pts += 1
        interp_segments_px.append(dense)

    # Downsample if total points > 600 (evenly spaced per segment, preserving endpoints)
    if total_pts > 600:
        scale = 600.0 / total_pts
        ds_segments: List[List[Tuple[float, float]]] = []
        for seg in interp_segments_px:
            target_n = max(2, int(round(len(seg) * scale)))
            if len(seg) <= target_n:
                ds_segments.append(seg)
            else:
                idxs = [int(round(j * (len(seg) - 1) / (target_n - 1))) for j in range(target_n)]
                ds_segments.append([seg[j] for j in idxs])
        interp_segments_px = ds_segments

    # Convert to data coordinates
    segments_data: List[List[Tuple[float, float]]] = []
    flat_data: List[Tuple[float, float]] = []
    for seg in interp_segments_px:
        dseg = [(px_to_data(x_cal, px), px_to_data(y_cal, py)) for px, py in seg]
        segments_data.append(dseg)
        flat_data.extend(dseg)

    x_cov = (path_px[-1][0] - path_px[0][0] + 1) / max(1.0, box_w)
    interp_ratio = interp_pts / max(1, total_pts)
    return flat_data, segments_data, round(interp_ratio, 4), round(min(1.0, x_cov), 4)


def extract_scatter_series(
    col_ys: Dict[int, List[int]],
    w: int,
    h: int,
    rgb: bytes,
    frame: Dict[str, Any],
    bg: Tuple[int, int, int],
    x_cal: Dict[str, Any],
    y_cal: Dict[str, Any],
    sname: str,
    warnings: List[str],
) -> Tuple[List[Tuple[float, float]], float]:
    """Extract connected components as scatter marker centroids."""
    pts_set = set()
    for x, ys in col_ys.items():
        for y in ys:
            pts_set.add((x, y))
    if not pts_set:
        return [], 0.0

    visited = set()
    centroids_px: List[Tuple[float, float]] = []
    for p in pts_set:
        if p in visited:
            continue
        comp = []
        stack = [p]
        visited.add(p)
        while stack:
            cx, cy = stack.pop()
            comp.append((cx, cy))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nb = (cx + dx, cy + dy)
                    if nb in pts_set and nb not in visited:
                        visited.add(nb)
                        stack.append(nb)
        if len(comp) < 3:
            continue
        xs = [c[0] for c in comp]
        ys = [c[1] for c in comp]
        mx = sum(xs) / len(xs)
        my = sum(ys) / len(ys)
        if _has_text_to_right(w, h, rgb, max(xs), my, bg) and len(comp) < 200:
            warnings.append(f"series '{sname}': filtered legend marker at px ({mx:.1f}, {my:.1f}).")
            continue
        centroids_px.append((mx, my))

    centroids_px.sort(key=lambda t: t[0])
    data_pts = [(px_to_data(x_cal, px), px_to_data(y_cal, py)) for px, py in centroids_px]
    box_w = frame["x_right"] - frame["x_left"]
    x_cov = (centroids_px[-1][0] - centroids_px[0][0]) / max(1.0, box_w) if len(centroids_px) >= 2 else 0.0
    return data_pts, round(min(1.0, x_cov), 4)


def extract_bar_or_stem_series(
    col_ys: Dict[int, List[int]],
    stype: str,
    w: int,
    h: int,
    rgb: bytes,
    frame: Dict[str, Any],
    bg: Tuple[int, int, int],
    x_cal: Dict[str, Any],
    y_cal: Dict[str, Any],
    sname: str,
    warnings: List[str],
) -> Tuple[List[Tuple[float, float]], float]:
    """
    Extract vertical bars or stems.
    Groups adjacent columns into bar clusters, determines baseline (y=0 if inside frame else y_bottom),
    filters floating legend swatches, and computes robust x-center & y-tip (middle 60% columns median;
    stem marker head centroid if wider head is detected).
    """
    if not col_ys:
        return [], 0.0

    box_w = frame["x_right"] - frame["x_left"]
    box_h = frame["y_bottom"] - frame["y_top"]
    y_bottom = frame["y_bottom"]
    y_top = frame["y_top"]

    # Determine baseline pixel y
    y_base_px = y_bottom
    if y_cal["type"] == "linear":
        p0 = data_to_px(y_cal, 0.0)
        if y_top - 2.0 <= p0 <= y_bottom + 2.0:
            y_base_px = p0
    elif y_cal["type"] == "fraction":
        y_base_px = y_bottom

    # Important: a floating legend swatch in the SAME x-range as a real bar could add spurious
    # top pixels to those columns! So first decompose into 2D vertical segments per column and
    # keep only segments connected to the baseline OR remove obvious floating legend patches!
    base_tol = max(10.0, 0.05 * box_h)
    filtered_col_ys: Dict[int, List[int]] = {}
    legend_filtered = 0

    # Group column runs into 2D components to separate floating legend swatches from baseline-anchored bars
    col_runs: Dict[int, List[Tuple[float, int, int]]] = {x: _vertical_runs(ys, max_gap=3) for x, ys in col_ys.items()}
    xs_all = sorted(col_runs.keys())
    x_set = set(xs_all)
    visited = set()

    for x0 in xs_all:
        for r0_idx in range(len(col_runs[x0])):
            if (x0, r0_idx) in visited:
                continue
            comp = []
            stack = [(x0, r0_idx)]
            visited.add((x0, r0_idx))
            while stack:
                cx, cri = stack.pop()
                comp.append((cx, cri, col_runs[cx][cri]))
                _, cymin, cymax = col_runs[cx][cri]
                for dx in (-1, 1):
                    nx = cx + dx
                    if nx not in x_set:
                        continue
                    for nri, (_, nymin, nymax) in enumerate(col_runs[nx]):
                        if (nx, nri) in visited:
                            continue
                        if nymin <= cymax + 3 and nymax >= cymin - 3:
                            visited.add((nx, nri))
                            stack.append((nx, nri))

            c_xs = [c[0] for c in comp]
            c_ymin = min(c[2][1] for c in comp)
            c_ymax = max(c[2][2] for c in comp)
            c_w = max(c_xs) - min(c_xs) + 1
            c_h = c_ymax - c_ymin + 1
            dist_to_base = min(abs(c_ymax - y_base_px), abs(c_ymin - y_base_px))

            # Is this component a floating legend swatch?
            is_floating = dist_to_base > base_tol
            is_small_box = c_h < max(18.0, 0.08 * box_h) and c_w < max(45.0, 0.12 * box_w)
            has_txt = _has_text_to_right(w, h, rgb, max(c_xs), 0.5 * (c_ymin + c_ymax), bg)

            if is_floating and (has_txt or (is_small_box and c_h / max(1, c_w) < 2.0)):
                legend_filtered += 1
                continue

            # For stem charts with horizontal baseline colored line (matplotlib default red baseline):
            # ignore ultra-wide thin horizontal baseline strip if it spans >40% box width and height <= 4px
            if c_w > 0.35 * box_w and c_h <= 5:
                continue

            for cx, _, (_, rymin, rymax) in comp:
                lst = filtered_col_ys.setdefault(cx, [])
                for yv in col_ys[cx]:
                    if rymin <= yv <= rymax:
                        lst.append(yv)

    if legend_filtered > 0:
        warnings.append(f"series '{sname}': removed {legend_filtered} floating legend swatch(es).")

    if not filtered_col_ys:
        return [], 0.0

    # Cluster adjacent columns into individual bars/stems
    xs = sorted(filtered_col_ys.keys())
    clusters: List[List[int]] = [[xs[0]]]
    max_col_gap = 1
    for x in xs[1:]:
        if x - clusters[-1][-1] <= max_col_gap:
            clusters[-1].append(x)
        else:
            clusters.append([x])

    min_bar_w = 1 if stype == "stem" else 2
    bars_px: List[Tuple[float, float]] = []

    for cl in clusters:
        cl_w = cl[-1] - cl[0] + 1
        if cl_w < min_bar_w:
            continue

        # Determine direction (above vs below baseline)
        all_mins = [min(filtered_col_ys[x]) for x in cl]
        all_maxs = [max(filtered_col_ys[x]) for x in cl]
        cl_ymin = min(all_mins)
        cl_ymax = max(all_maxs)
        upward = abs(cl_ymax - y_base_px) <= abs(cl_ymin - y_base_px)

        if stype == "stem":
            # Check if stem has a circular marker head wider than its vertical shaft
            # Count how many columns appear at each y row
            row_cols: Dict[int, List[int]] = {}
            for x in cl:
                for y in filtered_col_ys[x]:
                    row_cols.setdefault(y, []).append(x)
            # Shaft width = median width across middle 50% of rows
            rows_sorted = sorted(row_cols.keys())
            if len(rows_sorted) >= 6:
                mid_rows = rows_sorted[len(rows_sorted) // 4 : max(len(rows_sorted) // 4 + 1, 3 * len(rows_sorted) // 4)]
                shaft_w = statistics.median(len(row_cols[r]) for r in mid_rows)
            else:
                shaft_w = cl_w
            # Inspect extreme 14px region for wider marker head
            if upward:
                tip_rows = [r for r in rows_sorted if r <= cl_ymin + 14]
            else:
                tip_rows = [r for r in rows_sorted if r >= cl_ymax - 14]
            max_head_w = max((len(row_cols[r]) for r in tip_rows), default=0)

            if shaft_w <= 4.0 and max_head_w >= shaft_w + 2.5:
                # Marker head detected: compute centroid of rows wider than shaft
                head_rows = [r for r in tip_rows if len(row_cols[r]) > shaft_w + 0.5]
                if head_rows:
                    y_tip = sum(r * len(row_cols[r]) for r in head_rows) / sum(len(row_cols[r]) for r in head_rows)
                    x_center = sum(sum(row_cols[r]) for r in head_rows) / sum(len(row_cols[r]) for r in head_rows)
                else:
                    y_tip = float(cl_ymin if upward else cl_ymax)
                    x_center = 0.5 * (cl[0] + cl[-1])
            else:
                # Pure vertical stick/vline: take middle 60% columns extreme median
                lo = int(round(0.2 * len(cl)))
                hi = max(lo + 1, int(round(0.8 * len(cl))))
                mid_cl = cl[lo:hi]
                extremes = [min(filtered_col_ys[x]) if upward else max(filtered_col_ys[x]) for x in mid_cl]
                y_tip = float(statistics.median(extremes))
                x_center = 0.5 * (cl[0] + cl[-1])
        else:
            # Bar: middle 60% columns median of extreme y
            lo = int(round(0.2 * len(cl)))
            hi = max(lo + 1, int(round(0.8 * len(cl))))
            mid_cl = cl[lo:hi]
            extremes = [min(filtered_col_ys[x]) if upward else max(filtered_col_ys[x]) for x in mid_cl]
            y_tip = float(statistics.median(extremes))
            x_center = 0.5 * (cl[0] + cl[-1])

        bars_px.append((x_center, y_tip))

    bars_px.sort(key=lambda t: t[0])
    data_pts = [(px_to_data(x_cal, px), px_to_data(y_cal, py)) for px, py in bars_px]
    x_cov = (bars_px[-1][0] - bars_px[0][0]) / max(1.0, box_w) if len(bars_px) >= 2 else (0.1 if bars_px else 0.0)
    return data_pts, round(min(1.0, x_cov), 4)


# ---------------------------------------------------------------------------
# Output writers: data.csv, figure.svg, preview.png, debug_overlay.png, result.json
# ---------------------------------------------------------------------------


def fmt_sig6(v: float) -> str:
    if not math.isfinite(v):
        return "0"
    if abs(v) < 1e-14:
        return "0"
    return f"{v:.6g}"


def write_data_csv(path: Path, series_results: List[Dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["series", "x", "y"])
        for sr in series_results:
            name = sr["name"]
            for x, y in sr["points"]:
                writer.writerow([name, fmt_sig6(x), fmt_sig6(y)])


def _compute_nice_ticks(vmin: float, vmax: float, axis_type: str) -> Tuple[List[float], List[str]]:
    if axis_type == "log" and vmin > 0 and vmax > vmin:
        e0 = int(math.floor(math.log10(vmin)))
        e1 = int(math.ceil(math.log10(vmax)))
        vals = [10.0 ** e for e in range(e0, e1 + 1) if vmin * 0.999 <= 10.0 ** e <= vmax * 1.001]
        if len(vals) < 2:
            vals = [vmin, vmax]
        labels = [_format_tick_label(v, "log") for v in vals]
        return vals, labels
    span = vmax - vmin
    if span <= 0:
        return [vmin], [_format_tick_label(vmin, axis_type)]
    raw_step = span / 5.0
    mag = 10.0 ** math.floor(math.log10(raw_step))
    norm = raw_step / mag
    step = (1.0 if norm < 1.5 else 2.0 if norm < 3.5 else 5.0 if norm < 7.5 else 10.0) * mag
    start = math.ceil((vmin - 1e-9 * span) / step) * step
    vals = []
    cur = start
    while cur <= vmax + 1e-9 * span and len(vals) < 20:
        vals.append(0.0 if abs(cur) < 1e-12 * span else cur)
        cur += step
    if not vals:
        vals = [vmin, vmax]
    return vals, [_format_tick_label(v, axis_type) for v in vals]


def _render_svg_tick_label(lbl: str, axis_type: str) -> str:
    """Format tick label SVG text content; render 10^n with <tspan baseline-shift='super'>."""
    m = re.fullmatch(r"10\^\{?([+-]?\d+)\}?", lbl.strip())
    if m:
        exp = saxutils.escape(m.group(1))
        return f'10<tspan baseline-shift="super" font-size="9">{exp}</tspan>'
    return saxutils.escape(lbl)


def write_figure_svg(
    path: Path,
    meta: Dict[str, Any],
    x_cal: Dict[str, Any],
    y_cal: Dict[str, Any],
    series_results: List[Dict[str, Any]],
) -> None:
    """Write a clean, purely vector, editable 720x540 SVG without any embedded raster image."""
    W, H = 720, 540
    ml, mr, mt, mb = 84, 32, 46, 68
    pw = W - ml - mr
    ph = H - mt - mb

    x_axis = meta["x_axis"]
    y_axis = meta["y_axis"]

    # Determine axis ranges matching original figure
    x_min = x_axis["min"] if x_axis["min"] is not None else x_cal["range_data"][0]
    x_max = x_axis["max"] if x_axis["max"] is not None else x_cal["range_data"][1]
    if x_max <= x_min:
        x_min, x_max = x_cal["range_data"][0], x_cal["range_data"][1]

    y_min = y_axis["min"] if y_axis["min"] is not None else y_cal["range_data"][0]
    y_max = y_axis["max"] if y_axis["max"] is not None else y_cal["range_data"][1]
    if y_axis["type"] == "log":
        if y_min <= 0:
            y_min = max(1e-12, y_cal["range_data"][0])
        if y_max <= y_min:
            y_max = max(y_min * 10.0, y_cal["range_data"][1])
    elif y_max <= y_min:
        y_min, y_max = y_cal["range_data"][0], y_cal["range_data"][1]

    def map_x(xv: float) -> float:
        return ml + (xv - x_min) / max(1e-15, x_max - x_min) * pw

    def map_y(yv: float) -> float:
        if y_axis["type"] == "log":
            yv_c = max(1e-30, yv)
            u = (math.log10(yv_c) - math.log10(y_min)) / max(1e-15, math.log10(y_max) - math.log10(y_min))
        else:
            u = (yv - y_min) / max(1e-15, y_max - y_min)
        return mt + ph - u * ph

    # Ticks
    if x_axis["ticks"]:
        xt_vals = [t for t in x_axis["ticks"] if x_min - 1e-6 * (x_max - x_min) <= t <= x_max + 1e-6 * (x_max - x_min)]
        if x_axis["tick_labels"] and len(x_axis["tick_labels"]) == len(x_axis["ticks"]):
            xt_lbls = [
                lbl
                for t, lbl in zip(x_axis["ticks"], x_axis["tick_labels"])
                if x_min - 1e-6 * (x_max - x_min) <= t <= x_max + 1e-6 * (x_max - x_min)
            ]
        else:
            xt_lbls = [_format_tick_label(t, x_axis["type"]) for t in xt_vals]
    else:
        xt_vals, xt_lbls = _compute_nice_ticks(x_min, x_max, x_axis["type"])

    if y_axis["ticks"]:
        yt_vals = []
        yt_lbls = []
        y_lbl_src = y_axis["tick_labels"] if len(y_axis["tick_labels"]) == len(y_axis["ticks"]) else None
        for idx, t in enumerate(y_axis["ticks"]):
            if y_axis["type"] == "log" and t <= 0:
                continue
            lo_ok = t >= (y_min * 0.999 if y_axis["type"] == "log" else y_min - 1e-6 * (y_max - y_min))
            hi_ok = t <= (y_max * 1.001 if y_axis["type"] == "log" else y_max + 1e-6 * (y_max - y_min))
            if lo_ok and hi_ok:
                yt_vals.append(t)
                yt_lbls.append(y_lbl_src[idx] if y_lbl_src else _format_tick_label(t, y_axis["type"]))
    else:
        yt_vals, yt_lbls = _compute_nice_ticks(y_min, y_max, y_axis["type"])

    font_family = "Arial, Helvetica, sans-serif"
    lines: List[str] = [
        f'<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'  <defs>',
        f'    <clipPath id="plot-clip"><rect x="{ml}" y="{mt}" width="{pw}" height="{ph}"/></clipPath>',
        f'  </defs>',
        f'  <rect id="background" x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>',
    ]

    # Title
    if meta.get("title"):
        lines.append(
            f'  <text id="chart-title" x="{ml + pw / 2:.1f}" y="26" text-anchor="middle" '
            f'font-family="{font_family}" font-size="15" font-weight="bold" fill="#111111">'
            f'{saxutils.escape(meta["title"])}</text>'
        )

    # Subtle grid
    lines.append('  <g id="grid" stroke="#e5e7eb" stroke-width="0.8" stroke-dasharray="3,3">')
    for xv in xt_vals:
        sx = map_x(xv)
        if ml + 1 < sx < ml + pw - 1:
            lines.append(f'    <line x1="{sx:.2f}" y1="{mt}" x2="{sx:.2f}" y2="{mt + ph}"/>')
    for yv in yt_vals:
        sy = map_y(yv)
        if mt + 1 < sy < mt + ph - 1:
            lines.append(f'    <line x1="{ml}" y1="{sy:.2f}" x2="{ml + pw}" y2="{sy:.2f}"/>')
    lines.append("  </g>")

    # Data series
    y_base_svg = map_y(0.0) if (y_axis["type"] == "linear" and y_min <= 0.0 <= y_max) else float(mt + ph)
    n_bar_series = sum(1 for sr in series_results if sr["type"] == "bar")

    for idx, sr in enumerate(series_results):
        sname_esc = saxutils.escape(sr["name"], {'"': "&quot;"})
        col = sr["color"]
        stype = sr["type"]
        lines.append(f'  <g id="series-{idx}" data-name="{sname_esc}" data-type="{stype}" clip-path="url(#plot-clip)">')

        if stype == "line":
            segs = sr.get("segments") or ([sr["points"]] if sr["points"] else [])
            for seg in segs:
                if len(seg) >= 2:
                    pts_str = " ".join(f"{map_x(x):.2f},{map_y(y):.2f}" for x, y in seg)
                    lines.append(
                        f'    <polyline fill="none" stroke="{col}" stroke-width="2" '
                        f'stroke-linejoin="round" stroke-linecap="round" points="{pts_str}"/>'
                    )
                elif len(seg) == 1:
                    sx, sy = map_x(seg[0][0]), map_y(seg[0][1])
                    lines.append(f'    <circle cx="{sx:.2f}" cy="{sy:.2f}" r="3" fill="{col}"/>')
        elif stype == "bar":
            pts = sr["points"]
            # Estimate bar width from nearest neighbor spacing
            if len(pts) >= 2:
                xs_svg = sorted(map_x(x) for x, _ in pts)
                diffs = [xs_svg[i + 1] - xs_svg[i] for i in range(len(xs_svg) - 1) if xs_svg[i + 1] - xs_svg[i] > 1.0]
                min_gap = min(diffs) if diffs else 24.0
                bar_w = max(4.0, min(36.0, min_gap * (0.72 / max(1, n_bar_series))))
            else:
                bar_w = 20.0
            for x, y in pts:
                sx = map_x(x)
                sy = map_y(y)
                top = min(sy, y_base_svg)
                bh = max(1.0, abs(y_base_svg - sy))
                lines.append(
                    f'    <rect x="{sx - bar_w / 2:.2f}" y="{top:.2f}" width="{bar_w:.2f}" height="{bh:.2f}" '
                    f'fill="{col}" stroke="{col}" stroke-width="0.6"/>'
                )
        elif stype == "stem":
            for x, y in sr["points"]:
                sx = map_x(x)
                sy = map_y(y)
                lines.append(
                    f'    <line x1="{sx:.2f}" y1="{y_base_svg:.2f}" x2="{sx:.2f}" y2="{sy:.2f}" '
                    f'stroke="{col}" stroke-width="1.8"/>'
                )
                lines.append(f'    <circle cx="{sx:.2f}" cy="{sy:.2f}" r="3.2" fill="{col}"/>')
        elif stype == "scatter":
            for x, y in sr["points"]:
                sx = map_x(x)
                sy = map_y(y)
                lines.append(f'    <circle cx="{sx:.2f}" cy="{sy:.2f}" r="3.5" fill="{col}" stroke="{col}" stroke-width="0.5"/>')

        lines.append("  </g>")

    # Axes & ticks & labels
    lines.append('  <g id="axes">')
    lines.append(f'    <rect x="{ml}" y="{mt}" width="{pw}" height="{ph}" fill="none" stroke="#111111" stroke-width="1.3"/>')
    for xv, lbl in zip(xt_vals, xt_lbls):
        sx = map_x(xv)
        lines.append(f'    <line x1="{sx:.2f}" y1="{mt + ph}" x2="{sx:.2f}" y2="{mt + ph + 5}" stroke="#111111" stroke-width="1.2"/>')
        lines.append(
            f'    <text x="{sx:.2f}" y="{mt + ph + 20}" text-anchor="middle" '
            f'font-family="{font_family}" font-size="12" fill="#111111">{_render_svg_tick_label(lbl, x_axis["type"])}</text>'
        )
    for yv, lbl in zip(yt_vals, yt_lbls):
        sy = map_y(yv)
        lines.append(f'    <line x1="{ml - 5}" y1="{sy:.2f}" x2="{ml}" y2="{sy:.2f}" stroke="#111111" stroke-width="1.2"/>')
        lines.append(
            f'    <text x="{ml - 9}" y="{sy + 4:.2f}" text-anchor="end" '
            f'font-family="{font_family}" font-size="12" fill="#111111">{_render_svg_tick_label(lbl, y_axis["type"])}</text>'
        )

    x_lbl = x_axis["label"] or "X"
    y_lbl = y_axis["label"] or ("Relative Height" if y_axis["type"] == "fraction" else "Y")
    lines.append(
        f'    <text id="x-axis-label" x="{ml + pw / 2:.1f}" y="{H - 18}" text-anchor="middle" '
        f'font-family="{font_family}" font-size="13" fill="#111111">{saxutils.escape(x_lbl)}</text>'
    )
    lines.append(
        f'    <text id="y-axis-label" x="22" y="{mt + ph / 2:.1f}" text-anchor="middle" '
        f'transform="rotate(-90 22 {mt + ph / 2:.1f})" '
        f'font-family="{font_family}" font-size="13" fill="#111111">{saxutils.escape(y_lbl)}</text>'
    )
    lines.append("  </g>")

    # Legend (top-right inside plot area)
    if series_results:
        max_chars = max(len(sr["name"]) for sr in series_results)
        leg_w = max(110, min(250, 44 + max_chars * 8))
        leg_h = 14 + len(series_results) * 20
        lx = ml + pw - leg_w - 10
        ly = mt + 10
        lines.append('  <g id="legend">')
        lines.append(
            f'    <rect x="{lx}" y="{ly}" width="{leg_w}" height="{leg_h}" rx="3" '
            f'fill="#ffffff" fill-opacity="0.88" stroke="#cccccc" stroke-width="0.9"/>'
        )
        for idx, sr in enumerate(series_results):
            ry = ly + 18 + idx * 20
            col = sr["color"]
            stype = sr["type"]
            if stype == "bar":
                lines.append(f'    <rect x="{lx + 10}" y="{ry - 9}" width="18" height="10" fill="{col}"/>')
            elif stype == "scatter":
                lines.append(f'    <circle cx="{lx + 19}" cy="{ry - 4}" r="3.5" fill="{col}"/>')
            else:
                lines.append(f'    <line x1="{lx + 10}" y1="{ry - 4}" x2="{lx + 28}" y2="{ry - 4}" stroke="{col}" stroke-width="2.2"/>')
            lines.append(
                f'    <text x="{lx + 36}" y="{ry}" font-family="{font_family}" font-size="12" fill="#111111">'
                f'{saxutils.escape(sr["name"])}</text>'
            )
        lines.append("  </g>")

    lines.append("</svg>\n")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_optional_preview_png(
    path: Path,
    meta: Dict[str, Any],
    x_cal: Dict[str, Any],
    y_cal: Dict[str, Any],
    series_results: List[Dict[str, Any]],
) -> bool:
    """Opportunistically render preview.png if matplotlib is available; never fail the run."""
    try:
        import matplotlib  # type: ignore

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt  # type: ignore

        fig, ax = plt.subplots(figsize=(7.2, 5.4), dpi=100)
        for sr in series_results:
            pts = sr["points"]
            if not pts:
                continue
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            if sr["type"] == "bar":
                ax.bar(xs, ys, color=sr["color"], label=sr["name"], width=0.35)
            elif sr["type"] == "stem":
                ax.vlines(xs, 0, ys, colors=sr["color"], label=sr["name"])
                ax.scatter(xs, ys, color=sr["color"], s=18)
            elif sr["type"] == "scatter":
                ax.scatter(xs, ys, color=sr["color"], label=sr["name"], s=20)
            else:
                segs = sr.get("segments") or [pts]
                for si, seg in enumerate(segs):
                    ax.plot([p[0] for p in seg], [p[1] for p in seg], color=sr["color"], label=sr["name"] if si == 0 else None)
        if meta["y_axis"]["type"] == "log":
            ax.set_yscale("log")
        if meta["x_axis"]["min"] is not None and meta["x_axis"]["max"] is not None:
            ax.set_xlim(meta["x_axis"]["min"], meta["x_axis"]["max"])
        if meta["y_axis"]["min"] is not None and meta["y_axis"]["max"] is not None:
            ax.set_ylim(meta["y_axis"]["min"], meta["y_axis"]["max"])
        ax.set_xlabel(meta["x_axis"]["label"] or "X")
        ax.set_ylabel(meta["y_axis"]["label"] or "Y")
        title = (meta.get("title") or "Digitized Preview") + " [Preview Only]"
        ax.set_title(title)
        ax.legend(loc="best", fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.35)
        fig.tight_layout()
        fig.savefig(path)
        plt.close(fig)
        return True
    except Exception:
        return False


def write_optional_debug_overlay(
    path: Path,
    img_path: Path,
    frame: Dict[str, Any],
    x_cal: Dict[str, Any],
    y_cal: Dict[str, Any],
    series_results: List[Dict[str, Any]],
) -> bool:
    """When --debug is set and Pillow is available, draw detected frame, ticks, and points on image."""
    try:
        from PIL import Image, ImageDraw  # type: ignore

        with Image.open(img_path) as im:
            ov = im.convert("RGB")
        draw = ImageDraw.Draw(ov)
        draw.rectangle([frame["x_left"], frame["y_top"], frame["x_right"], frame["y_bottom"]], outline=(255, 0, 255), width=2)
        for t in x_cal.get("matched_ticks", []):
            px = t["px"]
            draw.line([(px, frame["y_bottom"] - 6), (px, frame["y_bottom"] + 6)], fill=(0, 200, 0), width=2)
        for t in y_cal.get("matched_ticks", []):
            py = t["px"]
            draw.line([(frame["x_left"] - 6, py), (frame["x_left"] + 6, py)], fill=(0, 200, 0), width=2)
        for sr in series_results:
            for x, y in sr["points"][:: max(1, len(sr["points"]) // 120)]:
                px = data_to_px(x_cal, x)
                py = data_to_px(y_cal, y)
                draw.ellipse([px - 2, py - 2, px + 2, py + 2], outline=(255, 0, 0))
        ov.save(path)
        return True
    except Exception:
        return False


def extract_contract_fields(case_obj: Any) -> List[str]:
    """Extract required output_contract field names from case.json if present."""
    if not isinstance(case_obj, dict):
        return []
    oc = case_obj.get("output_contract")
    if isinstance(oc, list):
        return [str(x) for x in oc if isinstance(x, str)]
    if isinstance(oc, dict):
        for k in ("required_fields", "fields", "keys", "properties"):
            val = oc.get(k)
            if isinstance(val, list):
                return [str(x) for x in val if isinstance(x, str)]
            if isinstance(val, dict):
                return [str(x) for x in val.keys()]
        # Direct field map (excluding meta keys)
        meta_keys = {"schema_version", "description", "format", "output_dir", "output_directory", "files"}
        return [str(k) for k in oc.keys() if k not in meta_keys]
    return []


def apply_case_contract(
    result: Dict[str, Any],
    case_obj: Optional[Dict[str, Any]],
    outdir: Path,
    img_path: Path,
    meta_path: Path,
) -> List[str]:
    """Merge output_contract fields into result.json; return list of unfilled fields."""
    fields = extract_contract_fields(case_obj)
    if not fields:
        return []
    auto_map: Dict[str, Any] = {
        "case_id": result.get("case_id"),
        "status": result.get("status"),
        "data_csv": str((outdir / "data.csv").as_posix()),
        "csv_path": str((outdir / "data.csv").as_posix()),
        "data_path": str((outdir / "data.csv").as_posix()),
        "figure_svg": str((outdir / "figure.svg").as_posix()),
        "svg_path": str((outdir / "figure.svg").as_posix()),
        "figure_path": str((outdir / "figure.svg").as_posix()),
        "sources": [str(img_path.as_posix()), str(meta_path.as_posix())],
        "uncertainty": result.get("uncertainty"),
        "warnings": result.get("warnings"),
        "errors": result.get("errors"),
        "changes": [],
        "change_records": [],
        "series_count": len(result.get("series", [])),
        "summary": (
            f"Digitized {len(result.get('series', []))} series with status={result.get('status')} "
            f"into data.csv and editable vector figure.svg."
        ),
    }
    unfilled: List[str] = []
    for fld in fields:
        if fld in result and result[fld] is not None:
            continue
        if fld in auto_map and auto_map[fld] is not None:
            result[fld] = auto_map[fld]
        else:
            result[fld] = None
            unfilled.append(fld)
    result["unfilled_contract_fields"] = unfilled
    return unfilled


# ---------------------------------------------------------------------------
# Confidence evaluation
# ---------------------------------------------------------------------------


def assess_confidence(
    stype: str,
    pt_count: int,
    matched_px: int,
    tol_used: float,
    interp_ratio: float,
    x_cov: float,
    x_res: Optional[float],
    y_res: Optional[float],
) -> Tuple[str, str]:
    reasons = []
    if pt_count == 0 or matched_px == 0:
        return "low", "no pixels or points extracted for this series"
    if tol_used > 90.0:
        reasons.append(f"relaxed color threshold ({tol_used:.0f})")
    if stype == "line":
        if pt_count < 10:
            reasons.append(f"few extracted points ({pt_count})")
        if interp_ratio > 0.35:
            reasons.append(f"high gap interpolation ratio ({interp_ratio:.2f})")
        if x_cov < 0.25:
            reasons.append(f"low x-span coverage ({x_cov:.2f})")
    if (x_res is not None and x_res > 2.5) or (y_res is not None and y_res > 2.5):
        reasons.append(f"elevated calibration residual (x={x_res}, y={y_res})")
    if not reasons:
        return "high", "clean color match, stable calibration, and complete curve/bar extraction"
    if len(reasons) == 1 and pt_count >= 5 and tol_used <= 105.0:
        return "medium", "; ".join(reasons)
    return "low" if (pt_count < 3 or tol_used > 110.0) else "medium", "; ".join(reasons)


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------


def run_digitize(
    img_path: Path,
    meta_path: Path,
    outdir: Path,
    case_path: Optional[Path] = None,
    debug: bool = False,
    tol: float = 70.0,
) -> int:
    t0 = time.monotonic()
    outdir.mkdir(parents=True, exist_ok=True)
    warnings: List[str] = []
    errors: List[str] = []

    case_obj: Optional[Dict[str, Any]] = None
    if case_path is not None and case_path.exists():
        try:
            case_obj = json.loads(case_path.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            warnings.append(f"Failed to parse --case file '{case_path}': {exc}")

    raw_meta: Dict[str, Any] = {}
    case_id = img_path.stem
    if isinstance(case_obj, dict):
        case_id = str(case_obj.get("case_id") or case_obj.get("id") or case_id)

    result: Dict[str, Any] = {
        "case_id": case_id,
        "status": "failed",
        "outputs": {
            "data_csv": str((outdir / "data.csv").as_posix()),
            "figure_svg": str((outdir / "figure.svg").as_posix()),
            "result_json": str((outdir / "result.json").as_posix()),
        },
        "inputs": {
            "image": str(img_path.as_posix()),
            "image_sha256": sha256_file(img_path) if img_path.exists() else None,
            "meta": str(meta_path.as_posix()),
            "meta_sha256": sha256_file(meta_path) if meta_path.exists() else None,
            "case": str(case_path.as_posix()) if case_path else None,
        },
        "calibration": None,
        "series": [],
        "warnings": warnings,
        "errors": errors,
        "uncertainty": {
            "statement": "恢复结果是对图片的视觉估读，不等于找回已经丢失的原始测量记录。数值精度受像素分辨率、抗锯齿、压缩伪影及曲线遮挡影响。",
            "calibration_residual_px": {"x": None, "y": None},
            "low_confidence_series": [],
        },
        "software": {
            "python": sys.version.split()[0],
            "image_decoder": None,
            "script": "digitize.py",
            "version": SCRIPT_VERSION,
        },
        "runtime_s": 0.0,
        "unfilled_contract_fields": [],
    }

    try:
        if not img_path.exists():
            raise FileNotFoundError(f"Image file not found: {img_path}")
        if not meta_path.exists():
            raise FileNotFoundError(f"Meta file not found: {meta_path}")

        raw_meta = json.loads(meta_path.read_text(encoding="utf-8-sig"))
        if (not isinstance(case_obj, dict) or not (case_obj.get("case_id") or case_obj.get("id"))) and isinstance(raw_meta, dict):
            if raw_meta.get("case_id"):
                result["case_id"] = str(raw_meta["case_id"])

        meta, meta_warnings = normalize_meta(raw_meta)
        warnings.extend(meta_warnings)

        w, h, rgb, decoder_name = load_image_rgb(img_path)
        result["software"]["image_decoder"] = decoder_name

        bg = estimate_background(w, h, rgb)
        frame = detect_frame(w, h, rgb, warnings)
        x_ticks_px, y_ticks_px = detect_ticks_and_grid(w, h, rgb, frame, bg)

        x_cal = calibrate_axis(meta["x_axis"], x_ticks_px, frame["x_left"], frame["x_right"], is_y=False, warnings=warnings)
        y_cal = calibrate_axis(meta["y_axis"], y_ticks_px, frame["y_top"], frame["y_bottom"], is_y=True, warnings=warnings)

        result["calibration"] = {
            "image_size_px": [w, h],
            "background_rgb": list(bg),
            "frame_px": {
                "x_left": round(frame["x_left"], 2),
                "x_right": round(frame["x_right"], 2),
                "y_top": round(frame["y_top"], 2),
                "y_bottom": round(frame["y_bottom"], 2),
                "has_top_spine": frame["has_top_spine"],
                "has_right_spine": frame["has_right_spine"],
            },
            "x_axis": x_cal,
            "y_axis": y_cal,
        }
        result["uncertainty"]["calibration_residual_px"] = {
            "x": x_cal.get("residual_px"),
            "y": y_cal.get("residual_px"),
        }

        if not meta["series"]:
            raise RuntimeError("meta.json contains no series entries.")

        _auto_detect_missing_colors(w, h, rgb, frame, bg, meta["series"], warnings)
        series_rgbs = [hex_to_rgb(s["color"]) for s in meta["series"]]

        # Primary color scan at tol
        per_series, counts = _collect_series_columns(w, h, rgb, frame, series_rgbs, bg, tol=tol)
        tol_used = [tol] * len(meta["series"])

        # Adaptive relaxation up to 120 for any series with too few pixels (< 15)
        low_idxs = [idx for idx, c in enumerate(counts) if c < 15]
        if low_idxs and tol < 120.0:
            relaxed_tol = min(120.0, max(tol + 35.0, 105.0))
            per_series_r, counts_r = _collect_series_columns(w, h, rgb, frame, series_rgbs, bg, tol=relaxed_tol)
            for idx in low_idxs:
                if counts_r[idx] > counts[idx]:
                    per_series[idx] = per_series_r[idx]
                    counts[idx] = counts_r[idx]
                    tol_used[idx] = relaxed_tol
                    warnings.append(
                        f"series '{meta['series'][idx]['name']}': few pixels at tol={tol:.0f}; relaxed to tol={relaxed_tol:.0f} ({counts_r[idx]} px)."
                    )

        series_results: List[Dict[str, Any]] = []
        low_conf_names: List[str] = []

        for idx, s in enumerate(meta["series"]):
            stype = s["type"]
            sname = s["name"]
            col_ys = per_series[idx]
            segments: List[List[Tuple[float, float]]] = []
            interp_ratio = 0.0

            if stype == "line":
                pts, segments, interp_ratio, x_cov = extract_line_series(
                    col_ys, w, h, rgb, frame, bg, x_cal, y_cal, sname, warnings
                )
            elif stype == "scatter":
                pts, x_cov = extract_scatter_series(col_ys, w, h, rgb, frame, bg, x_cal, y_cal, sname, warnings)
            else:  # bar or stem
                pts, x_cov = extract_bar_or_stem_series(col_ys, stype, w, h, rgb, frame, bg, x_cal, y_cal, sname, warnings)

            conf, conf_reason = assess_confidence(
                stype, len(pts), counts[idx], tol_used[idx], interp_ratio, x_cov, x_cal.get("residual_px"), y_cal.get("residual_px")
            )
            if conf == "low":
                low_conf_names.append(sname)

            series_results.append(
                {
                    "name": sname,
                    "color": s["color"],
                    "type": stype,
                    "points": pts,
                    "segments": segments,
                    "matched_pixels": counts[idx],
                    "threshold_used": tol_used[idx],
                    "point_count": len(pts),
                    "interpolated_ratio": interp_ratio,
                    "x_coverage": x_cov,
                    "confidence": conf,
                    "confidence_reason": conf_reason,
                }
            )

        # Write outputs
        write_data_csv(outdir / "data.csv", series_results)
        write_figure_svg(outdir / "figure.svg", meta, x_cal, y_cal, series_results)

        if write_optional_preview_png(outdir / "preview.png", meta, x_cal, y_cal, series_results):
            result["outputs"]["preview_png"] = str((outdir / "preview.png").as_posix())
        if debug and write_optional_debug_overlay(outdir / "debug_overlay.png", img_path, frame, x_cal, y_cal, series_results):
            result["outputs"]["debug_overlay_png"] = str((outdir / "debug_overlay.png").as_posix())

        result["series"] = [
            {k: v for k, v in sr.items() if k not in ("points", "segments")} for sr in series_results
        ]
        result["uncertainty"]["low_confidence_series"] = low_conf_names

        empty_series = [sr["name"] for sr in series_results if sr["point_count"] == 0]
        if len(empty_series) == len(series_results):
            result["status"] = "failed"
            errors.append("No data points could be extracted for any series.")
        elif empty_series or low_conf_names:
            result["status"] = "partial"
            if empty_series:
                warnings.append(f"Zero points extracted for series: {empty_series}")
        else:
            result["status"] = "completed"

    except Exception as exc:
        result["status"] = "failed"
        errors.append(f"{type(exc).__name__}: {exc}")
        result["traceback"] = traceback.format_exc(limit=6)

    result["runtime_s"] = round(time.monotonic() - t0, 3)
    unfilled = apply_case_contract(result, case_obj, outdir, img_path, meta_path)

    (outdir / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = {
        "status": result["status"],
        "case_id": result["case_id"],
        "series_points": {s["name"]: s["point_count"] for s in result["series"]},
        "warnings_count": len(warnings),
        "errors": errors,
        "unfilled_contract_fields": unfilled,
        "runtime_s": result["runtime_s"],
    }
    print(json.dumps(summary, ensure_ascii=False))
    if unfilled:
        print(f"NOTE: Please inspect and fill unfilled_contract_fields in {outdir / 'result.json'}: {unfilled}")

    return 0 if result["status"] in ("completed", "partial") else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Digitize curve/bar/stem plot images to data.csv, figure.svg, result.json.")
    parser.add_argument("positional", nargs="*", help="<image> <meta.json> <outdir> (or <meta.json> with --inspect-meta)")
    parser.add_argument("--case", dest="case_path", default=None, help="Optional /input/case.json path")
    parser.add_argument("--inspect-meta", action="store_true", help="Print normalized meta.json and exit")
    parser.add_argument("--debug", action="store_true", help="Write debug_overlay.png if Pillow is available")
    parser.add_argument("--tol", type=float, default=70.0, help="Initial RGB color distance threshold (default: 70)")
    args = parser.parse_args(argv)

    if args.inspect_meta:
        if len(args.positional) == 1:
            meta_p = Path(args.positional[0])
        elif len(args.positional) >= 2:
            meta_p = Path(args.positional[1])
        else:
            print(json.dumps({"error": "Provide <meta.json> or <image> <meta.json> <outdir> with --inspect-meta"}))
            return 2
        raw = json.loads(meta_p.read_text(encoding="utf-8-sig"))
        norm, warns = normalize_meta(raw)
        print(json.dumps({"normalized": norm, "warnings": warns}, ensure_ascii=False, indent=2))
        return 0

    if len(args.positional) != 3:
        parser.error("Expected 3 positional arguments: <image> <meta.json> <outdir>")

    img_p = Path(args.positional[0])
    meta_p = Path(args.positional[1])
    out_p = Path(args.positional[2])
    case_p = Path(args.case_path) if args.case_path else None
    return run_digitize(img_p, meta_p, out_p, case_path=case_p, debug=args.debug, tol=args.tol)


if __name__ == "__main__":
    sys.exit(main())
