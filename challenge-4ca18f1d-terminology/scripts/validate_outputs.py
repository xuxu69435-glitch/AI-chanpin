#!/usr/bin/env python3
"""Validate writing25-input@1.0 bilingual terminology outputs using Python 3.8+ stdlib only.

v3.0 upgrades:
- Auto-discovers companion templates/ directory (relative to --materials input.json) and checks
  template top-level keys without rejecting template-native field names.
- Collects verbatim quote corpus from BOTH source_index (sources.json) AND materials/source-cards/.
- Validates raw/ snapshot + actor='human' revision consistency when human revisions are declared.
- Backward-compatible with v1.0 and v2.0 outputs.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

REQUIRED_FILES = [
    "terms.json",
    "pending.json",
    "sources.json",
    "evidence.json",
    "changes.json",
    "run-log.json",
    "summary.md",
]

TERM_REQUIRED_FIELDS = [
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
]

EVIDENCE_REQUIRED_FIELDS = [
    "evidence_id",
    "term_id",
    "source_id",
    "excerpt_id",
    "quote",
    "locator",
    "support_type",
    "concept_note",
]

VALID_SUPPORT_TYPES = {"term_usage", "definition", "bilingual_mapping"}
VALID_ISSUE_STATES = {"accessible", "missing", "unread", "access_failed", "concept_mismatch"}
VALID_REVIEW_STATUSES = {"unreviewed", "self_checked", "human_reviewed"}

# Flexible run-log key groups (accepts either canonical or common official template aliases)
RUNLOG_KEY_GROUPS: List[Tuple[str, ...]] = [
    ("case_id",),
    ("mode",),
    ("model", "model_name"),
    ("tools", "tools_used"),
    ("network_used", "network", "network_policy"),
    ("started_at", "start_time"),
    ("finished_at", "end_time", "completed_at"),
    ("human_revision", "human_edits", "human_changes"),
    ("known_limitations", "limitations", "unfinished"),
]


def normalize_ws(text: str) -> str:
    """Remove all whitespace characters for PDF/line-wrap tolerant verbatim matching."""
    return re.sub(r"\s+", "", text or "")


def load_json(path: Path, errors: List[str]) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"JSON parse error in {path.name}: {exc}")
        return None


def load_input_config(input_json_path: Optional[Path]) -> Optional[Dict[str, Any]]:
    if input_json_path is None or not input_json_path.is_file():
        return None
    try:
        data = json.loads(input_json_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def discover_templates_dir(input_json_path: Optional[Path]) -> Optional[Path]:
    """Locate official templates/ directory relative to input.json or standard container paths."""
    if input_json_path is None:
        return None
    base = input_json_path.resolve().parent
    candidates = [
        base / "templates",
        base / "materials" / "templates",
        base.parent / "templates",
        base.parent.parent / "common" / "templates",
        base.parent.parent / "templates",
        Path("/app/environment/common/templates"),
        Path("/input/templates"),
    ]
    cfg = load_input_config(input_json_path)
    if cfg and isinstance(cfg.get("output_requirements"), str):
        req_parent = (base / cfg["output_requirements"]).resolve().parent
        candidates.insert(0, req_parent / "templates")
    for cand in candidates:
        try:
            if cand.is_dir():
                return cand.resolve()
        except Exception:
            continue
    return None


def collect_material_corpus(input_json_path: Path) -> List[str]:
    """Collect normalized text snippets from input.json's source_index and source-cards/."""
    corpus: List[str] = []
    base = input_json_path.parent
    cfg = load_input_config(input_json_path)
    if cfg is None:
        return corpus

    source_index = cfg.get("source_index")
    checked_dirs: Set[Path] = set()
    if isinstance(source_index, str):
        sp = (base / source_index).resolve()
        if sp.is_file():
            raw = sp.read_text(encoding="utf-8", errors="ignore")
            corpus.append(normalize_ws(raw))
            try:
                sdata = json.loads(raw)
                for src in sdata.get("sources", []) if isinstance(sdata, dict) else []:
                    for ex in src.get("excerpts", []) if isinstance(src, dict) else []:
                        if isinstance(ex, dict) and isinstance(ex.get("quote"), str):
                            corpus.append(normalize_ws(ex["quote"]))
            except Exception:
                pass
            checked_dirs.add(sp.parent / "source-cards")

    checked_dirs.add((base / "materials" / "source-cards").resolve())
    for cards_dir in checked_dirs:
        if cards_dir.is_dir():
            for fp in sorted(cards_dir.rglob("*")):
                if fp.is_file() and fp.suffix.lower() in {".md", ".txt", ".json", ".yaml", ".yml"}:
                    corpus.append(normalize_ws(fp.read_text(encoding="utf-8", errors="ignore")))
    return corpus


def collect_expected_request_ids(input_json_path: Path) -> Optional[List[str]]:
    """Return expected request_ids when input.json is in maintain mode with change_requests."""
    cfg = load_input_config(input_json_path)
    if cfg is None or cfg.get("mode") != "maintain":
        return None
    cr_rel = cfg.get("change_requests")
    if not isinstance(cr_rel, str) or not cr_rel.strip():
        return None
    cr_path = (input_json_path.parent / cr_rel).resolve()
    if not cr_path.is_file():
        return None
    try:
        cr_data = json.loads(cr_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    reqs = cr_data.get("requests") if isinstance(cr_data, dict) else (cr_data if isinstance(cr_data, list) else None)
    if not isinstance(reqs, list):
        return None
    out: List[str] = []
    for item in reqs:
        if isinstance(item, dict):
            rid = item.get("request_id") or item.get("id")
            if rid:
                out.append(str(rid))
    return out


def collect_fulltext_corpus(sources_text_dir: Path) -> List[Tuple[str, str]]:
    docs: List[Tuple[str, str]] = []
    if sources_text_dir.is_dir():
        for fp in sorted(sources_text_dir.glob("*.txt")):
            docs.append((fp.name, normalize_ws(fp.read_text(encoding="utf-8", errors="ignore"))))
    return docs


def check_quote_in_corpus(quote: str, corpus_texts: List[str]) -> bool:
    q = normalize_ws(quote)
    if not q:
        return False
    return any(q in doc for doc in corpus_texts)


def validate_sources_only(sources_file: Path, sources_text_dir: Path) -> Dict[str, Any]:
    errors: List[str] = []
    data = load_json(sources_file, errors)
    fulltexts = collect_fulltext_corpus(sources_text_dir)
    docs = [t for _, t in fulltexts]
    total = 0
    matched = 0
    if isinstance(data, dict) and isinstance(data.get("sources"), list):
        for src in data["sources"]:
            sid = src.get("source_id", "<unknown>")
            if src.get("access_status") == "access_failed" and src.get("read_scope") == "full_text":
                errors.append(f"Source {sid} has access_status='access_failed' but claims read_scope='full_text'")
            for ex in src.get("excerpts", []):
                total += 1
                q = ex.get("quote", "")
                eid = ex.get("excerpt_id", "<unknown>")
                if len(q) > 200:
                    errors.append(f"Excerpt {sid}/{eid} exceeds 200 chars ({len(q)} chars)")
                if check_quote_in_corpus(q, docs):
                    matched += 1
                else:
                    errors.append(f"Excerpt {sid}/{eid} not found verbatim in {sources_text_dir}: {q[:80]!r}")
    else:
        errors.append("sources.json missing top-level 'sources' list")

    return {
        "passed": len(errors) == 0,
        "checked_excerpts": total,
        "matched_excerpts": matched,
        "errors": errors,
    }


def _extract_list_container(data: Any, candidate_keys: Tuple[str, ...]) -> Optional[List[Any]]:
    if isinstance(data, dict):
        for k in candidate_keys:
            if isinstance(data.get(k), list):
                return data[k]
    return None


def validate_case(
    case_dir: Path,
    materials_input: Optional[Path] = None,
    sources_text_dir: Optional[Path] = None,
    strict_runlog_keys: bool = True,
) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []

    present_files = 0
    for fname in REQUIRED_FILES:
        if (case_dir / fname).is_file():
            present_files += 1
        else:
            errors.append(f"Missing required output file: {fname}")

    loaded: Dict[str, Any] = {}
    for fname in REQUIRED_FILES:
        fpath = case_dir / fname
        if fname.endswith(".json") and fpath.is_file():
            loaded[fname] = load_json(fpath, errors)

    terms_data = loaded.get("terms.json")
    pending_data = loaded.get("pending.json")
    sources_data = loaded.get("sources.json")
    evidence_data = loaded.get("evidence.json")
    changes_data = loaded.get("changes.json")
    runlog_data = loaded.get("run-log.json")

    if (case_dir / "summary.md").is_file():
        summary_txt = (case_dir / "summary.md").read_text(encoding="utf-8", errors="ignore").strip()
        if len(summary_txt) < 30:
            errors.append("summary.md is empty or too short (< 30 chars)")

    # Check template compatibility when templates/ exists
    templates_dir = discover_templates_dir(materials_input)
    template_runlog_keys: Optional[Set[str]] = None
    if templates_dir is not None:
        for fname in REQUIRED_FILES:
            if not fname.endswith(".json"):
                continue
            tfile = templates_dir / fname
            if tfile.is_file() and isinstance(loaded.get(fname), dict):
                try:
                    tobj = json.loads(tfile.read_text(encoding="utf-8"))
                    if isinstance(tobj, dict):
                        if fname == "run-log.json":
                            template_runlog_keys = set(tobj.keys())
                        for tk in tobj.keys():
                            if tk not in loaded[fname]:
                                errors.append(f"{fname} missing template top-level key '{tk}' (from {tfile})")
                except Exception:
                    pass

    # 1. Validate sources.json
    source_ids: Set[str] = set()
    work_ids: Set[str] = set()
    excerpt_map: Dict[Tuple[str, str], str] = {}
    sources_list = _extract_list_container(sources_data, ("sources",))
    if sources_list is not None:
        for idx, src in enumerate(sources_list):
            if not isinstance(src, dict):
                errors.append(f"sources[{idx}] must be an object")
                continue
            for field in ["source_id", "work_id", "language", "link", "read_scope", "excerpts"]:
                if field not in src or src[field] in (None, ""):
                    errors.append(f"sources[{idx}] missing required field '{field}'")
            sid = str(src.get("source_id", ""))
            wid = str(src.get("work_id", ""))
            if sid:
                if sid in source_ids:
                    errors.append(f"Duplicate source_id: {sid}")
                source_ids.add(sid)
            if wid:
                work_ids.add(wid)
            acc = src.get("access_status")
            if acc is not None and acc not in VALID_ISSUE_STATES:
                errors.append(f"Invalid access_status '{acc}' in source {sid}")
            read_scope = str(src.get("read_scope", ""))
            if acc == "access_failed" and read_scope == "full_text":
                errors.append(f"Source {sid} has access_status='access_failed' but claims read_scope='full_text'")
            excerpts = src.get("excerpts")
            if isinstance(excerpts, list):
                seen_ex: Set[str] = set()
                for eidx, ex in enumerate(excerpts):
                    if not isinstance(ex, dict):
                        errors.append(f"source {sid} excerpts[{eidx}] must be an object")
                        continue
                    for ef in ["excerpt_id", "quote", "locator"]:
                        if not ex.get(ef):
                            errors.append(f"source {sid} excerpts[{eidx}] missing '{ef}'")
                    eid = str(ex.get("excerpt_id", ""))
                    if eid in seen_ex:
                        errors.append(f"Duplicate excerpt_id '{eid}' in source {sid}")
                    seen_ex.add(eid)
                    excerpt_map[(sid, eid)] = str(ex.get("quote", ""))
            else:
                errors.append(f"source {sid} excerpts must be a list")
    else:
        errors.append("sources.json must contain a 'sources' list")

    # 2. Validate terms.json & pending.json
    all_term_ids: Set[str] = set()
    collected_term_ids: Set[str] = set()
    pending_term_ids: Set[str] = set()
    referenced_ev_ids: List[Tuple[str, str]] = []

    def check_term_list(data: Any, fname: str, expected_status: str, bucket: Set[str], list_keys: Tuple[str, ...]) -> int:
        tlist = _extract_list_container(data, list_keys)
        if tlist is None:
            errors.append(f"{fname} must contain a terms list ({'/'.join(list_keys)})")
            return 0
        if fname == "terms.json" and isinstance(data, dict) and not data.get("library_version"):
            errors.append("terms.json missing 'library_version'")
        count = 0
        for idx, t in enumerate(tlist):
            if not isinstance(t, dict):
                errors.append(f"{fname} terms[{idx}] must be an object")
                continue
            count += 1
            tid = str(t.get("term_id", f"#{idx}"))
            for f in TERM_REQUIRED_FIELDS:
                if f not in t:
                    errors.append(f"{fname} {tid} missing field '{f}'")
            if tid in all_term_ids:
                errors.append(f"Duplicate term_id across terms/pending: {tid}")
            all_term_ids.add(tid)
            bucket.add(tid)
            if t.get("status") != expected_status:
                errors.append(f"{fname} {tid} status must be '{expected_status}', got {t.get('status')!r}")
            if not str(t.get("status_reason", "")).strip():
                errors.append(f"{fname} {tid} must have non-empty status_reason")
            if "review_status" in t and t["review_status"] is not None:
                if t["review_status"] not in VALID_REVIEW_STATUSES:
                    errors.append(
                        f"{fname} {tid} invalid review_status {t['review_status']!r}; allowed: {sorted(VALID_REVIEW_STATUSES)}"
                    )
            aliases = t.get("aliases")
            if not isinstance(aliases, list):
                errors.append(f"{fname} {tid} aliases must be a list")
            elif not all(isinstance(a, str) for a in aliases):
                errors.append(f"{fname} {tid} aliases items must all be strings")
            ev_ids = t.get("evidence_ids")
            if not isinstance(ev_ids, list):
                errors.append(f"{fname} {tid} evidence_ids must be a list")
            else:
                if expected_status == "collected" and len(ev_ids) == 0:
                    errors.append(f"Collected term {tid} has empty evidence_ids")
                for ev in ev_ids:
                    referenced_ev_ids.append((tid, str(ev)))
        return count

    collected_count = check_term_list(terms_data, "terms.json", "collected", collected_term_ids, ("terms",))
    pending_count = check_term_list(pending_data, "pending.json", "pending", pending_term_ids, ("terms", "pending", "pending_terms"))

    # 3. Validate changes.json
    merged_or_archived_ids: Set[str] = set()
    covered_request_ids: Set[str] = set()
    has_human_actor = False
    changes_count = 0
    changes_list = _extract_list_container(changes_data, ("changes",))
    if changes_list is not None:
        changes_count = len(changes_list)
        for idx, ch in enumerate(changes_list):
            if not isinstance(ch, dict):
                errors.append(f"changes[{idx}] must be an object")
                continue
            action = str(ch.get("action") or ch.get("change_type") or "")
            if not action:
                errors.append(f"changes[{idx}] missing 'action'")
            if not str(ch.get("reason", "")).strip():
                errors.append(f"changes[{idx}] missing non-empty 'reason'")
            if ch.get("actor") == "human":
                has_human_actor = True
            if "auto_detected" in ch and not isinstance(ch["auto_detected"], bool):
                errors.append(f"changes[{idx}] 'auto_detected' must be a boolean")
            if "request_id" in ch and ch["request_id"]:
                if isinstance(ch["request_id"], str):
                    covered_request_ids.add(ch["request_id"])
                elif isinstance(ch["request_id"], list):
                    for rid in ch["request_id"]:
                        if rid:
                            covered_request_ids.add(str(rid))
            if "issue_type" in ch and ch["issue_type"] is not None and not isinstance(ch["issue_type"], str):
                errors.append(f"changes[{idx}] 'issue_type' must be a string")
            if "basis" in ch and ch["basis"] is not None and not isinstance(ch["basis"], str):
                errors.append(f"changes[{idx}] 'basis' must be a string")
            if action in {"update", "merge", "move_to_pending"}:
                if "before" not in ch or "after" not in ch:
                    errors.append(f"changes[{idx}] action '{action}' must include 'before' and 'after'")
            if action == "merge":
                if not ch.get("merge_into"):
                    errors.append(f"changes[{idx}] merge action missing 'merge_into'")
                tgt = ch.get("target_id") or ch.get("term_id")
                if tgt:
                    merged_or_archived_ids.add(str(tgt))
    else:
        errors.append("changes.json must contain a 'changes' list")

    # Check human revision -> raw/ directory preservation rule
    if has_human_actor:
        raw_dir = case_dir / "raw"
        if not raw_dir.is_dir() or not any(raw_dir.iterdir()):
            warnings.append("changes.json contains actor='human' but raw/ directory with automated raw output was not found.")

    # 4. Validate evidence.json & cross-references
    evidence_ids: Set[str] = set()
    evidence_rows: List[Dict[str, Any]] = []
    ev_list = _extract_list_container(evidence_data, ("evidence",))
    if ev_list is not None:
        for idx, ev in enumerate(ev_list):
            if not isinstance(ev, dict):
                errors.append(f"evidence[{idx}] must be an object")
                continue
            evidence_rows.append(ev)
            evid = str(ev.get("evidence_id", f"#{idx}"))
            for f in EVIDENCE_REQUIRED_FIELDS:
                if not ev.get(f):
                    errors.append(f"evidence {evid} missing non-empty '{f}'")
            if evid in evidence_ids:
                errors.append(f"Duplicate evidence_id: {evid}")
            evidence_ids.add(evid)

            st = ev.get("support_type")
            if st not in VALID_SUPPORT_TYPES:
                errors.append(f"evidence {evid} invalid support_type {st!r}; allowed: {sorted(VALID_SUPPORT_TYPES)}")

            tid = str(ev.get("term_id", ""))
            if tid and tid not in all_term_ids and tid not in merged_or_archived_ids:
                errors.append(f"evidence {evid} references unknown term_id '{tid}'")

            sid = str(ev.get("source_id", ""))
            exid = str(ev.get("excerpt_id", ""))
            if sid not in source_ids:
                errors.append(f"evidence {evid} references unknown source_id '{sid}'")
            elif (sid, exid) not in excerpt_map:
                errors.append(f"evidence {evid} references unknown excerpt_id '{exid}' in source '{sid}'")
            else:
                if normalize_ws(str(ev.get("quote", ""))) != normalize_ws(excerpt_map[(sid, exid)]):
                    errors.append(f"evidence {evid} quote does not match source excerpt {sid}/{exid}")
    else:
        errors.append("evidence.json must contain an 'evidence' list")

    # Check term -> evidence link integrity
    valid_ev_links = 0
    for tid, ev_id in referenced_ev_ids:
        if ev_id in evidence_ids:
            valid_ev_links += 1
        else:
            errors.append(f"Term {tid} references missing evidence_id '{ev_id}'")

    # 5. Validate run-log.json (template-adaptive when templates/run-log.json exists)
    if isinstance(runlog_data, dict):
        if template_runlog_keys is not None:
            for tk in template_runlog_keys:
                if tk not in runlog_data:
                    errors.append(f"run-log.json missing template field '{tk}'")
        elif strict_runlog_keys:
            for rf in ["case_id", "mode", "model", "tools", "network_used", "started_at", "finished_at", "human_revision", "known_limitations"]:
                if rf not in runlog_data:
                    errors.append(f"run-log.json missing field '{rf}'")
        else:
            for group in RUNLOG_KEY_GROUPS:
                if not any(k in runlog_data for k in group):
                    errors.append(f"run-log.json missing field '{group[0]}'")
    else:
        errors.append("run-log.json must be a JSON object")

    # 6. Optional material quote check + target_term_count warning + maintain request coverage
    material_checked = 0
    material_matched = 0
    request_coverage: Optional[float] = None
    if materials_input is not None:
        cfg = load_input_config(materials_input)
        if cfg is not None:
            ttc = cfg.get("target_term_count")
            if isinstance(ttc, int) and ttc > 0 and collected_count > ttc:
                warnings.append(
                    f"Collected terms ({collected_count}) exceed target_term_count ({ttc}); consider moving overflow candidates to summary.md deferred list."
                )

        expected_rids = collect_expected_request_ids(materials_input)
        if expected_rids:
            matched_rids = [rid for rid in expected_rids if rid in covered_request_ids]
            request_coverage = round(len(matched_rids) / len(expected_rids), 4)
            for rid in expected_rids:
                if rid not in covered_request_ids:
                    errors.append(f"Maintain mode missing change record for request_id '{rid}'")

        mcorpus = collect_material_corpus(materials_input)
        if mcorpus:
            for ev in evidence_rows:
                material_checked += 1
                q = str(ev.get("quote", ""))
                if check_quote_in_corpus(q, mcorpus):
                    material_matched += 1
                else:
                    errors.append(f"evidence {ev.get('evidence_id')} quote not found in input materials: {q[:80]!r}")

    # 7. Optional fulltext verbatim check (whitespace-normalized)
    fulltext_checked = 0
    fulltext_matched = 0
    if sources_text_dir is not None:
        ft_docs = [t for _, t in collect_fulltext_corpus(sources_text_dir)]
        for ev in evidence_rows:
            fulltext_checked += 1
            q = str(ev.get("quote", ""))
            if check_quote_in_corpus(q, ft_docs):
                fulltext_matched += 1
            else:
                errors.append(f"evidence {ev.get('evidence_id')} quote not found verbatim in {sources_text_dir}: {q[:80]!r}")

    link_rate = (valid_ev_links / len(referenced_ev_ids)) if referenced_ev_ids else 1.0
    mat_rate = (material_matched / material_checked) if material_checked else None
    ft_rate = (fulltext_matched / fulltext_checked) if fulltext_checked else None

    return {
        "passed": len(errors) == 0,
        "case_dir": str(case_dir),
        "templates_dir": str(templates_dir) if templates_dir else None,
        "metrics": {
            "required_files_present": f"{present_files}/{len(REQUIRED_FILES)}",
            "collected_terms": collected_count,
            "pending_terms": pending_count,
            "sources_entries": len(source_ids),
            "unique_works": len(work_ids),
            "evidence_records": len(evidence_rows),
            "changes_records": changes_count,
            "has_human_revision": has_human_actor,
            "evidence_link_rate": round(link_rate, 4),
            "request_coverage": request_coverage,
            "material_quote_match_rate": round(mat_rate, 4) if mat_rate is not None else None,
            "fulltext_quote_match_rate": round(ft_rate, 4) if ft_rate is not None else None,
        },
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate writing25-input@1.0 terminology outputs.")
    parser.add_argument("--case-dir", type=Path, help="Output directory containing the 7 contract files.")
    parser.add_argument("--materials", type=Path, default=None, help="Optional path to case input.json.")
    parser.add_argument("--sources-text", type=Path, default=None, help="Optional dir of extracted fulltext .txt files.")
    parser.add_argument("--check-sources-file", type=Path, default=None, help="Directly check a sources.json against --sources-text.")
    args = parser.parse_args()

    if args.check_sources_file:
        if not args.sources_text:
            print(json.dumps({"passed": False, "errors": ["--sources-text is required with --check-sources-file"]}, ensure_ascii=False, indent=2))
            return 1
        report = validate_sources_only(args.check_sources_file, args.sources_text)
    elif args.case_dir:
        report = validate_case(args.case_dir, args.materials, args.sources_text)
    else:
        parser.error("Provide --case-dir or --check-sources-file")
        return 1

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
