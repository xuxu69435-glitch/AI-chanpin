#!/usr/bin/env python3
"""Validate writing25-input@1.0 bilingual terminology outputs using Python stdlib only."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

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


def normalize_ws(text: str) -> str:
    """Remove all whitespace characters for PDF/line-wrap tolerant verbatim matching."""
    return re.sub(r"\s+", "", text or "")


def load_json(path: Path, errors: list[str]) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"JSON parse error in {path.name}: {exc}")
        return None


def collect_material_corpus(input_json_path: Path) -> list[str]:
    """Collect normalized text snippets from input.json's source_index and source-cards/."""
    corpus: list[str] = []
    base = input_json_path.parent
    try:
        cfg = json.loads(input_json_path.read_text(encoding="utf-8"))
    except Exception:
        return corpus

    source_index = cfg.get("source_index")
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
            cards_dir = sp.parent / "source-cards"
            if cards_dir.is_dir():
                for fp in sorted(cards_dir.rglob("*")):
                    if fp.is_file() and fp.suffix.lower() in {".md", ".txt", ".json"}:
                        corpus.append(normalize_ws(fp.read_text(encoding="utf-8", errors="ignore")))
    return corpus


def collect_fulltext_corpus(sources_text_dir: Path) -> list[tuple[str, str]]:
    docs: list[tuple[str, str]] = []
    if sources_text_dir.is_dir():
        for fp in sorted(sources_text_dir.glob("*.txt")):
            docs.append((fp.name, normalize_ws(fp.read_text(encoding="utf-8", errors="ignore"))))
    return docs


def check_quote_in_corpus(quote: str, corpus_texts: list[str]) -> bool:
    q = normalize_ws(quote)
    if not q:
        return False
    return any(q in doc for doc in corpus_texts)


def validate_sources_only(sources_file: Path, sources_text_dir: Path) -> dict[str, Any]:
    errors: list[str] = []
    data = load_json(sources_file, errors)
    fulltexts = collect_fulltext_corpus(sources_text_dir)
    docs = [t for _, t in fulltexts]
    total = 0
    matched = 0
    if isinstance(data, dict) and isinstance(data.get("sources"), list):
        for src in data["sources"]:
            sid = src.get("source_id", "<unknown>")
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


def validate_case(
    case_dir: Path,
    materials_input: Path | None = None,
    sources_text_dir: Path | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    present_files = 0
    for fname in REQUIRED_FILES:
        if (case_dir / fname).is_file():
            present_files += 1
        else:
            errors.append(f"Missing required output file: {fname}")

    terms_data = load_json(case_dir / "terms.json", errors) if (case_dir / "terms.json").is_file() else None
    pending_data = load_json(case_dir / "pending.json", errors) if (case_dir / "pending.json").is_file() else None
    sources_data = load_json(case_dir / "sources.json", errors) if (case_dir / "sources.json").is_file() else None
    evidence_data = load_json(case_dir / "evidence.json", errors) if (case_dir / "evidence.json").is_file() else None
    changes_data = load_json(case_dir / "changes.json", errors) if (case_dir / "changes.json").is_file() else None
    runlog_data = load_json(case_dir / "run-log.json", errors) if (case_dir / "run-log.json").is_file() else None

    if (case_dir / "summary.md").is_file():
        summary_txt = (case_dir / "summary.md").read_text(encoding="utf-8", errors="ignore").strip()
        if len(summary_txt) < 30:
            errors.append("summary.md is empty or too short (< 30 chars)")

    # 1. Validate sources.json
    source_ids: set[str] = set()
    work_ids: set[str] = set()
    excerpt_map: dict[tuple[str, str], str] = {}
    if isinstance(sources_data, dict) and isinstance(sources_data.get("sources"), list):
        for idx, src in enumerate(sources_data["sources"]):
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
            excerpts = src.get("excerpts")
            if isinstance(excerpts, list):
                seen_ex: set[str] = set()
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
    all_term_ids: set[str] = set()
    collected_term_ids: set[str] = set()
    pending_term_ids: set[str] = set()
    referenced_ev_ids: list[tuple[str, str]] = []

    def check_term_list(data: Any, fname: str, expected_status: str, bucket: set[str]) -> int:
        if not isinstance(data, dict) or not isinstance(data.get("terms"), list):
            errors.append(f"{fname} must contain a 'terms' list")
            return 0
        if fname == "terms.json" and not data.get("library_version"):
            errors.append("terms.json missing 'library_version'")
        count = 0
        for idx, t in enumerate(data["terms"]):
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
            if not isinstance(t.get("aliases"), list):
                errors.append(f"{fname} {tid} aliases must be a list")
            ev_ids = t.get("evidence_ids")
            if not isinstance(ev_ids, list):
                errors.append(f"{fname} {tid} evidence_ids must be a list")
            else:
                if expected_status == "collected" and len(ev_ids) == 0:
                    errors.append(f"Collected term {tid} has empty evidence_ids")
                for ev in ev_ids:
                    referenced_ev_ids.append((tid, str(ev)))
        return count

    collected_count = check_term_list(terms_data, "terms.json", "collected", collected_term_ids)
    pending_count = check_term_list(pending_data, "pending.json", "pending", pending_term_ids)

    # 3. Validate changes.json
    merged_or_archived_ids: set[str] = set()
    changes_count = 0
    if isinstance(changes_data, dict) and isinstance(changes_data.get("changes"), list):
        changes_count = len(changes_data["changes"])
        for idx, ch in enumerate(changes_data["changes"]):
            if not isinstance(ch, dict):
                errors.append(f"changes[{idx}] must be an object")
                continue
            action = str(ch.get("action", ""))
            if not action:
                errors.append(f"changes[{idx}] missing 'action'")
            if not str(ch.get("reason", "")).strip():
                errors.append(f"changes[{idx}] missing 'reason'")
            if action in {"update", "merge", "move_to_pending"}:
                if "before" not in ch or "after" not in ch:
                    errors.append(f"changes[{idx}] action '{action}' must include 'before' and 'after'")
            if action == "merge":
                if not ch.get("merge_into"):
                    errors.append(f"changes[{idx}] merge action missing 'merge_into'")
                if ch.get("target_id"):
                    merged_or_archived_ids.add(str(ch["target_id"]))
    else:
        errors.append("changes.json must contain a 'changes' list")

    # 4. Validate evidence.json & cross-references
    evidence_ids: set[str] = set()
    evidence_rows: list[dict[str, Any]] = []
    if isinstance(evidence_data, dict) and isinstance(evidence_data.get("evidence"), list):
        for idx, ev in enumerate(evidence_data["evidence"]):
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

    # 5. Validate run-log.json
    if isinstance(runlog_data, dict):
        for rf in ["case_id", "mode", "model", "tools", "network_used", "started_at", "finished_at", "human_revision", "known_limitations"]:
            if rf not in runlog_data:
                errors.append(f"run-log.json missing field '{rf}'")
    else:
        errors.append("run-log.json must be a JSON object")

    # 6. Optional material quote check
    material_checked = 0
    material_matched = 0
    if materials_input is not None:
        mcorpus = collect_material_corpus(materials_input)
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
        "metrics": {
            "required_files_present": f"{present_files}/{len(REQUIRED_FILES)}",
            "collected_terms": collected_count,
            "pending_terms": pending_count,
            "sources_entries": len(source_ids),
            "unique_works": len(work_ids),
            "evidence_records": len(evidence_rows),
            "changes_records": changes_count,
            "evidence_link_rate": round(link_rate, 4),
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
