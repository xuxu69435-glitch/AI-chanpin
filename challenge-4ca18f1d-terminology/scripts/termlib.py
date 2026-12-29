#!/usr/bin/env python3
"""All-in-one CLI helper for bilingual-term-library (writing25-input@1.0).

Subcommands:
  scaffold   --input <input.json> [--out DIR] [--model NAME]
  finalize   --input <input.json> [--out DIR] [--model NAME] [--sources-text DIR]
  export-csv --case-dir DIR [--out FILE]
  selftest

Uses Python 3.8+ standard library only.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import re
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

# Ensure sibling validate_outputs.py can be imported regardless of cwd
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import validate_outputs  # noqa: E402

STATS_BEGIN = "<!-- stats:begin -->"
STATS_END = "<!-- stats:end -->"
TERM_COMPARE_FIELDS = [
    "zh",
    "en",
    "subfield",
    "definition",
    "usage_boundary",
    "aliases",
    "evidence_ids",
    "status",
]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_json_file(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json_file(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_failed_artifacts(
    out_dir: Path,
    case_id: str,
    mode: str,
    reason: str,
    model: str = "unrecorded",
) -> None:
    """Write minimal failed run-log.json and summary.md without fabricating outputs."""
    out_dir.mkdir(parents=True, exist_ok=True)
    now = utc_now_iso()
    runlog = {
        "case_id": case_id,
        "mode": mode,
        "model": model,
        "tools": ["scripts/termlib.py"],
        "network_used": False,
        "started_at": now,
        "finished_at": now,
        "status": "failed",
        "human_revision": "原始输出即最终输出，无人工修订。",
        "known_limitations": [reason],
    }
    write_json_file(out_dir / "run-log.json", runlog)
    summary = (
        f"# {case_id} 运行失败报告\n\n"
        f"- **状态**：`failed`\n"
        f"- **模式**：`{mode}`\n"
        f"- **失败原因**：{reason}\n"
        f"- **处置说明**：未伪造术语表或文献引文，请修正输入路径与材料后重新运行。\n"
    )
    (out_dir / "summary.md").write_text(summary, encoding="utf-8")


def resolve_out_dir(input_path: Path, cfg: Dict[str, Any], out_arg: Optional[Path]) -> Path:
    if out_arg is not None:
        return out_arg.resolve()
    rel = cfg.get("output_directory")
    if isinstance(rel, str) and rel.strip():
        return (input_path.parent / rel).resolve()
    return (input_path.parent / "outputs" / str(cfg.get("case_id", "case"))).resolve()


def normalize_sources(raw_sources: Any) -> Dict[str, Any]:
    """Normalize source entries preserving required fields and optional bibliography metadata."""
    out_list: List[Dict[str, Any]] = []
    if isinstance(raw_sources, dict) and isinstance(raw_sources.get("sources"), list):
        items = raw_sources["sources"]
    elif isinstance(raw_sources, list):
        items = raw_sources
    else:
        items = []

    for src in items:
        if not isinstance(src, dict):
            continue
        norm_excerpts: List[Dict[str, str]] = []
        for ex in src.get("excerpts", []) if isinstance(src.get("excerpts"), list) else []:
            if not isinstance(ex, dict):
                continue
            norm_excerpts.append(
                {
                    "excerpt_id": str(ex.get("excerpt_id", "")),
                    "quote": str(ex.get("quote", "")),
                    "locator": str(ex.get("locator", "")),
                }
            )
        entry: Dict[str, Any] = {
            "source_id": str(src.get("source_id", "")),
            "work_id": str(src.get("work_id", src.get("source_id", ""))),
            "language": str(src.get("language", "")),
            "link": str(src.get("link", "")),
            "read_scope": str(src.get("read_scope", "")),
            "access_status": str(src.get("access_status", "accessible")),
            "excerpts": norm_excerpts,
        }
        for opt_key in ("title", "authors", "venue", "doi", "note", "access_note"):
            if opt_key in src and src[opt_key] not in (None, ""):
                entry[opt_key] = src[opt_key]
        out_list.append(entry)

    result: Dict[str, Any] = {"sources": out_list}
    if isinstance(raw_sources, dict):
        for meta_key in ("schema_version", "material_version", "material_note"):
            if meta_key in raw_sources:
                result[meta_key] = raw_sources[meta_key]
    return result


def cmd_scaffold(args: argparse.Namespace) -> int:
    input_path: Path = args.input.resolve()
    fallback_out = args.out.resolve() if args.out else (input_path.parent / "outputs" / "failed").resolve()

    if not input_path.is_file():
        reason = f"missing: input.json not found at {input_path}"
        write_failed_artifacts(fallback_out, case_id="UNKNOWN", mode="unknown", reason=reason, model=args.model)
        print(f"[FAILED] {reason}")
        print(f"Wrote failed run-log.json and summary.md to: {fallback_out}")
        return 1

    try:
        cfg = read_json_file(input_path)
        if not isinstance(cfg, dict):
            raise ValueError("input.json root must be a JSON object")
    except Exception as exc:
        reason = f"invalid input.json: {exc}"
        write_failed_artifacts(fallback_out, case_id="UNKNOWN", mode="unknown", reason=reason, model=args.model)
        print(f"[FAILED] {reason}")
        return 1

    case_id = str(cfg.get("case_id", "UNKNOWN"))
    mode = str(cfg.get("mode", "unknown"))
    out_dir = resolve_out_dir(input_path, cfg, args.out)
    base = input_path.parent

    source_rel = cfg.get("source_index")
    if not isinstance(source_rel, str) or not source_rel.strip():
        reason = "missing: input.json does not declare 'source_index'"
        write_failed_artifacts(out_dir, case_id=case_id, mode=mode, reason=reason, model=args.model)
        print(f"[FAILED] {reason}")
        return 1

    source_path = (base / source_rel).resolve()
    if not source_path.is_file():
        reason = f"missing: source_index file not found at {source_path}"
        write_failed_artifacts(out_dir, case_id=case_id, mode=mode, reason=reason, model=args.model)
        print(f"[FAILED] {reason}")
        return 1

    try:
        raw_sources = read_json_file(source_path)
    except Exception as exc:
        reason = f"invalid source_index JSON: {exc}"
        write_failed_artifacts(out_dir, case_id=case_id, mode=mode, reason=reason, model=args.model)
        print(f"[FAILED] {reason}")
        return 1

    out_dir.mkdir(parents=True, exist_ok=True)
    norm_sources = normalize_sources(raw_sources)
    write_json_file(out_dir / "sources.json", norm_sources)

    # Pre-fill terms.json / evidence.json for audit & maintain, or empty skeletons for build
    existing_terms: List[Dict[str, Any]] = []
    lib_version = "1.0.0"
    if mode in {"audit", "maintain"}:
        ex_lib_rel = cfg.get("existing_library")
        if isinstance(ex_lib_rel, str) and ex_lib_rel.strip():
            ex_lib_path = (base / ex_lib_rel).resolve()
            if ex_lib_path.is_file():
                ex_lib_data = read_json_file(ex_lib_path)
                if isinstance(ex_lib_data, dict):
                    lib_version = str(ex_lib_data.get("library_version", "1.0.0"))
                    for t in ex_lib_data.get("terms", []):
                        if isinstance(t, dict):
                            item = dict(t)
                            item["review_status"] = "unreviewed"
                            existing_terms.append(item)

        ex_ev_list: List[Dict[str, Any]] = []
        ex_ev_rel = cfg.get("evidence_file")
        if isinstance(ex_ev_rel, str) and ex_ev_rel.strip():
            ex_ev_path = (base / ex_ev_rel).resolve()
            if ex_ev_path.is_file():
                ex_ev_data = read_json_file(ex_ev_path)
                if isinstance(ex_ev_data, dict) and isinstance(ex_ev_data.get("evidence"), list):
                    ex_ev_list = ex_ev_data["evidence"]

        write_json_file(out_dir / "terms.json", {"library_version": lib_version, "terms": existing_terms})
        write_json_file(out_dir / "evidence.json", {"evidence": ex_ev_list})
    else:
        write_json_file(out_dir / "terms.json", {"library_version": lib_version, "terms": []})
        write_json_file(out_dir / "evidence.json", {"evidence": []})

    write_json_file(out_dir / "pending.json", {"terms": []})
    write_json_file(out_dir / "changes.json", {"changes": []})

    runlog = {
        "case_id": case_id,
        "mode": mode,
        "model": args.model,
        "tools": ["scripts/termlib.py", "scripts/validate_outputs.py"],
        "network_used": False,
        "started_at": utc_now_iso(),
        "finished_at": "",
        "status": "in_progress",
        "human_revision": "原始输出即最终输出，无人工修订。",
        "known_limitations": [],
    }
    write_json_file(out_dir / "run-log.json", runlog)

    summary_skeleton = (
        f"# {case_id}（{mode} 模式）运行摘要\n\n"
        f"{STATS_BEGIN}\n"
        f"- 待运行 `termlib.py finalize` 生成自动统计摘要。\n"
        f"{STATS_END}\n\n"
        f"## 关键修订与说明\n\n"
        f"（请在核验完成后补充关键修订、待补证与受限来源说明。）\n"
    )
    (out_dir / "summary.md").write_text(summary_skeleton, encoding="utf-8")

    # Build diagnostic work checklist to stdout
    sources_list = norm_sources["sources"]
    work_groups: Dict[str, List[str]] = defaultdict(list)
    limited_sources: List[Tuple[str, str, str]] = []
    for s in sources_list:
        work_groups[s["work_id"]].append(s["source_id"])
        if s.get("access_status") != "accessible" or s.get("read_scope") != "full_text":
            limited_sources.append((s["source_id"], str(s.get("access_status")), str(s.get("read_scope"))))

    print(f"=== TERMLIB SCAFFOLD: {case_id} (mode={mode}) ===")
    print(f"Output directory : {out_dir}")
    print(f"Domain / Subfield: {cfg.get('domain')} / {cfg.get('subfield')}")
    print(f"Scope            : {', '.join(cfg.get('scope', []))}")
    print(f"Target count     : {cfg.get('target_term_count')} ({cfg.get('quantity_policy', '')})")
    print(f"Network policy   : {cfg.get('network_policy')}")
    print(f"Sources          : {len(sources_list)} entries -> {len(work_groups)} unique works (work_id)")

    dup_works = {w: sids for w, sids in work_groups.items() if len(sids) > 1}
    if dup_works:
        print("Duplicate work_id entries (DO NOT double-count):")
        for wid, sids in dup_works.items():
            print(f"  - {wid}: {', '.join(sids)}")
    if limited_sources:
        print("Non-fulltext / access-limited sources:")
        for sid, acc, rs in limited_sources:
            print(f"  - {sid}: access_status={acc}, read_scope={rs}")

    # Detect optional companion files/dirs
    mat_dir = source_path.parent
    if (mat_dir / "source-cards").is_dir():
        print("Detected materials/source-cards/ (readable view of sources.json; DO NOT double-count).")
    if (mat_dir / "provenance.json").is_file():
        print("Detected materials/provenance.json.")
    if (mat_dir / "brief.json").is_file():
        print("Detected materials/brief.json.")
    for cand in (base / "templates", base.parent / "templates", base.parent.parent / "templates"):
        if cand.is_dir():
            print(f"Detected templates/ at {cand} (ensure output keys match template).")
            break

    if mode in {"audit", "maintain"} and existing_terms:
        print("\n--- Legacy Terms Checklist ---")
        en_map: Dict[str, List[str]] = defaultdict(list)
        for t in existing_terms:
            en_map[str(t.get("en", "")).strip().lower()].append(str(t.get("term_id", "")))
        for t in existing_terms:
            tid = str(t.get("term_id", ""))
            zh = str(t.get("zh", ""))
            en = str(t.get("en", ""))
            evs = t.get("evidence_ids", [])
            flags: List[str] = []
            if not evs:
                flags.append("NO_EVIDENCE(missing)")
            if len(en_map[en.strip().lower()]) > 1:
                flags.append(f"DUPLICATE_EN({','.join(en_map[en.strip().lower()])})")
            if "总" in zh and "micro" in en.lower():
                flags.append("POTENTIAL_CONCEPT_MISMATCH")
            flag_str = f"  [FLAGS: {', '.join(flags)}]" if flags else ""
            print(f"  - {tid}: {zh} / {en} | evidence={len(evs)}{flag_str}")

    if mode == "maintain":
        cr_rel = cfg.get("change_requests")
        if isinstance(cr_rel, str) and cr_rel.strip():
            cr_path = (base / cr_rel).resolve()
            if cr_path.is_file():
                cr_data = read_json_file(cr_path)
                reqs = cr_data.get("requests", []) if isinstance(cr_data, dict) else []
                print(f"\n--- Change Requests Checklist ({len(reqs)} requests) ---")
                for req in reqs:
                    if isinstance(req, dict):
                        rid = req.get("request_id", "")
                        rtype = req.get("type", "")
                        desc = str(req.get("description", ""))
                        print(f"  - {rid} [{rtype}]: {desc}")

    print("\nNext: edit terms.json, pending.json, evidence.json, changes.json, summary.md, then run:")
    print(f"  python scripts/termlib.py finalize --input \"{input_path}\" --out \"{out_dir}\"")
    return 0


def _diff_term_fields(old_t: Dict[str, Any], new_t: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    before: Dict[str, Any] = {}
    after: Dict[str, Any] = {}
    for k in TERM_COMPARE_FIELDS:
        ov = old_t.get(k)
        nv = new_t.get(k)
        if ov != nv:
            before[k] = ov
            after[k] = nv
    return before, after


def _auto_detect_unlogged_changes(
    input_path: Path,
    cfg: Dict[str, Any],
    out_dir: Path,
) -> int:
    """Compare existing_library against terms.json + pending.json and append auto_detected changes."""
    mode = str(cfg.get("mode", ""))
    if mode not in {"audit", "maintain"}:
        return 0
    ex_lib_rel = cfg.get("existing_library")
    if not isinstance(ex_lib_rel, str) or not ex_lib_rel.strip():
        return 0
    ex_lib_path = (input_path.parent / ex_lib_rel).resolve()
    if not ex_lib_path.is_file():
        return 0

    ex_lib = read_json_file(ex_lib_path)
    old_terms: Dict[str, Dict[str, Any]] = {
        str(t["term_id"]): t for t in ex_lib.get("terms", []) if isinstance(t, dict) and t.get("term_id")
    }

    terms_path = out_dir / "terms.json"
    pending_path = out_dir / "pending.json"
    changes_path = out_dir / "changes.json"
    if not (terms_path.is_file() and pending_path.is_file() and changes_path.is_file()):
        return 0

    terms_data = read_json_file(terms_path)
    pending_data = read_json_file(pending_path)
    changes_data = read_json_file(changes_path)

    cur_collected: Dict[str, Dict[str, Any]] = {
        str(t["term_id"]): t for t in terms_data.get("terms", []) if isinstance(t, dict) and t.get("term_id")
    }
    cur_pending: Dict[str, Dict[str, Any]] = {
        str(t["term_id"]): t for t in pending_data.get("terms", []) if isinstance(t, dict) and t.get("term_id")
    }
    changes_list: List[Dict[str, Any]] = changes_data.get("changes", []) if isinstance(changes_data, dict) else []

    logged_targets: Set[str] = set()
    merge_destinations: Set[str] = set()
    for ch in changes_list:
        if not isinstance(ch, dict):
            continue
        if ch.get("target_id"):
            logged_targets.add(str(ch["target_id"]))
        if ch.get("action") == "merge" and ch.get("merge_into"):
            merge_destinations.add(str(ch["merge_into"]))

    added = 0

    def next_auto_id() -> str:
        idx = len(changes_list) + 1
        existing_ids = {str(c.get("change_id", "")) for c in changes_list if isinstance(c, dict)}
        while f"CHG-AUTO-{idx:03d}" in existing_ids:
            idx += 1
        return f"CHG-AUTO-{idx:03d}"

    for tid, old_t in old_terms.items():
        if tid in cur_pending:
            if tid not in logged_targets:
                changes_list.append(
                    {
                        "change_id": next_auto_id(),
                        "action": "move_to_pending",
                        "target_id": tid,
                        "before": old_t,
                        "after": cur_pending[tid],
                        "reason": "",
                        "auto_detected": True,
                        "actor": "agent",
                    }
                )
                added += 1
        elif tid in cur_collected:
            before, after = _diff_term_fields(old_t, cur_collected[tid])
            if before:
                # If this term is the merge_into destination of a logged merge and only aliases/evidence_ids changed, do not double-flag
                if tid in merge_destinations and set(before.keys()).issubset({"aliases", "evidence_ids"}):
                    continue
                if tid not in logged_targets:
                    changes_list.append(
                        {
                            "change_id": next_auto_id(),
                            "action": "update",
                            "target_id": tid,
                            "before": before,
                            "after": after,
                            "reason": "",
                            "auto_detected": True,
                            "actor": "agent",
                        }
                    )
                    added += 1
        else:
            # Disappeared from both terms.json and pending.json
            if tid not in logged_targets:
                changes_list.append(
                    {
                        "change_id": next_auto_id(),
                        "action": "update",
                        "target_id": tid,
                        "before": old_t,
                        "after": None,
                        "reason": "",
                        "auto_detected": True,
                        "actor": "agent",
                    }
                )
                added += 1

    # Also catch newly added collected terms in maintain mode without an add record
    if mode == "maintain":
        for tid, new_t in cur_collected.items():
            if tid not in old_terms and tid not in logged_targets:
                changes_list.append(
                    {
                        "change_id": next_auto_id(),
                        "action": "add",
                        "target_id": tid,
                        "before": None,
                        "after": new_t,
                        "reason": "",
                        "auto_detected": True,
                        "actor": "agent",
                    }
                )
                added += 1

    if added > 0:
        changes_data["changes"] = changes_list
        write_json_file(changes_path, changes_data)
    return added


def _update_summary_stats(
    out_dir: Path,
    report: Dict[str, Any],
    case_id: str,
    mode: str,
) -> None:
    m = report.get("metrics", {})
    req_cov = m.get("request_coverage")
    cov_str = f"{req_cov * 100:.1f}%" if isinstance(req_cov, (int, float)) else "N/A（非 maintain 模式）"
    stats_block = (
        f"{STATS_BEGIN}\n"
        f"- **收录条目数（`terms.json`）**：{m.get('collected_terms', 0)}\n"
        f"- **待补证条目数（`pending.json`）**：{m.get('pending_terms', 0)}\n"
        f"- **来源条目 / 独立文献（按 `work_id` 去重）**：{m.get('sources_entries', 0)} 条 / {m.get('unique_works', 0)} 篇\n"
        f"- **证据记录数（`evidence.json`）**：{m.get('evidence_records', 0)}\n"
        f"- **变更记录数（`changes.json`）**：{m.get('changes_records', 0)}\n"
        f"- **变更请求覆盖率**：{cov_str}\n"
        f"{STATS_END}"
    )

    summary_path = out_dir / "summary.md"
    if summary_path.is_file():
        content = summary_path.read_text(encoding="utf-8")
        pattern = re.compile(re.escape(STATS_BEGIN) + r".*?" + re.escape(STATS_END), re.DOTALL)
        if pattern.search(content):
            new_content = pattern.sub(stats_block, content, count=1)
        else:
            new_content = content.rstrip() + "\n\n## 自动统计摘要\n\n" + stats_block + "\n"
    else:
        new_content = f"# {case_id}（{mode} 模式）运行摘要\n\n" + stats_block + "\n"

    summary_path.write_text(new_content, encoding="utf-8")


def cmd_finalize(args: argparse.Namespace) -> int:
    input_path: Path = args.input.resolve()
    if not input_path.is_file():
        print(json.dumps({"passed": False, "errors": [f"input.json not found: {input_path}"]}, ensure_ascii=False, indent=2))
        return 1

    cfg = read_json_file(input_path)
    case_id = str(cfg.get("case_id", "UNKNOWN"))
    mode = str(cfg.get("mode", "unknown"))
    out_dir = resolve_out_dir(input_path, cfg, args.out)

    auto_added = _auto_detect_unlogged_changes(input_path, cfg, out_dir)

    # Update run-log.json
    runlog_path = out_dir / "run-log.json"
    if runlog_path.is_file():
        runlog = read_json_file(runlog_path)
        if not isinstance(runlog, dict):
            runlog = {}
    else:
        runlog = {}

    runlog.setdefault("case_id", case_id)
    runlog.setdefault("mode", mode)
    if args.model:
        runlog["model"] = args.model
    else:
        runlog.setdefault("model", "unrecorded")
    tools = runlog.get("tools")
    if not isinstance(tools, list):
        tools = []
    for tname in ("scripts/termlib.py", "scripts/validate_outputs.py"):
        if tname not in tools:
            tools.append(tname)
    runlog["tools"] = tools
    runlog.setdefault("network_used", False)
    runlog.setdefault("started_at", utc_now_iso())
    runlog["finished_at"] = utc_now_iso()
    runlog.setdefault("human_revision", "原始输出即最终输出，无人工修订。")
    runlog.setdefault("known_limitations", [])
    if runlog.get("status") in (None, "", "in_progress"):
        runlog["status"] = "completed"
    write_json_file(runlog_path, runlog)

    # First validation pass to gather metrics, then rewrite summary stats, then final validation
    sources_text = args.sources_text.resolve() if args.sources_text else None
    pre_report = validate_outputs.validate_case(out_dir, input_path, sources_text)
    _update_summary_stats(out_dir, pre_report, case_id, mode)
    report = validate_outputs.validate_case(out_dir, input_path, sources_text)

    if auto_added > 0:
        report["auto_detected_changes_added"] = auto_added
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


def cmd_export_csv(args: argparse.Namespace) -> int:
    case_dir: Path = args.case_dir.resolve()
    terms_path = case_dir / "terms.json"
    pending_path = case_dir / "pending.json"
    rows: List[Dict[str, Any]] = []
    if terms_path.is_file():
        td = read_json_file(terms_path)
        if isinstance(td, dict) and isinstance(td.get("terms"), list):
            rows.extend(t for t in td["terms"] if isinstance(t, dict))
    if pending_path.is_file():
        pd = read_json_file(pending_path)
        if isinstance(pd, dict) and isinstance(pd.get("terms"), list):
            rows.extend(t for t in pd["terms"] if isinstance(t, dict))

    out_path = args.out.resolve() if args.out else (case_dir / "terminology.csv")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "term_id",
        "zh",
        "en",
        "subfield",
        "definition",
        "usage_boundary",
        "aliases",
        "evidence_ids",
        "status",
        "status_reason",
        "review_status",
    ]
    with out_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for t in rows:
            aliases = t.get("aliases", [])
            ev_ids = t.get("evidence_ids", [])
            writer.writerow(
                {
                    "term_id": t.get("term_id", ""),
                    "zh": t.get("zh", ""),
                    "en": t.get("en", ""),
                    "subfield": t.get("subfield", ""),
                    "definition": t.get("definition", ""),
                    "usage_boundary": t.get("usage_boundary", ""),
                    "aliases": "|".join(str(x) for x in aliases) if isinstance(aliases, list) else str(aliases),
                    "evidence_ids": "|".join(str(x) for x in ev_ids) if isinstance(ev_ids, list) else str(ev_ids),
                    "status": t.get("status", ""),
                    "status_reason": t.get("status_reason", ""),
                    "review_status": t.get("review_status", ""),
                }
            )
    print(f"Exported {len(rows)} rows to {out_path}")
    return 0


def _make_valid_fixture(root: Path, mode: str = "build") -> Tuple[Path, Path]:
    mat = root / "materials"
    mat.mkdir(parents=True, exist_ok=True)
    sources_obj = {
        "sources": [
            {
                "source_id": "SRC-1",
                "work_id": "W-1",
                "language": "en",
                "link": "https://example.org/paper1",
                "read_scope": "full_text",
                "access_status": "accessible",
                "excerpts": [
                    {
                        "excerpt_id": "EX-1",
                        "quote": "Micropores fill continuously at low relative pressures.",
                        "locator": "p.1",
                    }
                ],
            }
        ]
    }
    write_json_file(mat / "sources.json", sources_obj)

    cfg: Dict[str, Any] = {
        "schema_version": "writing25-input@1.0",
        "case_id": "T01",
        "mode": mode,
        "domain": "材料科学",
        "subfield": "多孔材料",
        "scope": ["孔尺度"],
        "target_term_count": 2,
        "network_policy": "offline_materials_only",
        "source_index": "materials/sources.json",
        "output_directory": "outputs/T01",
    }

    if mode == "maintain":
        write_json_file(
            mat / "existing-library.json",
            {
                "library_version": "0.9.0",
                "terms": [
                    {
                        "term_id": "TERM-001",
                        "zh": "微孔",
                        "en": "micropore",
                        "subfield": "孔尺度",
                        "definition": "低压连续充填的微细孔道。",
                        "usage_boundary": "仅限物理吸附语境。",
                        "aliases": ["micropores"],
                        "evidence_ids": ["EV-1"],
                        "status": "collected",
                        "status_reason": "旧表已收录。",
                    }
                ],
            },
        )
        write_json_file(
            mat / "existing-evidence.json",
            {
                "evidence": [
                    {
                        "evidence_id": "EV-1",
                        "term_id": "TERM-001",
                        "source_id": "SRC-1",
                        "excerpt_id": "EX-1",
                        "quote": "Micropores fill continuously at low relative pressures.",
                        "locator": "p.1",
                        "support_type": "definition",
                        "concept_note": "界定微孔低压连续充填机制。",
                    }
                ]
            },
        )
        write_json_file(
            mat / "change-requests.json",
            {
                "requests": [
                    {"request_id": "CR-01", "type": "verify_boundary", "description": "核查边界"},
                    {"request_id": "CR-02", "type": "assess_limitation", "description": "评估限制"},
                ]
            },
        )
        cfg["existing_library"] = "materials/existing-library.json"
        cfg["evidence_file"] = "materials/existing-evidence.json"
        cfg["change_requests"] = "materials/change-requests.json"

    input_path = root / "input.json"
    write_json_file(input_path, cfg)
    out_dir = root / "outputs" / "T01"
    return input_path, out_dir


def cmd_selftest(_args: argparse.Namespace) -> int:
    results: List[Tuple[str, bool, str]] = []

    with tempfile.TemporaryDirectory(prefix="termlib_selftest_") as tmp, contextlib.redirect_stdout(io.StringIO()):
        base = Path(tmp)

        # (a) Valid small case + export-csv
        try:
            d_a = base / "case_a"
            inp_a, out_a = _make_valid_fixture(d_a, mode="build")
            rc_s = cmd_scaffold(argparse.Namespace(input=inp_a, out=out_a, model="selftest"))
            write_json_file(
                out_a / "terms.json",
                {
                    "library_version": "1.0.0",
                    "terms": [
                        {
                            "term_id": "TERM-001",
                            "zh": "微孔",
                            "en": "micropore",
                            "subfield": "孔尺度",
                            "definition": "低压连续充填的微细孔道。",
                            "usage_boundary": "仅限物理吸附语境。",
                            "aliases": ["micropores"],
                            "evidence_ids": ["EV-1"],
                            "status": "collected",
                            "status_reason": "原文明确界定。",
                            "review_status": "self_checked",
                        }
                    ],
                },
            )
            write_json_file(
                out_a / "evidence.json",
                {
                    "evidence": [
                        {
                            "evidence_id": "EV-1",
                            "term_id": "TERM-001",
                            "source_id": "SRC-1",
                            "excerpt_id": "EX-1",
                            "quote": "Micropores fill continuously at low relative pressures.",
                            "locator": "p.1",
                            "support_type": "definition",
                            "concept_note": "界定微孔低压连续充填机制。",
                        }
                    ]
                },
            )
            rc_f = cmd_finalize(argparse.Namespace(input=inp_a, out=out_a, model="selftest", sources_text=None))
            csv_path = out_a / "terms.csv"
            rc_c = cmd_export_csv(argparse.Namespace(case_dir=out_a, out=csv_path))
            summary_txt = (out_a / "summary.md").read_text(encoding="utf-8")
            ok = (
                rc_s == 0
                and rc_f == 0
                and rc_c == 0
                and csv_path.is_file()
                and "TERM-001" in csv_path.read_text(encoding="utf-8")
                and STATS_BEGIN in summary_txt
            )
            results.append(("(a) 合法小案例 scaffold/finalize/export-csv 通过", ok, f"rc=({rc_s},{rc_f},{rc_c})"))
        except Exception as exc:
            results.append(("(a) 合法小案例 scaffold/finalize/export-csv 通过", False, str(exc)))

        # (b) Missing input.json -> status=failed run-log + summary
        try:
            d_b = base / "case_b"
            out_b = d_b / "out_failed"
            rc_b = cmd_scaffold(argparse.Namespace(input=d_b / "missing_input.json", out=out_b, model="selftest"))
            rl = read_json_file(out_b / "run-log.json")
            sm = (out_b / "summary.md").read_text(encoding="utf-8")
            ok = rc_b != 0 and rl.get("status") == "failed" and len(sm.strip()) >= 30
            results.append(("(b) 缺失 input.json 写出 status=failed run-log 与 summary", ok, f"rc={rc_b}, status={rl.get('status')}"))
        except Exception as exc:
            results.append(("(b) 缺失 input.json 写出 status=failed run-log 与 summary", False, str(exc)))

        # (c) Dangling evidence_id -> error
        try:
            d_c = base / "case_c"
            inp_c, out_c = _make_valid_fixture(d_c, mode="build")
            cmd_scaffold(argparse.Namespace(input=inp_c, out=out_c, model="selftest"))
            write_json_file(
                out_c / "terms.json",
                {
                    "library_version": "1.0.0",
                    "terms": [
                        {
                            "term_id": "TERM-001",
                            "zh": "微孔",
                            "en": "micropore",
                            "subfield": "孔尺度",
                            "definition": "低压连续充填的微细孔道。",
                            "usage_boundary": "仅限物理吸附语境。",
                            "aliases": [],
                            "evidence_ids": ["EV-MISSING"],
                            "status": "collected",
                            "status_reason": "测试悬空证据。",
                        }
                    ],
                },
            )
            rep_c = validate_outputs.validate_case(out_c, inp_c)
            ok = (not rep_c["passed"]) and any("EV-MISSING" in e for e in rep_c["errors"])
            results.append(("(c) 悬空 evidence_id 触发校验报错", ok, f"errors={len(rep_c['errors'])}"))
        except Exception as exc:
            results.append(("(c) 悬空 evidence_id 触发校验报错", False, str(exc)))

        # (d) Merge missing merge_into -> error
        try:
            d_d = base / "case_d"
            inp_d, out_d = _make_valid_fixture(d_d, mode="build")
            cmd_scaffold(argparse.Namespace(input=inp_d, out=out_d, model="selftest"))
            write_json_file(
                out_d / "changes.json",
                {
                    "changes": [
                        {
                            "change_id": "CHG-1",
                            "action": "merge",
                            "target_id": "TERM-003",
                            "before": {"zh": "中孔"},
                            "after": {"zh": "介孔"},
                            "reason": "同义词合并但漏写 merge_into。",
                        }
                    ]
                },
            )
            rep_d = validate_outputs.validate_case(out_d, inp_d)
            ok = (not rep_d["passed"]) and any("merge_into" in e for e in rep_d["errors"])
            results.append(("(d) merge 缺少 merge_into 触发校验报错", ok, f"errors={len(rep_d['errors'])}"))
        except Exception as exc:
            results.append(("(d) merge 缺少 merge_into 触发校验报错", False, str(exc)))

        # (e) access_failed source claiming full_text with quote -> error
        try:
            d_e = base / "case_e"
            inp_e, out_e = _make_valid_fixture(d_e, mode="build")
            cmd_scaffold(argparse.Namespace(input=inp_e, out=out_e, model="selftest"))
            write_json_file(
                out_e / "sources.json",
                {
                    "sources": [
                        {
                            "source_id": "SRC-1",
                            "work_id": "W-1",
                            "language": "en",
                            "link": "https://example.org/paper1",
                            "read_scope": "full_text",
                            "access_status": "access_failed",
                            "excerpts": [
                                {
                                    "excerpt_id": "EX-1",
                                    "quote": "Micropores fill continuously at low relative pressures.",
                                    "locator": "p.1",
                                }
                            ],
                        }
                    ]
                },
            )
            rep_e = validate_outputs.validate_case(out_e, inp_e)
            ok = (not rep_e["passed"]) and any("access_failed" in e and "full_text" in e for e in rep_e["errors"])
            results.append(("(e) access_failed 来源声称 full_text 触发校验报错", ok, f"errors={len(rep_e['errors'])}"))
        except Exception as exc:
            results.append(("(e) access_failed 来源声称 full_text 触发校验报错", False, str(exc)))

        # (f) maintain missing request_id -> error
        try:
            d_f = base / "case_f"
            inp_f, out_f = _make_valid_fixture(d_f, mode="maintain")
            cmd_scaffold(argparse.Namespace(input=inp_f, out=out_f, model="selftest"))
            write_json_file(
                out_f / "changes.json",
                {
                    "changes": [
                        {
                            "change_id": "CHG-1",
                            "request_id": "CR-01",
                            "action": "assess_limitation",
                            "target_id": "TERM-001",
                            "reason": "仅回答了 CR-01，故意遗漏 CR-02。",
                        }
                    ]
                },
            )
            rep_f = validate_outputs.validate_case(out_f, inp_f)
            ok = (not rep_f["passed"]) and any("CR-02" in e for e in rep_f["errors"])
            results.append(("(f) maintain 模式漏答 request_id 触发校验报错", ok, f"coverage={rep_f['metrics'].get('request_coverage')}"))
        except Exception as exc:
            results.append(("(f) maintain 模式漏答 request_id 触发校验报错", False, str(exc)))

        # (g) finalize auto-detects unlogged edit and empty reason fails validation
        try:
            d_g = base / "case_g"
            inp_g, out_g = _make_valid_fixture(d_g, mode="maintain")
            cmd_scaffold(argparse.Namespace(input=inp_g, out=out_g, model="selftest"))
            td_g = read_json_file(out_g / "terms.json")
            td_g["terms"][0]["definition"] = "被修改但未登记 changes.json 的新定义。"
            write_json_file(out_g / "terms.json", td_g)
            rc_g = cmd_finalize(argparse.Namespace(input=inp_g, out=out_g, model="selftest", sources_text=None))
            ch_g = read_json_file(out_g / "changes.json")["changes"]
            ok = rc_g != 0 and any(c.get("auto_detected") is True and c.get("reason") == "" for c in ch_g)
            results.append(("(g) finalize 自动检出未登记变更并以空 reason 阻断通过", ok, f"rc={rc_g}, auto_changes={len(ch_g)}"))
        except Exception as exc:
            results.append(("(g) finalize 自动检出未登记变更并以空 reason 阻断通过", False, str(exc)))

    print("\n=== TERMLIB SELFTEST REPORT ===")
    print(f"{'STATUS':<6} | {'CASE':<52} | DETAIL")
    print("-" * 92)
    all_passed = True
    for name, passed, detail in results:
        tag = "PASS" if passed else "FAIL"
        if not passed:
            all_passed = False
        print(f"{tag:<6} | {name:<52} | {detail}")
    print("-" * 92)
    print(f"SUMMARY: {sum(1 for _, p, _ in results if p)}/{len(results)} passed")
    return 0 if all_passed else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="bilingual-term-library CLI helper (stdlib only).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scaf = sub.add_parser("scaffold", help="Initialize 7 output files from input.json and print checklist.")
    p_scaf.add_argument("--input", type=Path, required=True, help="Path to case input.json")
    p_scaf.add_argument("--out", type=Path, default=None, help="Override output directory")
    p_scaf.add_argument("--model", type=str, default="unrecorded", help="Model name for run-log.json")
    p_scaf.set_defaults(func=cmd_scaffold)

    p_fin = sub.add_parser("finalize", help="Auto-diff changes, update run-log/summary stats, and validate.")
    p_fin.add_argument("--input", type=Path, required=True, help="Path to case input.json")
    p_fin.add_argument("--out", type=Path, default=None, help="Override output directory")
    p_fin.add_argument("--model", type=str, default=None, help="Optional model name to record in run-log.json")
    p_fin.add_argument("--sources-text", type=Path, default=None, help="Optional local fulltext dir for verbatim check")
    p_fin.set_defaults(func=cmd_finalize)

    p_csv = sub.add_parser("export-csv", help="Export terms.json + pending.json to UTF-8 CSV.")
    p_csv.add_argument("--case-dir", type=Path, required=True, help="Output directory containing terms.json/pending.json")
    p_csv.add_argument("--out", type=Path, default=None, help="Target CSV file path")
    p_csv.set_defaults(func=cmd_export_csv)

    p_test = sub.add_parser("selftest", help="Run built-in end-to-end and negative self-tests.")
    p_test.set_defaults(func=cmd_selftest)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
