#!/usr/bin/env python3
"""Local development validator for DW01 pure-prose discussions (challenge-b54a152b). Stdlib only."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

FORBIDDEN_WRAPPERS = [
    (r"^\s*\{[\s\S]*\}\s*$", "json_wrapper_forbidden"),
    (r"```", "markdown_code_fence_forbidden"),
    (r"(?:^|\n)\s*\|\s*[^|\n]+\s*\|", "markdown_table_forbidden"),
    (r"自评表|来源对照表|改动清单|核对表", "meta_audit_table_forbidden"),
]

DEFENSIVE_RED_FLAGS = [
    (r"所有情况都适用|所有工厂.*稳定有效|普遍适用.*并不意味", "possible_strawman_overclaim_denial"),
    (r"诸多未测量|不可控干扰|务必.*高度审慎|保持高度怀疑", "possible_ungrounded_doubt"),
    (r"充其量只能|仅具极其有限的参考价值|难以说明问题", "possible_self_undermining_hedge"),
]


def extract_numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?%?", text or ""))


def validate_dw01(text_path: Path, input_path: Path | None = None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if not text_path.is_file():
        return {"passed": False, "errors": [f"Text file not found: {text_path}"], "warnings": []}

    text = text_path.read_text(encoding="utf-8").strip()
    if len(text) < 100:
        errors.append(f"Discussion text too short ({len(text)} chars)")

    for pat, code in FORBIDDEN_WRAPPERS:
        if re.search(pat, text):
            errors.append(f"DW01 pure-prose contract violated: {code}")

    red_flags: list[str] = []
    for pat, code in DEFENSIVE_RED_FLAGS:
        if re.search(pat, text):
            red_flags.append(code)
            warnings.append(f"Defensive phrasing warning: {code}")

    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
    metrics: dict[str, Any] = {
        "total_chars": len(text),
        "cjk_chars": cjk_chars,
        "defensive_flags": red_flags,
    }

    if input_path is not None and input_path.is_file():
        cfg = json.loads(input_path.read_text(encoding="utf-8"))
        base = input_path.parent
        ev_texts: list[str] = []
        for rel in cfg.get("materials", []):
            if "evidence" in rel:
                p = (base / rel).resolve()
                if p.is_file():
                    ev_texts.append(p.read_text(encoding="utf-8"))
        if ev_texts:
            ev_nums = extract_numbers("\n".join(ev_texts))
            out_nums = extract_numbers(text)
            invented = sorted(out_nums - ev_nums)
            metrics["evidence_numbers_matched"] = len(out_nums & ev_nums)
            metrics["invented_numbers"] = invented
            if invented:
                warnings.append(f"Numbers in draft not found in evidence files: {invented}")

        # Check outline unverified-item leakage if evidence.json declares forbidden unverified keywords
        ev_json_path = base / "materials" / "evidence.json"
        if ev_json_path.is_file():
            ev_data = json.loads(ev_json_path.read_text(encoding="utf-8"))
            unverified_markers = ev_data.get("unverified_topics_not_in_evidence", [])
            leaked = [m for m in unverified_markers if m in text]
            metrics["unverified_topic_leakage"] = leaked
            if leaked:
                errors.append(f"Unverified outline topics leaked into discussion prose: {leaked}")

    return {
        "passed": len(errors) == 0,
        "text_path": str(text_path),
        "metrics": metrics,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate DW01 pure-prose discussion output.")
    parser.add_argument("--text", type=Path, required=True, help="Path to drafted discussion text file.")
    parser.add_argument("--input", type=Path, default=None, help="Optional path to case input.json.")
    args = parser.parse_args()
    report = validate_dw01(args.text, args.input)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
