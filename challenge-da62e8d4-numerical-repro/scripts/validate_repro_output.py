#!/usr/bin/env python3
"""
validate_repro_output.py - 10-gate automated contract, evidence locator, tolerance arithmetic,
and non-overclaim firewall validator for challenge-da62e8d4 (numerical method verification).

Pure Python 3 standard library only.

CLI:
    python3 validate_repro_output.py --result /app/output/result.json [--case /input/case.json] [--strict]
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
from repro_kit import parse_output_contract  # noqa: E402

ALLOWED_PROVENANCE_CLASSES = {
    "paper_explicit",
    "code_default_or_inferred",
    "trial_configured_or_assumed",
    "unreported_missing",
}

ALLOWED_EVIDENCE_STATUSES = {
    "explainable_confirmed",
    "insufficient_evidence",
    "within_expected_tolerance",
}

ALLOWED_TOP_STATUSES = {
    "completed",
    "success",
    "partial",
    "partially_reproduced",
    "insufficient_evidence",
    "unable_to_determine",
    "failed",
    "verified",
    "unverified",
    "not_reproduced",
}

# Phrases that falsely claim an organizer synthetic trial is an original-author run or full PMLB reproduction
FORBIDDEN_OVERCLAIM_PATTERNS = [
    r"已完成全量\s*PMLB\s*复现",
    r"证明原作者代码完全无误",
    r"100%\s*复现了原论文全部实验",
    r"full\s+PMLB\s+benchmark\s+was\s+reproduced",
    r"executed\s+the\s+original\s+authors'\s+full\s+repository",
]


def validate_result(
    result_path: Path,
    case_path: Optional[Path] = None,
    strict: bool = False,
) -> Dict[str, Any]:
    gates: Dict[str, Dict[str, Any]] = {}
    warnings: List[str] = []

    def record(gate: str, passed: bool, detail: str) -> None:
        gates[gate] = {"passed": bool(passed), "detail": detail}

    if not result_path.exists():
        record("g01_json_parse_and_case_id", False, f"Missing result file: {result_path}")
        return {"passed": False, "gates": gates, "warnings": warnings}

    try:
        res = json.loads(result_path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        record("g01_json_parse_and_case_id", False, f"Invalid JSON: {exc}")
        return {"passed": False, "gates": gates, "warnings": warnings}

    if not isinstance(res, dict):
        record("g01_json_parse_and_case_id", False, "Root of result.json must be a JSON object")
        return {"passed": False, "gates": gates, "warnings": warnings}

    case_obj: Dict[str, Any] = {}
    if case_path and case_path.exists():
        case_obj = json.loads(case_path.read_text(encoding="utf-8-sig"))

    # Gate 1: case_id match
    exp_cid = case_obj.get("case_id") or case_obj.get("id")
    got_cid = res.get("case_id")
    cid_ok = bool(got_cid) and (exp_cid is None or str(got_cid) == str(exp_cid))
    record("g01_json_parse_and_case_id", cid_ok, f"case_id={got_cid} (expected={exp_cid or 'any non-empty'})")

    # Gate 2: case.json output_contract fields completeness
    contract_info = parse_output_contract(case_obj) if case_obj else {"required_fields": []}
    req_fields = contract_info["required_fields"]
    missing_cf = [f for f in req_fields if f not in res]
    null_cf = [f for f in req_fields if f in res and res[f] is None]
    if null_cf:
        warnings.append(f"Contract fields present with null value (ensure justified if optional): {null_cf}")
    record(
        "g02_output_contract_fields",
        len(missing_cf) == 0 and (not strict or len(null_cf) == 0),
        "all required contract fields present" if not missing_cf else f"missing fields: {missing_cf}",
    )

    # Gate 3: Harbor core pillars (status, sources, uncertainty, change_records)
    st_val = res.get("status")
    st_code = st_val.get("code") if isinstance(st_val, dict) else st_val
    has_pillars = (
        str(st_code) in ALLOWED_TOP_STATUSES
        and isinstance(res.get("sources"), list)
        and len(res.get("sources", [])) > 0
        and res.get("uncertainty") is not None
        and isinstance(res.get("change_records"), list)
        and len(res.get("change_records", [])) > 0
    )
    record(
        "g03_harbor_core_pillars",
        has_pillars,
        f"status={st_code}, sources={len(res.get('sources') or [])}, change_records={len(res.get('change_records') or [])}",
    )

    # Gate 4: Scope & Non-Overclaim Firewall
    sb = res.get("scope_boundary")
    raw_dump = json.dumps(res, ensure_ascii=False)
    overclaim_hits = [pat for pat in FORBIDDEN_OVERCLAIM_PATTERNS if re.search(pat, raw_dump, re.IGNORECASE)]
    sb_ok = (
        isinstance(sb, dict)
        and sb.get("is_original_author_run") is False
        and sb.get("is_physical_experiment") is False
        and sb.get("is_full_pmlb_reproduction") is False
        and bool(sb.get("statement"))
        and len(overclaim_hits) == 0
    )
    record(
        "g04_non_overclaim_firewall",
        sb_ok,
        "scope boundaries explicit, 0 overclaim phrases" if sb_ok else f"scope_boundary invalid or overclaim hits: {overclaim_hits}",
    )

    # Gate 5: Missing original materials explicitly preserved (not silently skipped)
    missing_mats = res.get("missing_materials")
    mm_ok = isinstance(missing_mats, list)
    record(
        "g05_missing_materials_logged",
        mm_ok,
        f"missing_materials entries={len(missing_mats) if isinstance(missing_mats, list) else 'not_a_list'}",
    )

    # Gate 6: Environment snapshot verification
    env = res.get("environment_snapshot")
    env_ok = isinstance(env, dict) and bool(env.get("python_version")) and isinstance(env.get("installed_scientific_packages"), dict)
    record("g06_environment_snapshot", env_ok, f"python={env.get('python_version') if isinstance(env, dict) else None}")

    # Gate 7: Parameter provenance tri-partition & locators
    params = res.get("parameter_alignment")
    param_errors = []
    if not isinstance(params, list) or len(params) == 0:
        param_errors.append("parameter_alignment must be a non-empty list")
    else:
        for idx, p in enumerate(params):
            if not isinstance(p, dict):
                param_errors.append(f"item {idx} not a dict")
                continue
            pcls = p.get("provenance_class")
            if pcls not in ALLOWED_PROVENANCE_CLASSES:
                param_errors.append(f"item {idx} ('{p.get('parameter')}'): invalid provenance_class '{pcls}'")
            if not (p.get("paper_locator") or p.get("candidate_a_locator") or p.get("candidate_b_locator")):
                param_errors.append(f"item {idx} ('{p.get('parameter')}'): missing paper/code locator")
    record(
        "g07_parameter_provenance_and_locators",
        len(param_errors) == 0,
        f"parameters={len(params) if isinstance(params, list) else 0}" if not param_errors else "; ".join(param_errors[:5]),
    )

    # Gate 8: Candidate runs (at least 2 candidate methods executed or explicitly accounted for)
    cruns = res.get("candidate_runs")
    crun_ok = isinstance(cruns, list) and len(cruns) >= 2 and all(
        isinstance(r, dict) and bool(r.get("candidate_id")) and bool(r.get("command")) and ("exit_code" in r)
        for r in cruns
    )
    record(
        "g08_two_candidate_methods_executed",
        crun_ok,
        f"candidate_runs={len(cruns) if isinstance(cruns, list) else 0} (requires >=2 with command & exit_code)",
    )

    # Gate 9: Pre-agreed tolerance arithmetic verification
    tols = res.get("tolerance_comparisons")
    tol_errors = []
    if not isinstance(tols, list) or len(tols) == 0:
        tol_errors.append("tolerance_comparisons must be a non-empty list")
    else:
        for idx, t in enumerate(tols):
            if not isinstance(t, dict):
                tol_errors.append(f"tol[{idx}] not a dict")
                continue
            if not t.get("tolerance_source"):
                tol_errors.append(f"tol[{idx}] ('{t.get('metric_name')}'): missing tolerance_source")
            tv = t.get("target_value")
            mv = t.get("measured_value")
            ttype = str(t.get("tolerance_type", "abs")).lower()
            tol_v = t.get("tolerance_value")
            wt = t.get("within_tolerance")
            if isinstance(tv, (int, float)) and isinstance(mv, (int, float)) and ttype in ("abs", "rel", "relative") and isinstance(tol_v, (int, float)):
                adiff = abs(float(mv) - float(tv))
                rdiff = adiff / max(abs(float(tv)), 1e-15)
                exp_wt = (rdiff <= float(tol_v) + 1e-9) if ttype in ("rel", "relative") else (adiff <= float(tol_v) + 1e-9)
                if wt is not exp_wt:
                    tol_errors.append(
                        f"tol[{idx}] ('{t.get('metric_name')}'): within_tolerance={wt} contradicts arithmetic ({exp_wt})"
                    )
    record(
        "g09_tolerance_arithmetic_exact",
        len(tol_errors) == 0,
        f"comparisons={len(tols) if isinstance(tols, list) else 0}" if not tol_errors else "; ".join(tol_errors[:5]),
    )

    # Gate 10: Discrepancy attributions (explainable vs insufficient_evidence + close-number trap check)
    attrs = res.get("discrepancy_attributions")
    attr_errors = []
    if not isinstance(attrs, list) or len(attrs) == 0:
        attr_errors.append("discrepancy_attributions must be a non-empty list")
    else:
        for idx, a in enumerate(attrs):
            if not isinstance(a, dict):
                attr_errors.append(f"attr[{idx}] not a dict")
                continue
            es = a.get("evidence_status")
            if es not in ALLOWED_EVIDENCE_STATUSES:
                attr_errors.append(f"attr[{idx}]: invalid evidence_status '{es}' (allowed: {sorted(ALLOWED_EVIDENCE_STATUSES)})")
            if not a.get("evidence"):
                attr_errors.append(f"attr[{idx}]: missing evidence string/locators")
    record(
        "g10_discrepancy_attribution_rigor",
        len(attr_errors) == 0,
        f"attributions={len(attrs) if isinstance(attrs, list) else 0}" if not attr_errors else "; ".join(attr_errors[:5]),
    )

    all_passed = all(g["passed"] for g in gates.values())
    return {
        "passed": all_passed,
        "result_path": result_path.as_posix(),
        "gates_passed": f"{sum(1 for g in gates.values() if g['passed'])}/{len(gates)}",
        "gates": gates,
        "warnings": warnings,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Validate numerical reproduction result.json against 10 quality gates.")
    parser.add_argument("--result", required=True, help="Path to /app/output/result.json")
    parser.add_argument("--case", dest="case_path", default=None, help="Optional /input/case.json path")
    parser.add_argument("--strict", action="store_true", help="Fail if any required contract field is null")
    args = parser.parse_args(argv)

    report = validate_result(Path(args.result), Path(args.case_path) if args.case_path else None, strict=args.strict)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
