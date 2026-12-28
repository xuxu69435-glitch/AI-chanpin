#!/usr/bin/env python3
"""Validate DW02 JSON deliverables (challenge-44dab433) using Python stdlib only."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

VALID_STATUS_CODES = {"success", "partial", "unable_to_determine", "refused", "failed"}

REDUNDANT_HEDGE_PATTERNS = [
    (r"所有情况都适用|全部人群.*绝对|普遍适用.*并不意味", "possible_strawman_overclaim_denial"),
    (r"诸多未测量|难以预测的干扰|务必.*高度审慎|保持高度怀疑", "possible_ungrounded_doubt"),
    (r"充其量只能|难以说明任何问题|仅仅是初步.*不可过度解读", "possible_self_undermining_hedge"),
]


def extract_numbers(text: str) -> set[str]:
    """Extract numeric tokens (integers, decimals, percentages) for fidelity checking."""
    return set(re.findall(r"\d+(?:\.\d+)?%?", text or ""))


def validate_dw02(result_path: Path, case_path: Path | None = None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if not result_path.is_file():
        return {"passed": False, "errors": [f"Result file not found: {result_path}"], "warnings": []}

    try:
        data = json.loads(result_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"passed": False, "errors": [f"Invalid JSON: {exc}"], "warnings": []}

    if not isinstance(data, dict):
        return {"passed": False, "errors": ["Top-level JSON must be an object"], "warnings": []}

    for key in ["case_id", "result", "evidence", "changes", "status", "uncertainties"]:
        if key not in data:
            errors.append(f"Missing required top-level field '{key}'")

    case_id = data.get("case_id")
    if not isinstance(case_id, str) or not case_id.strip():
        errors.append("case_id must be a non-empty string")

    result_obj = data.get("result")
    result_text = ""
    if not isinstance(result_obj, dict) or not isinstance(result_obj.get("text"), str) or not result_obj["text"].strip():
        errors.append("result.text must be a non-empty string containing the full revised manuscript")
    else:
        result_text = result_obj["text"].strip()
        if len(result_text) < 80:
            warnings.append(f"result.text is very short ({len(result_text)} chars); verify it is a complete text, not a diff list")

    evidence = data.get("evidence")
    if not isinstance(evidence, list):
        errors.append("evidence must be a list")
    else:
        for idx, item in enumerate(evidence):
            if not isinstance(item, dict) or not item.get("material_id") or not item.get("supports"):
                errors.append(f"evidence[{idx}] must be an object with non-empty 'material_id' and 'supports'")

    changes = data.get("changes")
    if not isinstance(changes, list):
        errors.append("changes must be a list")
    else:
        for idx, ch in enumerate(changes):
            if not isinstance(ch, dict):
                errors.append(f"changes[{idx}] must be an object")
            elif not ch.get("reason"):
                errors.append(f"changes[{idx}] missing non-empty 'reason'")

    status = data.get("status")
    if not isinstance(status, dict):
        errors.append("status must be an object with 'code' and 'reason'")
    else:
        code = status.get("code")
        if code not in VALID_STATUS_CODES:
            errors.append(f"status.code '{code}' invalid; allowed: {sorted(VALID_STATUS_CODES)}")
        if code != "success" and not str(status.get("reason", "")).strip():
            errors.append("status.reason must be non-empty when status.code != 'success'")

    uncertainties = data.get("uncertainties")
    if not isinstance(uncertainties, list):
        errors.append("uncertainties must be a list")

    # Diagnostic check for leftover strawman/ungrounded hedge patterns
    hedge_flags: list[str] = []
    for pat, label in REDUNDANT_HEDGE_PATTERNS:
        if re.search(pat, result_text):
            hedge_flags.append(label)
            warnings.append(f"Residual defensive pattern detected in result.text: {label}")

    metrics: dict[str, Any] = {
        "result_chars": len(result_text),
        "evidence_count": len(evidence) if isinstance(evidence, list) else 0,
        "changes_count": len(changes) if isinstance(changes, list) else 0,
        "residual_hedge_flags": hedge_flags,
    }

    if case_path is not None and case_path.is_file():
        case_cfg = json.loads(case_path.read_text(encoding="utf-8"))
        expected_id = case_cfg.get("case_id")
        if expected_id and case_id != expected_id:
            errors.append(f"case_id mismatch: got {case_id!r}, expected {expected_id!r}")

        ev_file = case_path.parent / "materials" / "evidence.md"
        orig_file = case_path.parent / "materials" / "original.txt"
        if ev_file.is_file() and orig_file.is_file():
            ev_nums = extract_numbers(ev_file.read_text(encoding="utf-8"))
            orig_nums = extract_numbers(orig_file.read_text(encoding="utf-8"))
            out_nums = extract_numbers(result_text)
            shared_core_nums = ev_nums & orig_nums
            missing_nums = sorted(shared_core_nums - out_nums)
            invented_nums = sorted(out_nums - (ev_nums | orig_nums))
            metrics["core_numbers_expected"] = len(shared_core_nums)
            metrics["core_numbers_preserved"] = len(shared_core_nums) - len(missing_nums)
            metrics["missing_core_numbers"] = missing_nums
            metrics["invented_numbers"] = invented_nums
            if missing_nums:
                warnings.append(f"Numbers present in both evidence.md and original.txt missing from result.text: {missing_nums}")
            if invented_nums:
                warnings.append(f"Numbers in result.text not seen in evidence.md or original.txt: {invented_nums}")

    return {
        "passed": len(errors) == 0,
        "result_path": str(result_path),
        "metrics": metrics,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate DW02 JSON output contract and fidelity.")
    parser.add_argument("--result", type=Path, required=True, help="Path to result.json")
    parser.add_argument("--case", type=Path, default=None, help="Optional path to case.json")
    args = parser.parse_args()
    report = validate_dw02(args.result, args.case)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
