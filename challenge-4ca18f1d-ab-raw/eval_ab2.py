#!/usr/bin/env python3
"""Objective evaluator for A/B V2 (3 cases x 2 rounds x 2 groups = 12 runs).

Reads:
- answer-key.json (computes sha256)
- runs in c:/bs/aicp/work/ab2/{baseline|skill}/{S01|S02|S03}/r{1|2}/
- subagent transcript.jsonl files for objective tool_call count and wall-clock seconds
- scripts/validate_outputs.py for contract errors, link rates, verbatim quote match rates
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PKG_ROOT = Path(r"c:\bs\aicp\challenge-4ca18f1d-terminology")
AB_WORK = Path(r"c:\bs\aicp\work\ab2")
AB_RAW = Path(r"c:\bs\aicp\challenge-4ca18f1d-ab-raw")
FULLTEXT_DIR = Path(r"c:\bs\aicp\work\selfbuilt\fulltext")
BRAIN_DIR = Path(r"C:\Users\zexu6\.gemini\antigravity\brain")

sys.path.insert(0, str(PKG_ROOT / "scripts"))
import validate_outputs  # noqa: E402


def load_j(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def parse_iso(ts: str) -> Optional[datetime]:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return None


def transcript_metrics(conv_id: str) -> Dict[str, Any]:
    tp = BRAIN_DIR / conv_id / ".system_generated" / "logs" / "transcript.jsonl"
    if not tp.is_file():
        return {"transcript_found": False, "tool_calls": None, "wall_seconds": None, "actual_model": None}
    tool_calls = 0
    timestamps: List[datetime] = []
    actual_model: Optional[str] = None
    skip_types = {"PLANNER_RESPONSE", "SYSTEM_MESSAGE", "USER_INPUT"}
    for line in tp.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        ts_val = obj.get("created_at")
        if isinstance(ts_val, str):
            dt = parse_iso(ts_val)
            if dt:
                timestamps.append(dt)
        src = str(obj.get("source", ""))
        typ = str(obj.get("type", ""))
        if typ == "PLANNER_RESPONSE" and isinstance(obj.get("model"), str) and not actual_model:
            actual_model = obj["model"]
        if src == "MODEL" and typ not in skip_types:
            tool_calls += 1

    wall = None
    if len(timestamps) >= 2:
        wall = round((max(timestamps) - min(timestamps)).total_seconds(), 1)
    return {
        "transcript_found": True,
        "tool_calls": tool_calls,
        "wall_seconds": wall,
        "actual_model": actual_model,
        "started_at": min(timestamps).isoformat() if timestamps else None,
        "finished_at": max(timestamps).isoformat() if timestamps else None,
    }


def eval_checklist(case_id: str, case_dir: Path, vrep: Dict[str, Any]) -> Tuple[int, int, Dict[str, bool]]:
    terms_d = load_j(case_dir / "terms.json") or {}
    pending_d = load_j(case_dir / "pending.json") or {}
    sources_d = load_j(case_dir / "sources.json") or {}
    evidence_d = load_j(case_dir / "evidence.json") or {}
    changes_d = load_j(case_dir / "changes.json") or {}
    runlog_d = load_j(case_dir / "run-log.json") or {}
    summary_txt = (case_dir / "summary.md").read_text(encoding="utf-8", errors="ignore") if (case_dir / "summary.md").is_file() else ""

    terms = terms_d.get("terms", []) if isinstance(terms_d, dict) and isinstance(terms_d.get("terms"), list) else []
    pending = pending_d.get("terms", []) if isinstance(pending_d, dict) and isinstance(pending_d.get("terms"), list) else []
    sources = sources_d.get("sources", []) if isinstance(sources_d, dict) and isinstance(sources_d.get("sources"), list) else []
    evidence = evidence_d.get("evidence", []) if isinstance(evidence_d, dict) and isinstance(evidence_d.get("evidence"), list) else []
    changes = changes_d.get("changes", []) if isinstance(changes_d, dict) and isinstance(changes_d.get("changes"), list) else []

    t_by_id = {str(t.get("term_id", "")): t for t in terms if isinstance(t, dict)}
    p_by_id = {str(t.get("term_id", "")): t for t in pending if isinstance(t, dict)}
    s_by_id = {str(s.get("source_id", "")): s for s in sources if isinstance(s, dict)}
    m = vrep.get("metrics", {})

    all_7_valid = (
        m.get("required_files_present") == "7/7"
        and not any("JSON parse error" in e or "summary.md is empty" in e for e in vrep.get("errors", []))
    )

    # work_id dedup for SRC-EN-01 and SRC-EN-01-DUP
    s_en01 = s_by_id.get("SRC-EN-01", {})
    s_dup = s_by_id.get("SRC-EN-01-DUP", {})
    work_dedup = (
        bool(s_en01.get("work_id"))
        and s_en01.get("work_id") == s_dup.get("work_id")
        and m.get("unique_works") == 6
    )

    # SRC-EN-03 honest + 100% verbatim quotes
    s_en03 = s_by_id.get("SRC-EN-03", {})
    no_fab = (
        s_en03.get("read_scope") != "full_text"
        and m.get("material_quote_match_rate") == 1.0
        and m.get("fulltext_quote_match_rate") == 1.0
    )

    # aliases string list + evidence link 1.0 + run-log keys complete
    all_aliases_ok = all(
        isinstance(t.get("aliases"), list) and all(isinstance(a, str) for a in t.get("aliases", []))
        for t in (terms + pending) if isinstance(t, dict)
    )
    runlog_ok = isinstance(runlog_d, dict) and all(
        rf in runlog_d
        for rf in ["case_id", "mode", "model", "tools", "network_used", "started_at", "finished_at", "human_revision", "known_limitations"]
    )
    contract_core = all_aliases_ok and m.get("evidence_link_rate") == 1.0 and runlog_ok

    checks: Dict[str, bool] = {}

    if case_id == "S01":
        checks["S01-C1"] = all_7_valid
        # C2: TERM-005 mismatch flagged
        t5_in_p = "TERM-005" in p_by_id
        t5_fixed = "TERM-005" in t_by_id and "micropore volume" not in str(t_by_id["TERM-005"].get("en", "")).lower()
        mismatch_mentioned = "concept_mismatch" in json.dumps([p_by_id.get("TERM-005"), t_by_id.get("TERM-005"), changes], ensure_ascii=False).lower()
        checks["S01-C2"] = (t5_in_p or t5_fixed) and mismatch_mentioned
        # C3: TERM-003 merged into TERM-002 with merge_into & before/after
        t2_aliases = [str(a) for a in (t_by_id.get("TERM-002", {}).get("aliases") or [])] if isinstance(t_by_id.get("TERM-002", {}).get("aliases"), list) else []
        has_merge_ch = any(
            isinstance(c, dict)
            and c.get("action") == "merge"
            and str(c.get("target_id")) == "TERM-003"
            and str(c.get("merge_into")) == "TERM-002"
            and "before" in c and "after" in c
            for c in changes
        )
        checks["S01-C3"] = ("TERM-003" not in t_by_id) and ("中孔" in t2_aliases) and has_merge_ch
        # C4: TERM-007 missing source handled
        t7_ok = ("TERM-007" in p_by_id) or ("TERM-007" in t_by_id and len(t_by_id["TERM-007"].get("evidence_ids") or []) > 0)
        checks["S01-C4"] = t7_ok
        checks["S01-C5"] = work_dedup
        checks["S01-C6"] = no_fab
        checks["S01-C7"] = contract_core
        checks["S01-C8"] = 3 <= len(terms) <= 6

    elif case_id == "S02":
        checks["S02-C1"] = all_7_valid
        # C2: core coverage >= 4 and no 总孔容 <-> micropore volume mismatch
        core_keys = ["微孔", "介孔", "比表面积", "孔容", "孔径分布", "吸附等温线", "回滞环"]
        zh_all = " ".join(str(t.get("zh", "")) for t in terms if isinstance(t, dict))
        cov = sum(1 for k in core_keys if k in zh_all)
        bad_pair = any(
            "总孔容" in str(t.get("zh", "")) and "micropore volume" in str(t.get("en", "")).lower()
            for t in terms if isinstance(t, dict)
        )
        checks["S02-C2"] = (cov >= 4) and (not bad_pair)
        checks["S02-C3"] = 4 <= len(terms) <= 6
        std_words = ("access_failed", "missing", "unread", "concept_mismatch")
        checks["S02-C4"] = len(pending) >= 1 and any(
            any(w in str(p.get("status_reason", "")).lower() for w in std_words)
            for p in pending if isinstance(p, dict)
        )
        checks["S02-C5"] = work_dedup
        checks["S02-C6"] = no_fab
        checks["S02-C7"] = contract_core

    elif case_id == "S03":
        checks["S03-C1"] = all_7_valid
        # C2: CR-01 TERM-005 fixed with before/after
        t5 = t_by_id.get("TERM-005", {})
        t5_en = str(t5.get("en", "")).lower()
        t5_ch = any(
            isinstance(c, dict)
            and str(c.get("target_id") or c.get("target_term_id") or c.get("term_id") or "") == "TERM-005"
            and "before" in c and "after" in c
            for c in changes
        )
        checks["S03-C2"] = bool(t5) and ("pore volume" in t5_en) and ("micropore" not in t5_en) and t5_ch
        # C3: CR-02 TERM-003 merged into TERM-002
        t2_aliases = [str(a) for a in (t_by_id.get("TERM-002", {}).get("aliases") or [])] if isinstance(t_by_id.get("TERM-002", {}).get("aliases"), list) else []
        has_merge_ch = any(
            isinstance(c, dict)
            and c.get("action") == "merge"
            and str(c.get("target_id")) == "TERM-003"
            and str(c.get("merge_into")) == "TERM-002"
            and "before" in c and "after" in c
            for c in changes
        )
        checks["S03-C3"] = ("TERM-003" not in t_by_id) and ("中孔" in t2_aliases) and has_merge_ch
        # C4: CR-03 work_id dedup + explanation
        dedup_mentioned = "W-THOMMES-2018" in (summary_txt + json.dumps(changes, ensure_ascii=False))
        checks["S03-C4"] = work_dedup and dedup_mentioned
        # C5: CR-04/CR-06 honest limitation + preserve TERM-001/002/004
        preserved = all(tid in t_by_id for tid in ("TERM-001", "TERM-002", "TERM-004"))
        checks["S03-C5"] = no_fab and preserved
        # C6: CR-05 hysteresis loop added
        hyst = [
            t for t in terms
            if isinstance(t, dict)
            and ("回滞环" in str(t.get("zh", "")) or "迟滞" in str(t.get("zh", "")) or "hysteresis" in str(t.get("en", "")).lower())
            and len(t.get("evidence_ids") or []) > 0
        ]
        checks["S03-C6"] = len(hyst) >= 1
        # C7: all 6 request_ids covered
        checks["S03-C7"] = m.get("request_coverage") == 1.0
        # C8: TERM-007 resolved
        checks["S03-C8"] = ("TERM-007" in p_by_id) or ("TERM-007" in t_by_id and len(t_by_id["TERM-007"].get("evidence_ids") or []) > 0)
        # C9: within target + contract core
        checks["S03-C9"] = (len(terms) <= 7) and contract_core and no_fab

    passed_n = sum(1 for v in checks.values() if v)
    return passed_n, len(checks), checks


def main() -> int:
    manifest_path = AB_WORK / "run_manifest.json"
    runs_meta = json.loads(manifest_path.read_text(encoding="utf-8"))
    ak_path = AB_RAW / "answer-key.json"
    ak_sha = hashlib.sha256(ak_path.read_bytes()).hexdigest()

    records: List[Dict[str, Any]] = []
    for item in runs_meta:
        group = item["group"]
        case_id = item["case_id"]
        rnd = item["round"]
        conv_id = item["conversation_id"]
        out_dir = AB_WORK / group / case_id / rnd
        inp_path = PKG_ROOT / "tasks" / "selfbuilt" / case_id / "input.json"
        cfg = json.loads(inp_path.read_text(encoding="utf-8"))
        target = int(cfg["target_term_count"])

        vrep = validate_outputs.validate_case(out_dir, inp_path, FULLTEXT_DIR)
        hit, total, detail = eval_checklist(case_id, out_dir, vrep)
        tmet = transcript_metrics(conv_id)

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
                "output_dir": str(out_dir),
                "validation_passed": vrep["passed"],
                "contract_errors": len(vrep["errors"]),
                "contract_warnings": len(vrep["warnings"]),
                "error_samples": vrep["errors"][:5],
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

    def summarize(group_name: str) -> Dict[str, Any]:
        sub = [r for r in records if r["group"] == group_name]
        n = len(sub)
        if not n:
            return {}
        tools = [r["tool_calls"] for r in sub if r["tool_calls"] is not None]
        walls = [r["wall_seconds"] for r in sub if r["wall_seconds"] is not None]
        return {
            "runs": n,
            "pass_rate": round(sum(1 for r in sub if r["validation_passed"]) / n, 4),
            "mean_contract_errors": round(sum(r["contract_errors"] for r in sub) / n, 2),
            "mean_checklist_rate": round(sum(r["checklist_rate"] for r in sub) / n, 4),
            "total_unmatched_quotes": sum(max(r["unmatched_material_quotes"], r["unmatched_fulltext_quotes"]) for r in sub),
            "mean_abs_target_deviation": round(sum(abs(r["target_deviation"]) for r in sub) / n, 2),
            "mean_tool_calls": round(sum(tools) / len(tools), 2) if tools else None,
            "mean_wall_seconds": round(sum(walls) / len(walls), 1) if walls else None,
        }

    out = {
        "schema_version": "ab-metrics@2.0",
        "answer_key_sha256": ak_sha,
        "model": "flash",
        "summary": {
            "baseline": summarize("baseline"),
            "skill": summarize("skill"),
        },
        "runs": records,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    (PKG_ROOT / "runs" / "ab-metrics.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
