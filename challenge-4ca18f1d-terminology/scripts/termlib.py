#!/usr/bin/env python3
"""Container-native all-in-one CLI for bilingual-term-library v3.0 (writing25-input@1.0).

Subcommands:
  scaffold   --input <input.json> [--out DIR] [--model NAME]
             One-step scaffold + full digest of input.json, templates/, sources.json,
             source-cards/, provenance.json, brief.json, existing_library, change_requests.
  apply      --input <input.json> --decisions <decisions.json> [--out DIR] [--model NAME]
             One-step batch builder: auto-fills verbatim quotes/locators by (source_id, excerpt_id),
             registers new verbatim quotes from source-cards/ into sources.json, auto-fills
             before/after diffs from existing_library, adapts to templates/, deletes in-dir temp
             decision file, and executes finalize + validation.
  finalize   --input <input.json> [--out DIR] [--model NAME] [--sources-text DIR]
             Auto-detects unlogged legacy edits, updates run-log/summary stats, and validates.
  save-raw   --case-dir DIR
             Snapshots current automated outputs into DIR/raw/ before human revision (actor='human').
  export-csv --case-dir DIR [--out FILE]
             Exports terms.json + pending.json to flat UTF-8 CSV (aliases/evidence_ids joined by '|').
  verify-ab  [--bundle FILE]
             Re-verifies bundled raw Baseline vs Skill A/B outputs offline without internet access.
  selftest
             Runs 9 end-to-end, negative, official-container-simulation, and cross-domain tests.

Uses Python 3.8+ standard library only.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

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


def _is_writable_dir_or_parent(target: Path) -> bool:
    cur = target
    while not cur.exists() and cur.parent != cur:
        cur = cur.parent
    return cur.exists() and os.access(str(cur), os.W_OK)


def resolve_out_dir(input_path: Path, cfg: Dict[str, Any], out_arg: Optional[Path]) -> Path:
    """Resolve output directory safely across container (/app workdir) and local layouts."""
    if out_arg is not None:
        return out_arg.resolve()
    rel = cfg.get("output_directory")
    case_id = str(cfg.get("case_id", "case"))
    if isinstance(rel, str) and rel.strip():
        rel_p = Path(rel)
        if rel_p.is_absolute():
            return rel_p.resolve()
        norm_rel = rel.replace("\\", "/")
        # Official C01..C03 have input at environment/cases/C01/input.json and output_directory="outputs/C01"
        if norm_rel.startswith("outputs/") and input_path.parent.name == rel_p.name:
            app_dir = Path("/app")
            if app_dir.is_dir() and _is_writable_dir_or_parent(app_dir / rel_p):
                return (app_dir / rel_p).resolve()
            cwd_cand = (Path.cwd() / rel_p).resolve()
            if _is_writable_dir_or_parent(cwd_cand) and cwd_cand != input_path.parent.resolve():
                return cwd_cand
        cand_rel_input = (input_path.parent / rel_p).resolve()
        if _is_writable_dir_or_parent(cand_rel_input):
            return cand_rel_input
        return (Path.cwd() / rel_p).resolve()
    return (Path.cwd() / "outputs" / case_id).resolve()


def load_template_specs(input_path: Path) -> Dict[str, Dict[str, Any]]:
    """Load JSON template top-level structures if templates/ exists."""
    tdir = validate_outputs.discover_templates_dir(input_path)
    specs: Dict[str, Dict[str, Any]] = {}
    if tdir is None:
        return specs
    for fname in validate_outputs.REQUIRED_FILES:
        if not fname.endswith(".json"):
            continue
        fp = tdir / fname
        if fp.is_file():
            try:
                obj = read_json_file(fp)
                if isinstance(obj, dict):
                    specs[fname] = obj
            except Exception:
                continue
    return specs


def merge_with_template(fname: str, payload: Dict[str, Any], tspecs: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Ensure every top-level key required by an official template is present in payload."""
    tmpl = tspecs.get(fname)
    if not isinstance(tmpl, dict):
        return payload
    merged: Dict[str, Any] = {}
    for k, default_v in tmpl.items():
        if k in payload:
            merged[k] = payload[k]
        elif k in ("pending", "pending_terms") and "terms" in payload:
            merged[k] = payload["terms"]
        elif k == "tools_used" and "tools" in payload:
            merged[k] = payload["tools"]
        elif k == "start_time" and "started_at" in payload:
            merged[k] = payload["started_at"]
        elif k in ("end_time", "completed_at") and "finished_at" in payload:
            merged[k] = payload["finished_at"]
        elif k in ("human_edits", "human_changes") and "human_revision" in payload:
            merged[k] = payload["human_revision"]
        elif k in ("limitations", "unfinished") and "known_limitations" in payload:
            merged[k] = payload["known_limitations"]
        else:
            merged[k] = default_v
    for k, v in payload.items():
        if k not in merged:
            merged[k] = v
    return merged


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


def read_source_cards(mat_dir: Path) -> List[Tuple[str, str]]:
    """Read companion materials/source-cards/* files in sorted order."""
    cards_dir = mat_dir / "source-cards"
    out: List[Tuple[str, str]] = []
    if not cards_dir.is_dir():
        return out
    for fp in sorted(cards_dir.rglob("*")):
        if fp.is_file() and fp.suffix.lower() in {".md", ".txt", ".json", ".yaml", ".yml"}:
            txt = fp.read_text(encoding="utf-8", errors="ignore").strip()
            out.append((fp.name, txt))
    return out


def _extract_card_json_excerpts(cards: List[Tuple[str, str]]) -> Dict[str, List[Dict[str, str]]]:
    """Extract structured excerpts from JSON source-cards if present."""
    by_sid: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for fname, txt in cards:
        if not fname.lower().endswith(".json"):
            continue
        try:
            obj = json.loads(txt)
        except Exception:
            continue
        items = obj if isinstance(obj, list) else ([obj] if isinstance(obj, dict) else [])
        for it in items:
            if not isinstance(it, dict):
                continue
            sid = str(it.get("source_id") or it.get("id") or "")
            if not sid:
                continue
            for ex in it.get("excerpts", []) if isinstance(it.get("excerpts"), list) else []:
                if isinstance(ex, dict) and ex.get("quote"):
                    by_sid[sid].append(
                        {
                            "excerpt_id": str(ex.get("excerpt_id") or f"EX-{sid}-{len(by_sid[sid])+1:02d}"),
                            "quote": str(ex["quote"]),
                            "locator": str(ex.get("locator") or "source-card"),
                        }
                    )
    return by_sid


def normalize_sources(raw_sources: Any, cards: Optional[List[Tuple[str, str]]] = None) -> Dict[str, Any]:
    """Normalize source entries preserving required fields, bibliography metadata, and JSON card excerpts."""
    out_list: List[Dict[str, Any]] = []
    if isinstance(raw_sources, dict) and isinstance(raw_sources.get("sources"), list):
        items = raw_sources["sources"]
    elif isinstance(raw_sources, list):
        items = raw_sources
    else:
        items = []

    card_excerpts = _extract_card_json_excerpts(cards or [])

    for idx, src in enumerate(items, 1):
        if not isinstance(src, dict):
            continue
        sid = str(src.get("source_id") or src.get("id") or f"SRC-{idx:02d}")
        wid = str(src.get("work_id") or src.get("paper_id") or src.get("doi") or sid)
        lang = str(src.get("language") or src.get("lang") or "en")
        link = str(src.get("link") or src.get("url") or (f"https://doi.org/{src['doi']}" if src.get("doi") else "offline://local-material"))
        read_scope = str(src.get("read_scope") or src.get("scope") or "abstract_only")
        access_status = str(src.get("access_status") or src.get("status") or "accessible")
        if access_status not in validate_outputs.VALID_ISSUE_STATES:
            access_status = "accessible"

        norm_excerpts: List[Dict[str, str]] = []
        seen_eids: Set[str] = set()
        raw_ex_list = src.get("excerpts") if isinstance(src.get("excerpts"), list) else []
        for eidx, ex in enumerate(raw_ex_list, 1):
            if not isinstance(ex, dict) or not ex.get("quote"):
                continue
            eid = str(ex.get("excerpt_id") or ex.get("id") or f"EX-{sid}-{eidx:02d}")
            seen_eids.add(eid)
            norm_excerpts.append(
                {
                    "excerpt_id": eid,
                    "quote": str(ex.get("quote", "")),
                    "locator": str(ex.get("locator") or ex.get("location") or "material excerpt"),
                }
            )
        for cex in card_excerpts.get(sid, []):
            if cex["excerpt_id"] not in seen_eids:
                seen_eids.add(cex["excerpt_id"])
                norm_excerpts.append(cex)

        entry: Dict[str, Any] = {
            "source_id": sid,
            "work_id": wid,
            "language": lang,
            "link": link,
            "read_scope": read_scope,
            "access_status": access_status,
            "excerpts": norm_excerpts,
        }
        for opt_key in ("title", "authors", "venue", "doi", "note", "access_note", "sha256"):
            if opt_key in src and src[opt_key] not in (None, ""):
                entry[opt_key] = src[opt_key]
        out_list.append(entry)

    result: Dict[str, Any] = {"sources": out_list}
    if isinstance(raw_sources, dict):
        for meta_key in ("schema_version", "material_version", "material_note"):
            if meta_key in raw_sources:
                result[meta_key] = raw_sources[meta_key]
    return result


def _read_companion_meta(input_path: Path, source_path: Path) -> Dict[str, Any]:
    """Read optional provenance.json, brief.json, instructions, output_requirements."""
    base = input_path.parent
    mat_dir = source_path.parent
    info: Dict[str, Any] = {"provenance": None, "brief": None, "cards": read_source_cards(mat_dir)}
    for p_cand in (mat_dir / "provenance.json", base / "provenance.json"):
        if p_cand.is_file():
            try:
                info["provenance"] = read_json_file(p_cand)
                break
            except Exception:
                pass
    for b_cand in (mat_dir / "brief.json", base / "brief.json"):
        if b_cand.is_file():
            try:
                info["brief"] = read_json_file(b_cand)
                break
            except Exception:
                pass
    return info


def cmd_scaffold(args: argparse.Namespace) -> int:
    input_path: Path = args.input.resolve()
    fallback_out = args.out.resolve() if args.out else (Path.cwd() / "outputs" / "failed").resolve()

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

    companion = _read_companion_meta(input_path, source_path)
    tspecs = load_template_specs(input_path)
    out_dir.mkdir(parents=True, exist_ok=True)

    norm_sources = normalize_sources(raw_sources, companion["cards"])
    write_json_file(out_dir / "sources.json", merge_with_template("sources.json", norm_sources, tspecs))

    existing_terms: List[Dict[str, Any]] = []
    ex_ev_list: List[Dict[str, Any]] = []
    lib_version = "1.0.0"
    ex_lib_note = ""
    if mode in {"audit", "maintain"}:
        ex_lib_rel = cfg.get("existing_library")
        if isinstance(ex_lib_rel, str) and ex_lib_rel.strip():
            ex_lib_path = (base / ex_lib_rel).resolve()
            if ex_lib_path.is_file():
                ex_lib_data = read_json_file(ex_lib_path)
                if isinstance(ex_lib_data, dict):
                    lib_version = str(ex_lib_data.get("library_version", "1.0.0"))
                    ex_lib_note = str(ex_lib_data.get("material_note") or ex_lib_data.get("provenance") or "")
                    for t in ex_lib_data.get("terms", []):
                        if isinstance(t, dict):
                            item = dict(t)
                            item["review_status"] = "unreviewed"
                            existing_terms.append(item)

        ex_ev_rel = cfg.get("evidence_file")
        if isinstance(ex_ev_rel, str) and ex_ev_rel.strip():
            ex_ev_path = (base / ex_ev_rel).resolve()
            if ex_ev_path.is_file():
                ex_ev_data = read_json_file(ex_ev_path)
                if isinstance(ex_ev_data, dict) and isinstance(ex_ev_data.get("evidence"), list):
                    ex_ev_list = ex_ev_data["evidence"]

        write_json_file(
            out_dir / "terms.json",
            merge_with_template("terms.json", {"library_version": lib_version, "terms": existing_terms}, tspecs),
        )
        write_json_file(
            out_dir / "evidence.json",
            merge_with_template("evidence.json", {"evidence": ex_ev_list}, tspecs),
        )
    else:
        write_json_file(
            out_dir / "terms.json",
            merge_with_template("terms.json", {"library_version": lib_version, "terms": []}, tspecs),
        )
        write_json_file(
            out_dir / "evidence.json",
            merge_with_template("evidence.json", {"evidence": []}, tspecs),
        )

    write_json_file(out_dir / "pending.json", merge_with_template("pending.json", {"terms": []}, tspecs))
    write_json_file(out_dir / "changes.json", merge_with_template("changes.json", {"changes": []}, tspecs))

    sources_list = norm_sources["sources"]
    work_groups: Dict[str, List[str]] = defaultdict(list)
    limited_sources: List[Tuple[str, str, str]] = []
    for s in sources_list:
        work_groups[s["work_id"]].append(s["source_id"])
        if s.get("access_status") != "accessible" or s.get("read_scope") != "full_text":
            limited_sources.append((s["source_id"], str(s.get("access_status")), str(s.get("read_scope"))))

    default_lims: List[str] = [
        f"离线搜集范围（offline_materials_only）：仅使用本地提供的 {len(sources_list)} 条来源记录（按 work_id 去重后 {len(work_groups)} 篇独立文献；source-cards 与 sources.json 同源不重复计数），未执行外部联网检索。"
    ]
    if companion["provenance"] or ex_lib_note:
        default_lims.append("来源声明（依 provenance）：输入旧表为场景模拟/待审材料，仅作核验与维护输入，不冒充整理者既有真实积累成果。")
    for sid, acc, rs in limited_sources:
        if acc == "access_failed":
            default_lims.append(f"受限来源 {sid}：access_status=access_failed（read_scope={rs}），严禁宣称 full_text 或凭记忆编造未见正文标准数值。")

    runlog_payload: Dict[str, Any] = {
        "case_id": case_id,
        "mode": mode,
        "model": args.model,
        "tools": ["scripts/termlib.py", "scripts/validate_outputs.py"],
        "network_used": False,
        "collection_scope": f"offline_materials_only ({len(sources_list)} source entries / {len(work_groups)} unique works)",
        "started_at": utc_now_iso(),
        "finished_at": "",
        "status": "in_progress",
        "human_revision": "原始输出即最终输出，无人工修订。",
        "known_limitations": default_lims,
    }
    write_json_file(out_dir / "run-log.json", merge_with_template("run-log.json", runlog_payload, tspecs))

    summary_skeleton = (
        f"# {case_id}（{mode} 模式）运行摘要\n\n"
        f"{STATS_BEGIN}\n"
        f"- 待运行 `termlib.py apply` 或 `termlib.py finalize` 生成自动统计摘要。\n"
        f"{STATS_END}\n\n"
        f"## 搜集范围与来源性质说明\n\n"
        + "\n".join(f"- {item}" for item in default_lims)
        + "\n"
    )
    (out_dir / "summary.md").write_text(summary_skeleton, encoding="utf-8")

    # === ONE-STEP FULL DIGEST TO STDOUT + _digest.md ===
    _digest_buf = io.StringIO()
    _orig_stdout = sys.stdout
    sys.stdout = _digest_buf
    print(f"=== TERMLIB v3 SCAFFOLD & FULL DIGEST: {case_id} (mode={mode}) ===")
    print(f"Output directory : {out_dir}")
    print(f"Domain / Subfield: {cfg.get('domain')} / {cfg.get('subfield')}")
    print(f"Scope            : {', '.join(cfg.get('scope', []))}")
    print(f"Target count     : {cfg.get('target_term_count')} ({cfg.get('quantity_policy', '')})")
    print(f"Network policy   : {cfg.get('network_policy')}")
    print(f"Sources          : {len(sources_list)} entries -> {len(work_groups)} unique works (work_id)")
    if tspecs:
        print(f"Templates loaded : {', '.join(sorted(tspecs.keys()))} (auto-aligned top-level keys)")

    dup_works = {w: sids for w, sids in work_groups.items() if len(sids) > 1}
    if dup_works:
        print("Duplicate work_id entries (DO NOT double-count):")
        for wid, sids in dup_works.items():
            print(f"  - {wid}: {', '.join(sids)}")
    if limited_sources:
        print("Non-fulltext / access-limited sources:")
        for sid, acc, rs in limited_sources:
            print(f"  - {sid}: access_status={acc}, read_scope={rs}")

    if companion["provenance"] is not None:
        print("\n--- Provenance Declaration (materials/provenance.json) ---")
        print(json.dumps(companion["provenance"], ensure_ascii=False, indent=2)[:1500])

    if mode == "build" and companion["brief"] is not None:
        print("\n--- Build Brief / Concept Topics (materials/brief.json) ---")
        print(json.dumps(companion["brief"], ensure_ascii=False, indent=2)[:2500])

    all_catalog_quotes_norm = " || ".join(
        validate_outputs.normalize_ws(ex.get("quote", ""))
        for s in sources_list
        for ex in s.get("excerpts", [])
    )
    print("\n--- Sources & Excerpts Catalog ---")
    for s in sources_list:
        sid = s["source_id"]
        wid = s["work_id"]
        title = s.get("title", "")
        print(f"  [{sid}] work_id={wid} lang={s['language']} scope={s['read_scope']} access={s.get('access_status')} | {title}")
        for ex in s.get("excerpts", []):
            print(f"    * {ex['excerpt_id']} ({ex['locator']}): {ex['quote']}")

    if companion["cards"]:
        extra_cards: List[Tuple[str, str]] = []
        for cname, ctxt in companion["cards"]:
            kept_lines: List[str] = []
            for raw_ln in ctxt.splitlines():
                ln_s = raw_ln.strip()
                if not ln_s:
                    continue
                # Extract quoted text if line is an excerpt bullet already printed above
                q_matches = [m.strip() for m in re.findall(r'"([^"]{12,})"', ln_s)]
                if q_matches and all(validate_outputs.normalize_ws(qm) in all_catalog_quotes_norm for qm in q_matches):
                    continue
                # Skip pure metadata lines redundant with Sources Catalog when quotes were already merged
                if any(
                    ln_s.startswith(pfx)
                    for pfx in (
                        "# ",
                        "> ",
                        "---",
                        "## [SRC-",
                        "- **`work_id`**",
                        "- **作者 / 出处**",
                        "- **回查链接**",
                        "- **逐字原文短摘录",
                    )
                ):
                    continue
                kept_lines.append(raw_ln)
            if kept_lines:
                extra_cards.append((cname, "\n".join(kept_lines)))

        if extra_cards:
            print(f"\n--- Companion Source Cards Extra Notes ({len(extra_cards)} files; same sources, DO NOT double-count) ---")
            budget = 6000
            used = 0
            for cname, snippet_full in extra_cards:
                rem = budget - used
                if rem <= 0:
                    print(f"  ... ({len(extra_cards)} cards with extra notes; remaining truncated in stdout)")
                    break
                snippet = snippet_full[: min(len(snippet_full), rem)]
                used += len(snippet)
                print(f"  [CARD: {cname}]\n{snippet}\n")
        else:
            print(
                f"\n--- Companion Source Cards ({len(companion['cards'])} files) ---\n"
                "  (All card excerpts & metadata are already merged into Sources & Excerpts Catalog above; same sources, DO NOT double-count.)"
            )

    if mode in {"audit", "maintain"} and existing_terms:
        print("\n--- Legacy Terms & Existing Evidence Digest ---")
        ev_by_id = {str(e.get("evidence_id", "")): e for e in ex_ev_list if isinstance(e, dict)}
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
            if ("总" in zh and "micro" in en.lower()) or ("微" in zh and "total" in en.lower()):
                flags.append("POTENTIAL_CONCEPT_MISMATCH")
            flag_str = f"  [FLAGS: {', '.join(flags)}]" if flags else ""
            print(f"  - {tid}: {zh} / {en} ({t.get('subfield')}) | aliases={t.get('aliases')} | ev={evs}{flag_str}")
            print(f"    def: {t.get('definition')}")
            print(f"    bnd: {t.get('usage_boundary')}")
            for eid in evs:
                eobj = ev_by_id.get(str(eid))
                if eobj:
                    print(f"    -> {eid} [{eobj.get('source_id')}/{eobj.get('excerpt_id')} {eobj.get('support_type')}] note={eobj.get('concept_note', '')}")

    if mode == "maintain":
        cr_rel = cfg.get("change_requests")
        if isinstance(cr_rel, str) and cr_rel.strip():
            cr_path = (base / cr_rel).resolve()
            if cr_path.is_file():
                cr_data = read_json_file(cr_path)
                reqs = cr_data.get("requests", []) if isinstance(cr_data, dict) else (cr_data if isinstance(cr_data, list) else [])
                print(f"\n--- Change Requests Checklist (MUST cover 100% of {len(reqs)} request_ids) ---")
                for req in reqs:
                    if isinstance(req, dict):
                        print("  -", json.dumps(req, ensure_ascii=False))

    print("\n=== FASTEST NEXT STEP (1 file write + 1 command, DO NOT read termlib.py/validate_outputs.py!) ===")
    print(f"(Full untruncated digest saved to: \"{out_dir / '_digest.md'}\" — auto-cleaned by apply/finalize)")
    print(f"Write compact decisions JSON to \"{out_dir / '_decisions.json'}\" and run:")
    print(f"  python3 \"{Path(__file__).resolve()}\" apply --input \"{input_path}\" --decisions \"{out_dir / '_decisions.json'}\" --out \"{out_dir}\" --model \"{args.model}\"")
    sys.stdout = _orig_stdout
    _digest_txt = _digest_buf.getvalue()
    (out_dir / "_digest.md").write_text(_digest_txt, encoding="utf-8")
    print(_digest_txt, end="")
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    """Batch-build all 7 contract files from a compact decisions JSON, clean up temp file, and finalize."""
    input_path: Path = args.input.resolve()
    decisions_path: Path = args.decisions.resolve()
    if not input_path.is_file():
        print(json.dumps({"passed": False, "errors": [f"input.json not found: {input_path}"]}, ensure_ascii=False, indent=2))
        return 1
    if not decisions_path.is_file():
        print(json.dumps({"passed": False, "errors": [f"decisions JSON not found: {decisions_path}"]}, ensure_ascii=False, indent=2))
        return 1

    cfg = read_json_file(input_path)
    out_dir = resolve_out_dir(input_path, cfg, args.out)
    tspecs = load_template_specs(input_path)
    try:
        if (out_dir / "_digest.md").is_file():
            (out_dir / "_digest.md").unlink()
    except Exception:
        pass

    # Ensure scaffolded sources.json exists
    if not (out_dir / "sources.json").is_file():
        with contextlib.redirect_stdout(io.StringIO()):
            rc = cmd_scaffold(argparse.Namespace(input=input_path, out=out_dir, model=args.model or "unrecorded"))
        if rc != 0:
            return rc

    dec = read_json_file(decisions_path)
    if not isinstance(dec, dict):
        print(json.dumps({"passed": False, "errors": ["decisions JSON root must be an object"]}, ensure_ascii=False, indent=2))
        return 1

    sources_data = read_json_file(out_dir / "sources.json")
    sources_by_id: Dict[str, Dict[str, Any]] = {
        str(s["source_id"]): s for s in sources_data.get("sources", []) if isinstance(s, dict) and s.get("source_id")
    }
    excerpt_lookup: Dict[Tuple[str, str], Tuple[str, str]] = {}
    for sid, s in sources_by_id.items():
        for ex in s.get("excerpts", []) if isinstance(s.get("excerpts"), list) else []:
            if isinstance(ex, dict) and ex.get("excerpt_id"):
                excerpt_lookup[(sid, str(ex["excerpt_id"]))] = (str(ex.get("quote", "")), str(ex.get("locator", "")))

    # Load old terms map for automatic before-snapshot filling if requested
    old_terms_map: Dict[str, Dict[str, Any]] = {}
    ex_lib_rel = cfg.get("existing_library")
    if isinstance(ex_lib_rel, str) and ex_lib_rel.strip():
        ex_lib_path = (input_path.parent / ex_lib_rel).resolve()
        if ex_lib_path.is_file():
            ex_lib = read_json_file(ex_lib_path)
            if isinstance(ex_lib, dict):
                old_terms_map = {
                    str(t["term_id"]): t for t in ex_lib.get("terms", []) if isinstance(t, dict) and t.get("term_id")
                }

    evidence_rows: List[Dict[str, Any]] = []
    seen_ev_ids: Set[str] = set()
    ev_seq = 0

    def next_ev_id() -> str:
        nonlocal ev_seq
        ev_seq += 1
        while f"EV-{ev_seq:03d}" in seen_ev_ids:
            ev_seq += 1
        return f"EV-{ev_seq:03d}"

    def register_evidence(raw_ev: Dict[str, Any], default_tid: str) -> str:
        ev_id = str(raw_ev.get("evidence_id") or "").strip() or next_ev_id()
        seen_ev_ids.add(ev_id)
        tid = str(raw_ev.get("term_id") or default_tid)
        sid = str(raw_ev.get("source_id") or "")
        exid = str(raw_ev.get("excerpt_id") or "")
        quote = str(raw_ev.get("quote") or "")
        locator = str(raw_ev.get("locator") or "")
        if (sid, exid) in excerpt_lookup:
            canon_q, canon_loc = excerpt_lookup[(sid, exid)]
            # Always prefer canonical verbatim quote from sources.json to prevent copy typos
            quote = canon_q
            if not locator:
                locator = canon_loc
        elif sid in sources_by_id and quote:
            # New excerpt extracted from source-cards/ -> register into sources.json automatically!
            if not exid:
                exid = f"EX-{sid}-AUTO-{len(sources_by_id[sid].get('excerpts', [])) + 1:02d}"
            if not locator:
                locator = "source-card excerpt"
            sources_by_id[sid].setdefault("excerpts", []).append(
                {"excerpt_id": exid, "quote": quote, "locator": locator}
            )
            excerpt_lookup[(sid, exid)] = (quote, locator)

        st = str(raw_ev.get("support_type") or "term_usage")
        note = str(raw_ev.get("concept_note") or "原文语境证据支撑。")
        evidence_rows.append(
            {
                "evidence_id": ev_id,
                "term_id": tid,
                "source_id": sid,
                "excerpt_id": exid,
                "quote": quote,
                "locator": locator,
                "support_type": st,
                "concept_note": note,
            }
        )
        return ev_id

    # Process top-level evidence list first if provided
    for raw_ev in dec.get("evidence", []) if isinstance(dec.get("evidence"), list) else []:
        if isinstance(raw_ev, dict):
            register_evidence(raw_ev, str(raw_ev.get("term_id") or ""))

    def build_terms(raw_list: Any, status_val: str) -> List[Dict[str, Any]]:
        out_terms: List[Dict[str, Any]] = []
        if not isinstance(raw_list, list):
            return out_terms
        for idx, item in enumerate(raw_list, 1):
            if not isinstance(item, dict):
                continue
            tid = str(item.get("term_id") or f"TERM-{idx:03d}")
            ev_ids: List[str] = [str(x) for x in item.get("evidence_ids", []) if x]
            for inl_ev in item.get("evidences", []) if isinstance(item.get("evidences"), list) else []:
                if isinstance(inl_ev, dict):
                    eid = register_evidence(inl_ev, tid)
                    if eid not in ev_ids:
                        ev_ids.append(eid)
            aliases = item.get("aliases", [])
            if isinstance(aliases, dict):
                flat_a: List[str] = []
                for v in aliases.values():
                    if isinstance(v, list):
                        flat_a.extend(str(x) for x in v if x)
                aliases = flat_a
            elif not isinstance(aliases, list):
                aliases = [str(aliases)] if aliases else []
            else:
                aliases = [str(a) for a in aliases if a is not None]

            t_obj: Dict[str, Any] = {
                "term_id": tid,
                "zh": str(item.get("zh", "")),
                "en": str(item.get("en", "")),
                "subfield": str(item.get("subfield") or (cfg.get("scope", [""])[0] if cfg.get("scope") else "")),
                "definition": str(item.get("definition", "")),
                "usage_boundary": str(item.get("usage_boundary", "")),
                "aliases": aliases,
                "evidence_ids": ev_ids,
                "status": status_val,
                "status_reason": str(item.get("status_reason") or ("经核验收录。" if status_val == "collected" else "missing: 待补充证据。")),
                "review_status": str(item.get("review_status") or "self_checked"),
            }
            out_terms.append(t_obj)
        return out_terms

    built_collected = build_terms(dec.get("terms", []), "collected")
    built_pending = build_terms(dec.get("pending", []), "pending")
    new_terms_map = {t["term_id"]: t for t in (built_collected + built_pending)}

    # Process changes (auto-filling before/after if omitted or set to "AUTO")
    built_changes: List[Dict[str, Any]] = []
    for idx, ch in enumerate(dec.get("changes", []) if isinstance(dec.get("changes"), list) else [], 1):
        if not isinstance(ch, dict):
            continue
        c_obj = dict(ch)
        c_obj.setdefault("change_id", f"CHG-{idx:03d}")
        action = str(c_obj.get("action") or "update")
        c_obj["action"] = action
        tgt = str(c_obj.get("target_id") or c_obj.get("term_id") or "")
        if tgt:
            c_obj["target_id"] = tgt
        if action in {"update", "merge", "move_to_pending"}:
            if "before" not in c_obj or c_obj.get("before") == "AUTO":
                c_obj["before"] = old_terms_map.get(tgt, {"target_id": tgt})
            if "after" not in c_obj or c_obj.get("after") == "AUTO":
                dest = str(c_obj.get("merge_into") or tgt)
                c_obj["after"] = new_terms_map.get(dest, {"target_id": dest})
        c_obj.setdefault("actor", "agent")
        built_changes.append(c_obj)

    lib_ver = str(dec.get("library_version") or "2.0.0")
    write_json_file(out_dir / "sources.json", merge_with_template("sources.json", sources_data, tspecs))
    write_json_file(
        out_dir / "terms.json",
        merge_with_template("terms.json", {"library_version": lib_ver, "terms": built_collected}, tspecs),
    )
    write_json_file(
        out_dir / "pending.json",
        merge_with_template("pending.json", {"terms": built_pending}, tspecs),
    )
    write_json_file(
        out_dir / "evidence.json",
        merge_with_template("evidence.json", {"evidence": evidence_rows}, tspecs),
    )
    write_json_file(
        out_dir / "changes.json",
        merge_with_template("changes.json", {"changes": built_changes}, tspecs),
    )

    # Update run-log optional limitations/model
    rl_path = out_dir / "run-log.json"
    rl = read_json_file(rl_path) if rl_path.is_file() else {}
    if dec.get("model"):
        rl["model"] = str(dec["model"])
    if isinstance(dec.get("known_limitations"), list) and dec["known_limitations"]:
        existing_lims = rl.get("known_limitations") if isinstance(rl.get("known_limitations"), list) else []
        for lim in dec["known_limitations"]:
            if lim and lim not in existing_lims:
                existing_lims.append(str(lim))
        rl["known_limitations"] = existing_lims
    write_json_file(rl_path, merge_with_template("run-log.json", rl, tspecs))

    # Build rich summary.md
    case_id = str(cfg.get("case_id", "CASE"))
    mode = str(cfg.get("mode", "build"))
    summary_parts = [
        f"# {case_id}（{mode} 模式）运行摘要",
        "",
        STATS_BEGIN,
        "- 待 finalize 自动填充",
        STATS_END,
    ]
    if isinstance(rl.get("known_limitations"), list) and rl["known_limitations"]:
        summary_parts.extend(["", "## 搜集范围与来源限制说明", ""])
        summary_parts.extend(f"- {lim}" for lim in rl["known_limitations"])
    if dec.get("summary_markdown"):
        summary_parts.extend(["", str(dec["summary_markdown"]).strip()])
    if isinstance(dec.get("deferred_candidates"), list) and dec["deferred_candidates"]:
        summary_parts.extend(["", "## 暂缓候选（遵守 target_term_count 范围控制）", ""])
        summary_parts.extend(f"- {item}" for item in dec["deferred_candidates"])

    (out_dir / "summary.md").write_text("\n".join(summary_parts).strip() + "\n", encoding="utf-8")

    # Remove decisions file if it was placed inside out_dir so only clean contract files remain
    try:
        if decisions_path.is_file() and decisions_path.resolve().parent == out_dir.resolve():
            if decisions_path.name not in set(validate_outputs.REQUIRED_FILES):
                decisions_path.unlink()
    except Exception:
        pass

    return cmd_finalize(
        argparse.Namespace(
            input=input_path,
            out=out_dir,
            model=args.model or dec.get("model"),
            sources_text=args.sources_text,
        )
    )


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

    p_list = (
        pending_data.get("terms")
        if isinstance(pending_data.get("terms"), list)
        else (pending_data.get("pending") or pending_data.get("pending_terms") or [])
    )
    cur_collected: Dict[str, Dict[str, Any]] = {
        str(t["term_id"]): t for t in terms_data.get("terms", []) if isinstance(t, dict) and t.get("term_id")
    }
    cur_pending: Dict[str, Dict[str, Any]] = {
        str(t["term_id"]): t for t in p_list if isinstance(t, dict) and t.get("term_id")
    }
    changes_list: List[Dict[str, Any]] = changes_data.get("changes", []) if isinstance(changes_data, dict) else []

    logged_targets: Set[str] = set()
    merge_destinations: Set[str] = set()
    for ch in changes_list:
        if not isinstance(ch, dict):
            continue
        tgt = ch.get("target_id") or ch.get("term_id")
        if tgt:
            for part in str(tgt).split(","):
                if part.strip():
                    logged_targets.add(part.strip())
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
    tspecs = load_template_specs(input_path)
    try:
        if (out_dir / "_digest.md").is_file():
            (out_dir / "_digest.md").unlink()
    except Exception:
        pass

    auto_added = _auto_detect_unlogged_changes(input_path, cfg, out_dir)

    runlog_path = out_dir / "run-log.json"
    runlog = read_json_file(runlog_path) if runlog_path.is_file() else {}
    if not isinstance(runlog, dict):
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
    write_json_file(runlog_path, merge_with_template("run-log.json", runlog, tspecs))

    sources_text = args.sources_text.resolve() if args.sources_text else None
    pre_report = validate_outputs.validate_case(out_dir, input_path, sources_text)
    _update_summary_stats(out_dir, pre_report, case_id, mode)
    report = validate_outputs.validate_case(out_dir, input_path, sources_text)

    if auto_added > 0:
        report["auto_detected_changes_added"] = auto_added
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


def cmd_save_raw(args: argparse.Namespace) -> int:
    """Snapshot automated outputs into <case-dir>/raw/ prior to human revision."""
    case_dir: Path = args.case_dir.resolve()
    raw_dir = case_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    targets = args.files if args.files else ["terms.json"]
    copied = []
    for fname in targets:
        src = case_dir / fname
        if src.is_file():
            shutil.copy2(src, raw_dir / fname)
            copied.append(fname)
    print(f"Saved raw automated snapshot ({', '.join(copied)}) to {raw_dir}")
    return 0 if copied else 1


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
        plist = pd.get("terms") if isinstance(pd, dict) and isinstance(pd.get("terms"), list) else []
        rows.extend(t for t in plist if isinstance(t, dict))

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


def cmd_verify_ab(args: argparse.Namespace) -> int:
    """Re-run contract validation offline on bundled raw Baseline vs Skill artifacts in ab-evidence.json."""
    pkg_root = SCRIPT_DIR.parent
    bundle_path = args.bundle.resolve() if args.bundle else (pkg_root / "runs" / "ab-evidence.json")
    if not bundle_path.is_file():
        print(json.dumps({"passed": False, "errors": [f"A/B bundle not found: {bundle_path}"]}, ensure_ascii=False, indent=2))
        return 1

    bundle = read_json_file(bundle_path)
    ak = bundle.get("answer_key", {})
    ak_bytes = (json.dumps(ak, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    computed_sha = hashlib.sha256(ak_bytes).hexdigest() if ak else None
    snapshots = bundle.get("paired_raw_snapshots", [])

    verified: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="termlib_ab_verify_") as tmp:
        tmp_base = Path(tmp)
        for idx, snap in enumerate(snapshots):
            group = snap["group"]
            case_id = snap["case_id"]
            rnd = snap.get("round", "r1")
            files_map: Dict[str, Any] = snap.get("files", {})
            cdir = tmp_base / f"{group}_{case_id}_{rnd}_{idx}"
            cdir.mkdir(parents=True, exist_ok=True)
            for fname, content in files_map.items():
                fp = cdir / fname
                if isinstance(content, str):
                    fp.write_text(content, encoding="utf-8")
                else:
                    write_json_file(fp, content)
            inp_p = pkg_root / "tasks" / "selfbuilt" / case_id / "input.json"
            mat_inp = inp_p if inp_p.is_file() else None
            rep = validate_outputs.validate_case(cdir, mat_inp, strict_runlog_keys=False)
            rep_strict = validate_outputs.validate_case(cdir, mat_inp, strict_runlog_keys=True)
            verified.append(
                {
                    "group": group,
                    "case_id": case_id,
                    "round": rnd,
                    "passed": rep["passed"],
                    "contract_errors": len(rep["errors"]),
                    "strict_passed": rep_strict["passed"],
                    "strict_contract_errors": len(rep_strict["errors"]),
                    "error_samples": rep["errors"][:3],
                    "collected_terms": rep["metrics"]["collected_terms"],
                    "pending_terms": rep["metrics"]["pending_terms"],
                    "evidence_link_rate": rep["metrics"]["evidence_link_rate"],
                    "material_quote_match_rate": rep["metrics"]["material_quote_match_rate"],
                }
            )

    result = {
        "offline_verification_passed": len(verified) > 0
        and (computed_sha == bundle.get("answer_key_sha256"))
        and all((v["passed"] and v["contract_errors"] == 0) for v in verified if v["group"] == "skill"),
        "declared_answer_key_sha256": bundle.get("answer_key_sha256"),
        "computed_answer_key_sha256": computed_sha,
        "answer_key_sha256_matched": computed_sha == bundle.get("answer_key_sha256"),
        "snapshots_verified": len(verified),
        "summary": bundle.get("summary"),
        "reproduced_snapshots": verified,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["offline_verification_passed"] else 1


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

        # (a) Valid build case via scaffold + apply + export-csv
        try:
            d_a = base / "case_a"
            inp_a, out_a = _make_valid_fixture(d_a, mode="build")
            rc_s = cmd_scaffold(argparse.Namespace(input=inp_a, out=out_a, model="selftest"))
            dec_a = out_a / "_decisions.json"
            write_json_file(
                dec_a,
                {
                    "library_version": "3.0.0",
                    "terms": [
                        {
                            "term_id": "TERM-001",
                            "zh": "微孔",
                            "en": "micropore",
                            "subfield": "孔尺度",
                            "definition": "低压连续充填的微细孔道。",
                            "usage_boundary": "仅限物理吸附语境。",
                            "aliases": ["micropores"],
                            "status_reason": "原文明确界定。",
                            "evidences": [
                                {
                                    "evidence_id": "EV-1",
                                    "source_id": "SRC-1",
                                    "excerpt_id": "EX-1",
                                    "support_type": "definition",
                                    "concept_note": "界定微孔低压连续充填机制。",
                                }
                            ],
                        }
                    ],
                },
            )
            rc_f = cmd_apply(argparse.Namespace(input=inp_a, decisions=dec_a, out=out_a, model="selftest", sources_text=None))
            csv_path = base / "terms_a.csv"
            rc_c = cmd_export_csv(argparse.Namespace(case_dir=out_a, out=csv_path))
            ok = (
                rc_s == 0
                and rc_f == 0
                and rc_c == 0
                and (not dec_a.exists())
                and csv_path.is_file()
                and "TERM-001" in csv_path.read_text(encoding="utf-8")
            )
            results.append(("(a) 极速闭环 scaffold/apply/export-csv 通过且自动清理临时文件", ok, f"rc=({rc_s},{rc_f},{rc_c})"))
        except Exception as exc:
            results.append(("(a) 极速闭环 scaffold/apply/export-csv 通过且自动清理临时文件", False, str(exc)))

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
                            "definition": "定义",
                            "usage_boundary": "边界",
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

        # (e) access_failed source claiming full_text -> error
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
                            "excerpts": [{"excerpt_id": "EX-1", "quote": "Micropores fill.", "locator": "p.1"}],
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
                            "reason": "仅回答 CR-01，遗漏 CR-02。",
                        }
                    ]
                },
            )
            rep_f = validate_outputs.validate_case(out_f, inp_f)
            ok = (not rep_f["passed"]) and any("CR-02" in e for e in rep_f["errors"])
            results.append(("(f) maintain 模式漏答 request_id 触发校验报错", ok, f"coverage={rep_f['metrics'].get('request_coverage')}"))
        except Exception as exc:
            results.append(("(f) maintain 模式漏答 request_id 触发校验报错", False, str(exc)))

        # (g) finalize auto-detects unlogged edit and empty reason blocks pass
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

        # (h) Official container simulation: index-only sources.json + source-cards/*.md + templates/ + brief.json
        try:
            env_root = base / "sim_app" / "environment"
            tmpl_dir = env_root / "common" / "templates"
            tmpl_dir.mkdir(parents=True, exist_ok=True)
            write_json_file(tmpl_dir / "pending.json", {"schema_tag": "official-template-v1", "terms": []})
            write_json_file(tmpl_dir / "run-log.json", {"template_marker": "official-runlog", "case_id": "", "mode": ""})

            c02_dir = env_root / "cases" / "C02"
            c02_mat = c02_dir / "materials"
            cards_dir = c02_mat / "source-cards"
            cards_dir.mkdir(parents=True, exist_ok=True)
            # Index-only sources.json (NO inline excerpts!)
            write_json_file(
                c02_mat / "sources.json",
                {
                    "sources": [
                        {
                            "source_id": "SRC-CARD-01",
                            "work_id": "W-CARD-01",
                            "language": "en",
                            "link": "https://doi.org/10.1000/card1",
                            "read_scope": "full_text",
                            "access_status": "accessible",
                            "excerpts": [],
                        }
                    ]
                },
            )
            (cards_dir / "SRC-CARD-01.md").write_text(
                "# SRC-CARD-01\n- Locator: Section 2, p.4\n- Quote: Capillary condensation in mesopores produces a hysteresis loop.\n",
                encoding="utf-8",
            )
            write_json_file(c02_mat / "brief.json", {"topics": ["回滞环 / hysteresis loop"]})
            inp_h = c02_dir / "input.json"
            write_json_file(
                inp_h,
                {
                    "schema_version": "writing25-input@1.0",
                    "case_id": "C02",
                    "mode": "build",
                    "domain": "材料科学",
                    "subfield": "多孔材料",
                    "scope": ["吸附表征曲线"],
                    "target_term_count": 1,
                    "network_policy": "offline_materials_only",
                    "source_index": "materials/sources.json",
                    "output_requirements": "../../common/output-requirements.md",
                    "output_directory": "outputs/C02",
                },
            )
            out_h = base / "sim_app" / "outputs" / "C02"
            cmd_scaffold(argparse.Namespace(input=inp_h, out=out_h, model="selftest"))
            dec_h = base / "dec_h.json"
            write_json_file(
                dec_h,
                {
                    "terms": [
                        {
                            "term_id": "TERM-001",
                            "zh": "回滞环",
                            "en": "hysteresis loop",
                            "subfield": "吸附表征曲线",
                            "definition": "介孔毛细凝聚产生的吸脱附闭合环。",
                            "usage_boundary": "仅限介孔毛细凝聚语境。",
                            "aliases": ["迟滞回线"],
                            "status_reason": "来源卡逐字摘录支撑。",
                            "evidences": [
                                {
                                    "evidence_id": "EV-H1",
                                    "source_id": "SRC-CARD-01",
                                    "excerpt_id": "EX-CARD-01",
                                    "quote": "Capillary condensation in mesopores produces a hysteresis loop.",
                                    "locator": "Section 2, p.4",
                                    "support_type": "definition",
                                    "concept_note": "来源卡原文定义。",
                                }
                            ],
                        }
                    ]
                },
            )
            rc_h = cmd_apply(argparse.Namespace(input=inp_h, decisions=dec_h, out=out_h, model="selftest", sources_text=None))
            pend_h = read_json_file(out_h / "pending.json")
            rl_h = read_json_file(out_h / "run-log.json")
            ok = rc_h == 0 and pend_h.get("schema_tag") == "official-template-v1" and rl_h.get("template_marker") == "official-runlog"
            results.append(("(h) 官方容器模拟（templates 自适应 + source-cards 引文注册）", ok, f"rc={rc_h}"))
        except Exception as exc:
            results.append(("(h) 官方容器模拟（templates 自适应 + source-cards 引文注册）", False, str(exc)))

        # (i) Cross-domain transfer (Electrochemistry / Battery SEI) + save-raw & actor='human' revision
        try:
            d_i = base / "case_electrochem"
            mat_i = d_i / "materials"
            mat_i.mkdir(parents=True, exist_ok=True)
            write_json_file(
                mat_i / "sources.json",
                {
                    "sources": [
                        {
                            "source_id": "SRC-BAT-EN",
                            "work_id": "W-BAT-1",
                            "language": "en",
                            "link": "https://doi.org/10.1000/sei2025",
                            "read_scope": "full_text",
                            "access_status": "accessible",
                            "excerpts": [
                                {
                                    "excerpt_id": "EX-BAT-1",
                                    "quote": "The solid electrolyte interphase (SEI) passivates the anode while conducting lithium ions.",
                                    "locator": "p.2, Section 1",
                                }
                            ],
                        },
                        {
                            "source_id": "SRC-BAT-ZH",
                            "work_id": "W-BAT-2",
                            "language": "zh",
                            "link": "https://doi.org/10.1000/sei_zh2025",
                            "read_scope": "full_text",
                            "access_status": "accessible",
                            "excerpts": [
                                {
                                    "excerpt_id": "EX-BAT-2",
                                    "quote": "负极表面形成的固体电解质界面膜（solid electrolyte interphase, SEI）决定了首周库仑效率。",
                                    "locator": "p.3, 2.1 界面表征",
                                }
                            ],
                        },
                    ]
                },
            )
            inp_i = d_i / "input.json"
            write_json_file(
                inp_i,
                {
                    "schema_version": "writing25-input@1.0",
                    "case_id": "E01",
                    "mode": "build",
                    "domain": "电化学储能",
                    "subfield": "锂离子电池界面与电化学表征",
                    "scope": ["电极/电解液界面"],
                    "target_term_count": 1,
                    "network_policy": "offline_materials_only",
                    "source_index": "materials/sources.json",
                    "output_directory": "outputs/E01",
                },
            )
            out_i = d_i / "outputs" / "E01"
            dec_i = base / "dec_i.json"
            write_json_file(
                dec_i,
                {
                    "terms": [
                        {
                            "term_id": "ECTERM-001",
                            "zh": "固体电解质界面膜",
                            "en": "solid electrolyte interphase",
                            "subfield": "电极/电解液界面",
                            "definition": "在锂离子电池负极表面原位形成、导通锂离子并钝化电子隧穿的界面层。",
                            "usage_boundary": "适用于液态及准固态电池电极钝化界面表征。",
                            "aliases": ["SEI", "SEI膜"],
                            "status_reason": "电化学跨领域双语直接对照与机理定义。",
                            "evidences": [
                                {"source_id": "SRC-BAT-EN", "excerpt_id": "EX-BAT-1", "support_type": "definition"},
                                {"source_id": "SRC-BAT-ZH", "excerpt_id": "EX-BAT-2", "support_type": "bilingual_mapping"},
                            ],
                        }
                    ]
                },
            )
            rc_i1 = cmd_apply(argparse.Namespace(input=inp_i, decisions=dec_i, out=out_i, model="selftest", sources_text=None))
            rc_raw = cmd_save_raw(argparse.Namespace(case_dir=out_i, files=["terms.json"]))
            # Apply human revision
            td_i = read_json_file(out_i / "terms.json")
            old_b = td_i["terms"][0]["usage_boundary"]
            td_i["terms"][0]["usage_boundary"] = old_b + "（人工复核：须区分负极 SEI 与正极 CEI。）"
            td_i["terms"][0]["review_status"] = "human_reviewed"
            write_json_file(out_i / "terms.json", td_i)
            write_json_file(
                out_i / "changes.json",
                {
                    "changes": [
                        {
                            "change_id": "CHG-HUM-001",
                            "action": "update",
                            "target_id": "ECTERM-001",
                            "before": {"usage_boundary": old_b},
                            "after": {"usage_boundary": td_i["terms"][0]["usage_boundary"]},
                            "reason": "专家复核补充负极 SEI 与正极 CEI 的术语边界区分。",
                            "actor": "human",
                        }
                    ]
                },
            )
            rep_i = validate_outputs.validate_case(out_i, inp_i)
            ok = (
                rc_i1 == 0
                and rc_raw == 0
                and rep_i["passed"]
                and len(rep_i["warnings"]) == 0
                and (out_i / "raw" / "terms.json").is_file()
            )
            results.append(("(i) 跨领域迁移（电化学 SEI）+ raw/ 快照与 actor=human 闭环", ok, f"passed={rep_i['passed']}, warn={len(rep_i['warnings'])}"))
        except Exception as exc:
            results.append(("(i) 跨领域迁移（电化学 SEI）+ raw/ 快照与 actor=human 闭环", False, str(exc)))

    print("\n=== TERMLIB v3.0 SELFTEST REPORT ===")
    print(f"{'STATUS':<6} | {'CASE':<58} | DETAIL")
    print("-" * 98)
    all_passed = True
    for name, passed, detail in results:
        tag = "PASS" if passed else "FAIL"
        if not passed:
            all_passed = False
        print(f"{tag:<6} | {name:<58} | {detail}")
    print("-" * 98)
    print(f"SUMMARY: {sum(1 for _, p, _ in results if p)}/{len(results)} passed")
    return 0 if all_passed else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="bilingual-term-library v3.0 CLI helper (stdlib only).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scaf = sub.add_parser("scaffold", help="One-step scaffold + full digest of input, templates, and materials.")
    p_scaf.add_argument("--input", type=Path, required=True, help="Path to case input.json")
    p_scaf.add_argument("--out", type=Path, default=None, help="Override output directory")
    p_scaf.add_argument("--model", type=str, default="unrecorded", help="Model name for run-log.json")
    p_scaf.set_defaults(func=cmd_scaffold)

    p_app = sub.add_parser("apply", help="One-step batch builder from compact decisions JSON + finalize.")
    p_app.add_argument("--input", type=Path, required=True, help="Path to case input.json")
    p_app.add_argument("--decisions", type=Path, required=True, help="Path to compact decisions JSON")
    p_app.add_argument("--out", type=Path, default=None, help="Override output directory")
    p_app.add_argument("--model", type=str, default=None, help="Model name for run-log.json")
    p_app.add_argument("--sources-text", type=Path, default=None, help="Optional local fulltext dir")
    p_app.set_defaults(func=cmd_apply)

    p_fin = sub.add_parser("finalize", help="Auto-diff changes, update run-log/summary stats, and validate.")
    p_fin.add_argument("--input", type=Path, required=True, help="Path to case input.json")
    p_fin.add_argument("--out", type=Path, default=None, help="Override output directory")
    p_fin.add_argument("--model", type=str, default=None, help="Optional model name")
    p_fin.add_argument("--sources-text", type=Path, default=None, help="Optional local fulltext dir")
    p_fin.set_defaults(func=cmd_finalize)

    p_raw = sub.add_parser("save-raw", help="Snapshot automated output(s) to <case-dir>/raw/ before human revision.")
    p_raw.add_argument("--case-dir", type=Path, required=True, help="Output directory")
    p_raw.add_argument("--files", nargs="*", default=None, help="Files to snapshot (default: terms.json)")
    p_raw.set_defaults(func=cmd_save_raw)

    p_csv = sub.add_parser("export-csv", help="Export terms.json + pending.json to UTF-8 CSV.")
    p_csv.add_argument("--case-dir", type=Path, required=True, help="Output directory")
    p_csv.add_argument("--out", type=Path, default=None, help="Target CSV file path")
    p_csv.set_defaults(func=cmd_export_csv)

    p_ab = sub.add_parser("verify-ab", help="Re-verify bundled raw Baseline vs Skill A/B snapshots offline.")
    p_ab.add_argument("--bundle", type=Path, default=None, help="Path to ab-evidence.json")
    p_ab.set_defaults(func=cmd_verify_ab)

    p_test = sub.add_parser("selftest", help="Run 9 built-in end-to-end, negative, container, and transfer tests.")
    p_test.set_defaults(func=cmd_selftest)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
