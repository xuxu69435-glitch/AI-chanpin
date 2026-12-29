#!/usr/bin/env python3
"""Objective evaluator & offline raw-snapshot bundler for V3 A/B (12 runs)."""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

PKG_ROOT = Path(r"c:\bs\aicp\challenge-4ca18f1d-terminology")
AB_WORK = Path(r"c:\bs\aicp\work\ab3")
AB_RAW = Path(r"c:\bs\aicp\challenge-4ca18f1d-ab-raw")
FULLTEXT_DIR = Path(r"c:\bs\aicp\work\selfbuilt\fulltext")
BRAIN_DIR = Path(r"C:\Users\zexu6\.gemini\antigravity\brain")

sys.path.insert(0, str(PKG_ROOT / "scripts"))
import validate_outputs  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_ab2  # noqa: E402


def load_raw_files(case_dir: Path) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for fname in validate_outputs.REQUIRED_FILES:
        fp = case_dir / fname
        if not fp.is_file():
            continue
        if fname.endswith(".json"):
            try:
                out[fname] = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                out[fname] = fp.read_text(encoding="utf-8", errors="ignore")
        else:
            out[fname] = fp.read_text(encoding="utf-8", errors="ignore")
    return out


def main() -> int:
    manifest_path = AB_WORK / "run_manifest.json"
    runs_meta = json.loads(manifest_path.read_text(encoding="utf-8"))
    ak_path = AB_RAW / "answer-key.json"
    ak_obj = json.loads(ak_path.read_text(encoding="utf-8"))
    ak_canonical = (json.dumps(ak_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    ak_sha = hashlib.sha256(ak_canonical).hexdigest()

    records: List[Dict[str, Any]] = []
    paired_snapshots: List[Dict[str, Any]] = []

    for item in runs_meta:
        group = item["group"]
        case_id = item["case_id"]
        rnd = item["round"]
        conv_id = item["conversation_id"]
        out_dir = AB_WORK / group / case_id / rnd
        inp_path = PKG_ROOT / "tasks" / "selfbuilt" / case_id / "input.json"
        cfg = json.loads(inp_path.read_text(encoding="utf-8"))
        target = int(cfg["target_term_count"])

        # Fair evaluation: report BOTH lenient alias run-log keys (strict_runlog_keys=False,
        # so Baseline is never penalized for choosing reasonable aliases like tools_used/start_time)
        # AND strict canonical schema (strict_runlog_keys=True).
        vrep = validate_outputs.validate_case(out_dir, inp_path, FULLTEXT_DIR, strict_runlog_keys=False)
        vrep_strict = validate_outputs.validate_case(out_dir, inp_path, FULLTEXT_DIR, strict_runlog_keys=True)
        hit, total, detail = eval_ab2.eval_checklist(case_id, out_dir, vrep)
        tmet = eval_ab2.transcript_metrics(conv_id)

        m = vrep["metrics"]
        collected = m["collected_terms"]
        ev_rows = m["evidence_records"]
        mat_rate = m["material_quote_match_rate"]
        ft_rate = m["fulltext_quote_match_rate"]
        unmatched_mat = round((1.0 - mat_rate) * ev_rows) if (mat_rate is not None and ev_rows) else 0
        unmatched_ft = round((1.0 - ft_rate) * ev_rows) if (ft_rate is not None and ev_rows) else 0

        records.append(
            {
                "group": group,
                "case_id": case_id,
                "round": rnd,
                "conversation_id": conv_id,
                "validation_passed": vrep["passed"],
                "contract_errors": len(vrep["errors"]),
                "strict_validation_passed": vrep_strict["passed"],
                "strict_contract_errors": len(vrep_strict["errors"]),
                "contract_warnings": len(vrep["warnings"]),
                "error_samples": vrep["errors"][:5],
                "strict_error_samples": vrep_strict["errors"][:5],
                "checklist_hits": hit,
                "checklist_total": total,
                "checklist_rate": round(hit / total, 4) if total else 0.0,
                "checklist_detail": detail,
                "collected_terms": collected,
                "pending_terms": m["pending_terms"],
                "target_term_count": target,
                "target_deviation": collected - target,
                "unmatched_material_quotes": unmatched_mat,
                "unmatched_fulltext_quotes": unmatched_ft,
                "evidence_records": ev_rows,
                "evidence_link_rate": m["evidence_link_rate"],
                "request_coverage": m["request_coverage"],
                "actual_model": tmet.get("actual_model"),
                "tool_calls": tmet["tool_calls"],
                "wall_seconds": tmet["wall_seconds"],
                "started_at": tmet.get("started_at"),
                "finished_at": tmet.get("finished_at"),
            }
        )

        # Bundle full unedited r1 7-file raw outputs for offline verification inside /app/submission!
        if rnd == "r1":
            paired_snapshots.append(
                {
                    "group": group,
                    "case_id": case_id,
                    "round": rnd,
                    "conversation_id": conv_id,
                    "files": load_raw_files(out_dir),
                }
            )

    def summarize(group_name: str) -> Dict[str, Any]:
        sub = [r for r in records if r["group"] == group_name]
        n = len(sub)
        tools = [r["tool_calls"] for r in sub if r["tool_calls"] is not None]
        walls = [r["wall_seconds"] for r in sub if r["wall_seconds"] is not None]
        return {
            "runs": n,
            "pass_rate": round(sum(1 for r in sub if r["validation_passed"]) / n, 4),
            "mean_contract_errors": round(sum(r["contract_errors"] for r in sub) / n, 2),
            "strict_pass_rate": round(sum(1 for r in sub if r["strict_validation_passed"]) / n, 4),
            "mean_strict_contract_errors": round(sum(r["strict_contract_errors"] for r in sub) / n, 2),
            "mean_checklist_rate": round(sum(r["checklist_rate"] for r in sub) / n, 4),
            "total_unmatched_quotes": sum(max(r["unmatched_material_quotes"], r["unmatched_fulltext_quotes"]) for r in sub),
            "mean_abs_target_deviation": round(sum(abs(r["target_deviation"]) for r in sub) / n, 2),
            "mean_tool_calls": round(sum(tools) / len(tools), 2) if tools else None,
            "mean_wall_seconds": round(sum(walls) / len(walls), 1) if walls else None,
        }

    bundle_out = {
        "schema_version": "ab-evidence@3.0",
        "note": "本文件同时包含 12 次 V3 A/B 对照实验的轨迹客观统计指标、冻结 answer-key 及其 SHA-256，以及 r1 轮 S01/S02/S03 基础组与 Skill 组全部 6 份未删改原始 7 文件输出，供离线环境通过 `python3 scripts/termlib.py verify-ab` 直接解包复验。",
        "answer_key_sha256": ak_sha,
        "answer_key": ak_obj,
        "summary": {
            "baseline": summarize("baseline"),
            "skill": summarize("skill"),
        },
        "runs": records,
        "paired_raw_snapshots": paired_snapshots,
    }
    out_p = PKG_ROOT / "runs" / "ab-evidence.json"
    out_p.write_text(json.dumps(bundle_out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"summary": bundle_out["summary"], "bundle_bytes": out_p.stat().st_size}, ensure_ascii=False, indent=2))
    for r in records:
        print(
            f"{r['case_id']} {r['round']} {r['group']:<8} "
            f"lenient_pass={str(r['validation_passed']):<5} err={r['contract_errors']} "
            f"strict_pass={str(r['strict_validation_passed']):<5} strict_err={r['strict_contract_errors']} "
            f"chk={r['checklist_hits']}/{r['checklist_total']} ({r['checklist_rate']*100:.1f}%) "
            f"col={r['collected_terms']}/{r['target_term_count']} pend={r['pending_terms']} "
            f"tools={r['tool_calls']} wall={r['wall_seconds']}s model={r['actual_model']} errs={r['error_samples']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
