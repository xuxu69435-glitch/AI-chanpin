#!/usr/bin/env python3
"""
check_outputs.py - Pure standard-library output contract & vector-editability verifier.

CLI:
    python3 check_outputs.py <outdir> <meta.json> [--case case.json]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

# Import helper functions from sibling digitize.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
from digitize import extract_contract_fields, normalize_meta, parse_color  # noqa: E402


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def check_outputs(outdir: Path, meta_path: Path, case_path: Optional[Path] = None) -> Dict[str, Any]:
    checks: Dict[str, Dict[str, Any]] = {}

    def record(name: str, passed: bool, detail: str = "") -> None:
        checks[name] = {"passed": bool(passed), "detail": detail}

    raw_meta = json.loads(meta_path.read_text(encoding="utf-8-sig"))
    meta, _ = normalize_meta(raw_meta)
    expected_series = [s["name"] for s in meta["series"]]
    expected_colors = {s["name"]: s["color"] for s in meta["series"]}

    case_obj = None
    if case_path and case_path.exists():
        case_obj = json.loads(case_path.read_text(encoding="utf-8-sig"))

    # 1. File existence
    csv_path = outdir / "data.csv"
    svg_path = outdir / "figure.svg"
    res_path = outdir / "result.json"
    missing = [p.name for p in (csv_path, svg_path, res_path) if not p.exists()]
    record("required_files_exist", len(missing) == 0, "all present" if not missing else f"missing: {missing}")

    # 2. result.json checks
    res_obj: Optional[Dict[str, Any]] = None
    if res_path.exists():
        try:
            res_obj = json.loads(res_path.read_text(encoding="utf-8-sig"))
            ok_basic = isinstance(res_obj, dict) and bool(res_obj.get("case_id")) and res_obj.get("status") in (
                "completed",
                "partial",
                "failed",
            )
            record(
                "result_json_valid",
                ok_basic,
                f"case_id={res_obj.get('case_id')}, status={res_obj.get('status')}" if isinstance(res_obj, dict) else "not a dict",
            )
        except Exception as exc:
            record("result_json_valid", False, f"JSON parse error: {exc}")
    else:
        record("result_json_valid", False, "result.json missing")

    if res_obj is not None and case_obj is not None:
        req_fields = extract_contract_fields(case_obj)
        missing_cf = [f for f in req_fields if f not in res_obj]
        record(
            "output_contract_fields",
            len(missing_cf) == 0,
            "all present" if not missing_cf else f"missing contract fields: {missing_cf}",
        )
    else:
        record("output_contract_fields", True, "no extra contract fields required")

    # Determine expected axis ranges (from meta or result.json calibration)
    x_min = meta["x_axis"]["min"]
    x_max = meta["x_axis"]["max"]
    y_min = meta["y_axis"]["min"]
    y_max = meta["y_axis"]["max"]
    if res_obj and isinstance(res_obj.get("calibration"), dict):
        cal = res_obj["calibration"]
        if (x_min is None or x_max is None) and cal.get("x_axis", {}).get("range_data"):
            x_min, x_max = cal["x_axis"]["range_data"]
        if (y_min is None or y_max is None) and cal.get("y_axis", {}).get("range_data"):
            y_min, y_max = cal["y_axis"]["range_data"]
    if meta["y_axis"]["type"] == "fraction" and (y_min is None or y_max is None):
        y_min, y_max = 0.0, 1.0

    # 3. data.csv checks
    if csv_path.exists():
        try:
            with csv_path.open("r", encoding="utf-8", newline="") as f:
                rows = list(csv.reader(f))
            header_ok = len(rows) >= 1 and rows[0] == ["series", "x", "y"]
            record("csv_header_exact", header_ok, f"header={rows[0] if rows else None}")

            found_series = set()
            parse_errors = 0
            out_of_range = 0
            total_rows = 0

            x_pad = 0.05 * (x_max - x_min) if (x_min is not None and x_max is not None and x_max > x_min) else None
            if y_min is not None and y_max is not None and y_max > y_min:
                if meta["y_axis"]["type"] == "log" and y_min > 0:
                    y_lo = 10.0 ** (math.log10(y_min) - 0.05 * (math.log10(y_max) - math.log10(y_min)))
                    y_hi = 10.0 ** (math.log10(y_max) + 0.05 * (math.log10(y_max) - math.log10(y_min)))
                else:
                    yp = 0.05 * (y_max - y_min)
                    y_lo, y_hi = y_min - yp, y_max + yp
            else:
                y_lo = y_hi = None

            for r in rows[1:]:
                if not r:
                    continue
                total_rows += 1
                if len(r) != 3:
                    parse_errors += 1
                    continue
                s, xs, ys = r
                found_series.add(s)
                try:
                    xv = float(xs)
                    yv = float(ys)
                    if not (math.isfinite(xv) and math.isfinite(yv)):
                        parse_errors += 1
                        continue
                except ValueError:
                    parse_errors += 1
                    continue
                if x_pad is not None and not (x_min - x_pad <= xv <= x_max + x_pad):
                    out_of_range += 1
                if y_lo is not None and y_hi is not None and not (y_lo <= yv <= y_hi):
                    out_of_range += 1

            expected_set = set(expected_series)
            record(
                "csv_series_match",
                found_series == expected_set,
                f"expected={sorted(expected_set)}, found={sorted(found_series)}",
            )
            record(
                "csv_values_numeric",
                parse_errors == 0 and total_rows > 0,
                f"rows={total_rows}, parse_errors={parse_errors}",
            )
            record(
                "csv_values_in_range",
                out_of_range == 0,
                f"out_of_range={out_of_range}/{total_rows}",
            )
        except Exception as exc:
            record("csv_header_exact", False, f"CSV error: {exc}")
            record("csv_series_match", False, "skipped")
            record("csv_values_numeric", False, "skipped")
            record("csv_values_in_range", False, "skipped")
    else:
        for k in ("csv_header_exact", "csv_series_match", "csv_values_numeric", "csv_values_in_range"):
            record(k, False, "data.csv missing")

    # 4. figure.svg checks
    if svg_path.exists():
        svg_text = svg_path.read_text(encoding="utf-8-sig")
        has_data_uri = bool(re.search(r"data:image/", svg_text, re.IGNORECASE))
        try:
            root = ET.fromstring(svg_text)
            record("svg_xml_valid", _strip_ns(root.tag) == "svg", f"root_tag={_strip_ns(root.tag)}")

            has_image_tag = any(_strip_ns(el.tag).lower() == "image" for el in root.iter())
            record(
                "svg_no_embedded_raster",
                (not has_image_tag) and (not has_data_uri),
                f"image_tag={has_image_tag}, data_uri={has_data_uri}",
            )

            texts = ["".join(el.itertext()).strip() for el in root.iter() if _strip_ns(el.tag) == "text"]
            all_text = "\n".join(texts)
            x_lbl = meta["x_axis"]["label"].strip()
            y_lbl = meta["y_axis"]["label"].strip()
            has_x_lbl = (not x_lbl) or (x_lbl in all_text)
            has_y_lbl = (not y_lbl) or (y_lbl in all_text)
            record(
                "svg_editable_axis_labels",
                len(texts) >= 2 and has_x_lbl and has_y_lbl,
                f"text_nodes={len(texts)}, x_label_ok={has_x_lbl}, y_label_ok={has_y_lbl}",
            )

            # Check per-series vector primitives and exact color match
            primitive_tags = {"polyline", "path", "rect", "line", "circle", "polygon"}
            series_groups = [el for el in root.iter() if _strip_ns(el.tag) == "g" and el.attrib.get("data-name")]
            by_name = {el.attrib["data-name"]: el for el in series_groups}

            series_vec_errors = []
            for sname in expected_series:
                g_el = by_name.get(sname)
                if g_el is None:
                    series_vec_errors.append(f"missing <g data-name='{sname}'>")
                    continue
                prims = [el for el in g_el.iter() if _strip_ns(el.tag) in primitive_tags]
                if not prims:
                    series_vec_errors.append(f"no vector primitives for '{sname}'")
                    continue
                exp_col = expected_colors.get(sname)
                if exp_col:
                    col_ok = False
                    for pr in prims:
                        st = parse_color(pr.attrib.get("stroke"))
                        fl = parse_color(pr.attrib.get("fill"))
                        if st == exp_col or fl == exp_col:
                            col_ok = True
                            break
                    if not col_ok:
                        series_vec_errors.append(f"color mismatch for '{sname}' (expected {exp_col})")

            record(
                "svg_series_vectors_and_colors",
                len(series_vec_errors) == 0,
                "all series have vector primitives with matching colors" if not series_vec_errors else "; ".join(series_vec_errors),
            )
        except Exception as exc:
            record("svg_xml_valid", False, f"XML parse error: {exc}")
            record("svg_no_embedded_raster", not has_data_uri, f"data_uri={has_data_uri}")
            record("svg_editable_axis_labels", False, "skipped")
            record("svg_series_vectors_and_colors", False, "skipped")
    else:
        for k in ("svg_xml_valid", "svg_no_embedded_raster", "svg_editable_axis_labels", "svg_series_vectors_and_colors"):
            record(k, False, "figure.svg missing")

    all_passed = all(c["passed"] for c in checks.values())
    return {"passed": all_passed, "outdir": str(outdir.as_posix()), "checks": checks}


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Verify data.csv, figure.svg, and result.json outputs.")
    parser.add_argument("outdir", help="Output directory containing data.csv, figure.svg, result.json")
    parser.add_argument("meta", help="Path to meta.json")
    parser.add_argument("--case", dest="case_path", default=None, help="Optional case.json path")
    args = parser.parse_args(argv)

    report = check_outputs(Path(args.outdir), Path(args.meta), Path(args.case_path) if args.case_path else None)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
