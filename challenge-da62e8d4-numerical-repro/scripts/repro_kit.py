#!/usr/bin/env python3
"""
repro_kit.py - Deterministic inspection, PDF/AST extraction, candidate method runner,
and pre-agreed tolerance comparator for numerical paper reproduction & verification.

Pure Python 3 standard library core; opportunistically uses pypdf / fitz / pdfplumber /
pdftotext / pdftoppm+tesseract when available in the runtime container.

Subcommands:
  1) inspect:
     python3 repro_kit.py inspect --input-dir /input --work-dir /app/work --output-dir /app/output
     - Inventories all input files with SHA-256 hashes & detected roles
     - Parses case.json (case_id, output_contract, pre-agreed tolerances, stale-label warning)
     - Snapshots runtime environment (Python, OS, CPU, scientific packages, resources.yaml)
     - Extracts [Page N] text from any PDFs into /app/work/extracted_texts/
     - Parses Python ASTs of all candidate .py scripts (functions, defaults, constants, seeds, line numbers)
       and generates unified diffs between candidate methods
     - Saves an early honest partial /app/output/result.json skeleton immediately

  2) run-candidate:
     python3 repro_kit.py run-candidate --id candidate_a --cmd "python3 /input/candidate_a.py" \
       --cwd /app/work --log-dir /app/output/logs [--timeout 180]
     - Executes candidate method deterministically, capturing exit code, wall time,
       stdout/stderr logs with SHA-256, and auto-parsed numerical metrics

  3) compare-metrics:
     python3 repro_kit.py compare-metrics --spec /app/work/metrics_spec.json \
       --out /app/output/metric_comparison.json [--csv /app/output/metric_comparison.csv]
     - Evaluates measured candidate metrics against target/reference values under pre-agreed
       tolerances (abs_tol, rel_tol, or bounds [low, high]) with exact IEEE-754 arithmetic

  4) render-report:
     python3 repro_kit.py render-report --result /app/output/result.json \
       --out /app/output/reproduction_report.md
     - Generates a structured, human-auditable Markdown reproduction & attribution report
       synchronized 1:1 with result.json
"""

from __future__ import annotations

import argparse
import ast
import csv
import difflib
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

TOOLKIT_VERSION = "1.0.0"

SCIENTIFIC_PACKAGES = [
    "numpy",
    "scipy",
    "pandas",
    "scikit-learn",
    "sympy",
    "torch",
    "matplotlib",
    "statsmodels",
    "networkx",
    "numba",
    "jax",
    "xgboost",
    "lightgbm",
    "pypdf",
    "pymupdf",
    "pdfplumber",
    "pillow",
]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def classify_file_role(path: Path) -> str:
    ext = path.suffix.lower()
    name = path.name.lower()
    if name == "case.json":
        return "case_manifest"
    if name in ("task.md", "readme.md", "instructions.md"):
        return "task_instruction"
    if "contract" in name or "schema" in name:
        return "output_contract_doc"
    if ext == ".pdf":
        return "paper_pdf"
    if ext in (".xml", ".tex", ".bib"):
        return "paper_structured_source"
    if ext == ".py":
        return "candidate_code_or_script"
    if ext in (".ipynb", ".r", ".jl", ".m", ".sh", ".cpp", ".c", ".f90"):
        return "code_or_notebook"
    if ext in (".csv", ".tsv", ".parquet", ".npz", ".npy", ".h5", ".hdf5", ".dat"):
        return "dataset_or_table"
    if ext in (".json", ".yaml", ".yml", ".toml", ".ini", ".cfg"):
        return "config_or_metadata"
    if ext in (".md", ".txt", ".rst"):
        return "text_material"
    return "other_artifact"


# ---------------------------------------------------------------------------
# Environment Snapshot
# ---------------------------------------------------------------------------


def collect_env_snapshot(search_roots: Sequence[Path]) -> Dict[str, Any]:
    pkg_versions: Dict[str, Optional[str]] = {}
    for pkg in SCIENTIFIC_PACKAGES:
        try:
            pkg_versions[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            pkg_versions[pkg] = None
        except Exception:
            pkg_versions[pkg] = None

    installed_summary = {k: v for k, v in pkg_versions.items() if v is not None}

    resources_yaml_path: Optional[str] = None
    resources_yaml_text: Optional[str] = None
    candidate_res_paths = [
        Path("/app/environment/resources.yaml"),
        Path("/environment/resources.yaml"),
        Path("environment/resources.yaml"),
    ]
    for r in search_roots:
        candidate_res_paths.append(r / "environment" / "resources.yaml")
        candidate_res_paths.append(r.parent / "environment" / "resources.yaml")

    for rp in candidate_res_paths:
        if rp.exists() and rp.is_file():
            resources_yaml_path = rp.as_posix()
            try:
                resources_yaml_text = rp.read_text(encoding="utf-8", errors="replace")[:8000]
            except Exception:
                resources_yaml_text = None
            break

    cli_tools = {}
    for tool in ("python3", "pdftotext", "pdftoppm", "tesseract", "git", "gcc"):
        cli_tools[tool] = shutil.which(tool) is not None

    return {
        "captured_at_utc": utc_now_iso(),
        "python_version": sys.version.split()[0],
        "python_implementation": platform.python_implementation(),
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "system": platform.system(),
        "machine": platform.machine(),
        "processor": platform.processor() or None,
        "cpu_count": os.cpu_count(),
        "float_info": {
            "epsilon": sys.float_info.epsilon,
            "dig": sys.float_info.dig,
            "mant_dig": sys.float_info.mant_dig,
        },
        "pythonhashseed": os.environ.get("PYTHONHASHSEED", "not_set"),
        "installed_scientific_packages": installed_summary,
        "cli_tools_available": cli_tools,
        "resources_yaml_path": resources_yaml_path,
        "resources_yaml_excerpt": resources_yaml_text,
    }


# ---------------------------------------------------------------------------
# PDF Text Extraction (with page locators & scanned-page OCR fallback)
# ---------------------------------------------------------------------------


def extract_pdf_pages(pdf_path: Path) -> Tuple[List[Dict[str, Any]], str]:
    """Return (pages_list[{page, text, char_count}], method_used)."""
    pages: List[Dict[str, Any]] = []
    method_used = "none"

    # 1. Try PyMuPDF (fitz)
    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        for idx, page in enumerate(doc):
            txt = page.get_text("text") or ""
            pages.append({"page": idx + 1, "text": txt.strip(), "char_count": len(txt.strip())})
        doc.close()
        method_used = "pymupdf"
    except Exception:
        pages = []

    # 2. Try pypdf / PyPDF2
    if not pages:
        for mod_name in ("pypdf", "PyPDF2"):
            try:
                mod = __import__(mod_name)
                reader = mod.PdfReader(str(pdf_path))
                for idx, page in enumerate(reader.pages):
                    txt = page.extract_text() or ""
                    pages.append({"page": idx + 1, "text": txt.strip(), "char_count": len(txt.strip())})
                method_used = mod_name
                break
            except Exception:
                pages = []

    # 3. Try pdfplumber
    if not pages:
        try:
            import pdfplumber  # type: ignore

            with pdfplumber.open(str(pdf_path)) as pdf:
                for idx, page in enumerate(pdf.pages):
                    txt = page.extract_text() or ""
                    pages.append({"page": idx + 1, "text": txt.strip(), "char_count": len(txt.strip())})
            method_used = "pdfplumber"
        except Exception:
            pages = []

    # 3b. Try pdfminer.six / pypdfium2
    if not pages:
        try:
            from pdfminer.high_level import extract_pages  # type: ignore
            from pdfminer.layout import LTTextContainer  # type: ignore

            for idx, page_layout in enumerate(extract_pages(str(pdf_path))):
                chunks = [el.get_text() for el in page_layout if isinstance(el, LTTextContainer)]
                txt = "".join(chunks).strip()
                pages.append({"page": idx + 1, "text": txt, "char_count": len(txt)})
            if pages:
                method_used = "pdfminer_six"
        except Exception:
            pages = []

    if not pages:
        try:
            import pypdfium2 as pdfium  # type: ignore

            pdf = pdfium.PdfDocument(str(pdf_path))
            for idx in range(len(pdf)):
                page = pdf[idx]
                txt = (page.get_textpage().get_text_range() or "").strip()
                pages.append({"page": idx + 1, "text": txt, "char_count": len(txt)})
            if pages:
                method_used = "pypdfium2"
        except Exception:
            pages = []

    # 4. Try pdftotext CLI (form-feed \x0c splits pages!)
    if not pages and shutil.which("pdftotext"):
        try:
            proc = subprocess.run(
                ["pdftotext", "-layout", str(pdf_path), "-"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
            if proc.returncode == 0 and proc.stdout:
                raw_pages = proc.stdout.split("\x0c")
                if raw_pages and not raw_pages[-1].strip():
                    raw_pages = raw_pages[:-1]
                for idx, txt in enumerate(raw_pages):
                    pages.append({"page": idx + 1, "text": txt.strip(), "char_count": len(txt.strip())})
                method_used = "pdftotext_cli"
        except Exception:
            pages = []

    # 5. Scanned PDF OCR fallback if pages are empty/near-empty and pdftoppm + tesseract exist
    total_chars = sum(p["char_count"] for p in pages)
    if (not pages or total_chars < 40 * max(1, len(pages))) and shutil.which("pdftoppm") and shutil.which("tesseract"):
        try:
            with tempfile.TemporaryDirectory() as tmpd:
                prefix = Path(tmpd) / "page"
                subprocess.run(
                    ["pdftoppm", "-png", "-r", "200", str(pdf_path), str(prefix)],
                    capture_output=True,
                    timeout=120,
                    check=True,
                )
                imgs = sorted(Path(tmpd).glob("page-*.png"))
                ocr_pages = []
                for idx, img in enumerate(imgs):
                    op = subprocess.run(
                        ["tesseract", str(img), "stdout", "-l", "eng+chi_sim"],
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=60,
                    )
                    if op.returncode != 0:
                        op = subprocess.run(
                            ["tesseract", str(img), "stdout"],
                            capture_output=True,
                            text=True,
                            encoding="utf-8",
                            errors="replace",
                            timeout=60,
                        )
                    txt = (op.stdout or "").strip()
                    ocr_pages.append({"page": idx + 1, "text": txt, "char_count": len(txt)})
                if sum(p["char_count"] for p in ocr_pages) > total_chars:
                    pages = ocr_pages
                    method_used = f"{method_used}+tesseract_ocr" if method_used != "none" else "tesseract_ocr"
        except Exception:
            pass

    return pages, method_used


# ---------------------------------------------------------------------------
# Python AST Candidate Code Inspector
# ---------------------------------------------------------------------------


def _unparse_safe(node: Optional[ast.AST]) -> str:
    if node is None:
        return "None"
    try:
        return ast.unparse(node)
    except Exception:
        return "<expr>"


def analyze_python_file(py_path: Path) -> Dict[str, Any]:
    """Extract module constants, functions + default args, argparse flags, imports, and seed calls."""
    src = py_path.read_text(encoding="utf-8-sig", errors="replace")
    info: Dict[str, Any] = {
        "file": py_path.as_posix(),
        "name": py_path.name,
        "sha256": sha256_file(py_path),
        "line_count": len(src.splitlines()),
        "syntax_valid": True,
        "imports": [],
        "module_constants": [],
        "functions": [],
        "argparse_options": [],
        "random_seed_calls": [],
    }
    try:
        tree = ast.parse(src, filename=str(py_path))
    except SyntaxError as exc:
        info["syntax_valid"] = False
        info["syntax_error"] = f"Line {exc.lineno}: {exc.msg}"
        return info

    # Top-level imports & constants
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                info["imports"].append({"module": alias.name, "as": alias.asname, "line": node.lineno})
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            for alias in node.names:
                info["imports"].append({"module": f"{mod}.{alias.name}".strip("."), "as": alias.asname, "line": node.lineno})
        elif isinstance(node, ast.Assign):
            val_str = _unparse_safe(node.value)
            if len(val_str) <= 160:
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name):
                        info["module_constants"].append(
                            {"name": tgt.id, "value": val_str, "locator": f"{py_path.name}:L{node.lineno}"}
                        )
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            val_str = _unparse_safe(node.value) if node.value else None
            info["module_constants"].append(
                {"name": node.target.id, "value": val_str, "locator": f"{py_path.name}:L{node.lineno}"}
            )

    # Functions, defaults, argparse, and random seed calls
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args_list = []
            pos_args = [a.arg for a in node.args.args]
            n_defs = len(node.args.defaults)
            def_offset = len(pos_args) - n_defs
            for idx, arg_name in enumerate(pos_args):
                d_str = _unparse_safe(node.args.defaults[idx - def_offset]) if idx >= def_offset else None
                args_list.append({"arg": arg_name, "default": d_str})
            for kw_arg, kw_def in zip(node.args.kwonlyargs, node.args.kw_defaults):
                args_list.append({"arg": kw_arg.arg, "default": _unparse_safe(kw_def) if kw_def else None})
            info["functions"].append(
                {
                    "name": node.name,
                    "locator": f"{py_path.name}:L{node.lineno}",
                    "end_line": getattr(node, "end_lineno", node.lineno),
                    "parameters": args_list,
                }
            )
        elif isinstance(node, ast.Call):
            fn_str = _unparse_safe(node.func)
            if fn_str.endswith("add_argument"):
                flags = [_unparse_safe(a) for a in node.args]
                kws = {kw.arg: _unparse_safe(kw.value) for kw in node.keywords if kw.arg}
                info["argparse_options"].append(
                    {"flags": flags, "kwargs": kws, "locator": f"{py_path.name}:L{node.lineno}"}
                )
            if any(tok in fn_str.lower() for tok in ("seed", "randomstate", "default_rng")):
                call_str = _unparse_safe(node)
                if len(call_str) <= 160:
                    info["random_seed_calls"].append({"call": call_str, "locator": f"{py_path.name}:L{node.lineno}"})

    return info


# ---------------------------------------------------------------------------
# Output Contract Parser & Early Skeleton Initializer
# ---------------------------------------------------------------------------


def parse_output_contract(case_obj: Dict[str, Any]) -> Dict[str, Any]:
    """Extract required output_contract fields and descriptions from case.json without hardcoded assumptions."""
    oc = case_obj.get("output_contract")
    required_fields: List[str] = []
    field_specs: Dict[str, Any] = {}

    if isinstance(oc, list):
        for item in oc:
            if isinstance(item, str):
                required_fields.append(item)
            elif isinstance(item, dict) and "name" in item:
                required_fields.append(str(item["name"]))
                field_specs[str(item["name"])] = item
    elif isinstance(oc, dict):
        # JSON Schema style
        if isinstance(oc.get("properties"), dict):
            for k, v in oc["properties"].items():
                field_specs[str(k)] = v
                required_fields.append(str(k))
            if isinstance(oc.get("required"), list):
                for r in oc["required"]:
                    if str(r) not in required_fields:
                        required_fields.append(str(r))
        elif any(k in oc for k in ("required_fields", "fields", "keys")):
            for k in ("required_fields", "fields", "keys"):
                val = oc.get(k)
                if isinstance(val, list):
                    for item in val:
                        if isinstance(item, str) and item not in required_fields:
                            required_fields.append(item)
                        elif isinstance(item, dict) and "name" in item:
                            nm = str(item["name"])
                            if nm not in required_fields:
                                required_fields.append(nm)
                            field_specs[nm] = item
                elif isinstance(val, dict):
                    for fk, fv in val.items():
                        if str(fk) not in required_fields:
                            required_fields.append(str(fk))
                        field_specs[str(fk)] = fv
        else:
            meta_skip = {"schema_version", "description", "format", "output_dir", "output_directory", "files", "type"}
            for fk, fv in oc.items():
                if fk not in meta_skip:
                    required_fields.append(str(fk))
                    field_specs[str(fk)] = fv

    return {"raw_contract": oc, "required_fields": required_fields, "field_specs": field_specs}


def build_initial_result_skeleton(
    case_id: str,
    case_obj: Dict[str, Any],
    contract_info: Dict[str, Any],
    inventory: List[Dict[str, Any]],
    env_snap: Dict[str, Any],
) -> Dict[str, Any]:
    """Create an early, honest partial result.json skeleton matching Runtime Contract & case.json."""
    skeleton: Dict[str, Any] = {
        "case_id": case_id,
        "status": "partial",
        "status_detail": {
            "code": "partial",
            "verdict": "in_progress",
            "reason": "Initial inspection and environment snapshot completed; candidate method execution and metric attribution in progress.",
        },
        "scope_boundary": {
            "evaluation_type": "organizer_synthetic_verification_trial",
            "is_original_author_run": False,
            "is_physical_experiment": False,
            "is_full_pmlb_reproduction": False,
            "statement": (
                "本验算基于题包内实际提供的候选数值方法与合成/局部试验材料完成，用于核对参数来源、代码实现与事前容差内指标表现；"
                "不代表原作者原始代码运行、真实物理实验或全量 PMLB 基准完整复现。缺失的原始仓库与全量数据集已在 missing_materials 中显式保留。"
            ),
        },
        "sources": [
            {
                "path": item["rel_path"],
                "role": item["role"],
                "sha256": item["sha256"],
                "size_bytes": item["size_bytes"],
            }
            for item in inventory
        ],
        "missing_materials": [],
        "environment_snapshot": {
            "python_version": env_snap["python_version"],
            "platform": env_snap["platform"],
            "installed_scientific_packages": env_snap["installed_scientific_packages"],
            "snapshot_file": "/app/output/env_snapshot.json",
            "environment_discrepancies": [],
        },
        "parameter_alignment": [],
        "candidate_runs": [],
        "tolerance_comparisons": [],
        "discrepancy_attributions": [],
        "reproduction_conclusion": {
            "overall_verdict": "partial",
            "preferred_candidate": None,
            "summary": "Pending candidate method execution and tolerance verification.",
        },
        "uncertainty": [
            "Initial skeleton saved prior to candidate execution per Harbor incremental deliverable guideline."
        ],
        "change_records": [
            {
                "timestamp_utc": utc_now_iso(),
                "stage": "inspect_and_init",
                "action": "Inventoried input artifacts, captured environment snapshot, and initialized partial result.json skeleton.",
            }
        ],
    }

    # Ensure every required field from case.json output_contract exists on top level
    for fld in contract_info.get("required_fields", []):
        if fld not in skeleton:
            spec = contract_info.get("field_specs", {}).get(fld)
            if isinstance(spec, dict):
                st = spec.get("type")
                if st == "array":
                    skeleton[fld] = []
                elif st == "object":
                    skeleton[fld] = {}
                elif st == "boolean":
                    skeleton[fld] = False
                else:
                    skeleton[fld] = None
            else:
                skeleton[fld] = None

    return skeleton


# ---------------------------------------------------------------------------
# Subcommand 1: inspect
# ---------------------------------------------------------------------------


def cmd_inspect(args: argparse.Namespace) -> int:
    in_dir = Path(args.input_dir)
    work_dir = Path(args.work_dir)
    out_dir = Path(args.output_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "logs").mkdir(parents=True, exist_ok=True)

    if not in_dir.exists():
        print(json.dumps({"error": f"Input directory not found: {in_dir}"}))
        return 1

    # 1. File inventory
    inventory: List[Dict[str, Any]] = []
    pdf_files: List[Path] = []
    py_files: List[Path] = []

    for p in sorted(in_dir.rglob("*")):
        if p.is_file():
            rel = p.relative_to(in_dir).as_posix()
            role = classify_file_role(p)
            inventory.append(
                {
                    "rel_path": rel,
                    "abs_path": p.as_posix(),
                    "role": role,
                    "size_bytes": p.stat().st_size,
                    "sha256": sha256_file(p),
                }
            )
            if p.suffix.lower() == ".pdf":
                pdf_files.append(p)
            elif p.suffix.lower() == ".py":
                py_files.append(p)

    # 2. Parse case.json
    case_path = in_dir / "case.json"
    case_obj: Dict[str, Any] = {}
    if case_path.exists():
        try:
            case_obj = json.loads(case_path.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            case_obj = {"_parse_error": str(exc)}

    case_id = str(case_obj.get("case_id") or case_obj.get("id") or in_dir.name or "unknown_case")
    contract_info = parse_output_contract(case_obj)

    # Detect potential domain/label metadata to remind Agent not to hallucinate from stale labels
    label_fields = {k: case_obj[k] for k in ("domain", "field", "subfield", "subject", "category", "topic") if k in case_obj}

    # 3. Environment snapshot
    env_snap = collect_env_snapshot([in_dir, work_dir])
    (out_dir / "env_snapshot.json").write_text(json.dumps(env_snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 4. Extract PDFs
    extracted_pdfs: List[Dict[str, Any]] = []
    txt_out_dir = work_dir / "extracted_texts"
    if pdf_files:
        txt_out_dir.mkdir(parents=True, exist_ok=True)
    for pdf_p in pdf_files:
        pages, method_used = extract_pdf_pages(pdf_p)
        out_txt = txt_out_dir / f"{pdf_p.stem}.pages.txt"
        out_json = txt_out_dir / f"{pdf_p.stem}.pages.json"
        formatted = []
        for pg in pages:
            formatted.append(f"=== [Page {pg['page']}] ({pdf_p.name}) ===\n{pg['text']}\n")
        out_txt.write_text("\n".join(formatted), encoding="utf-8")
        out_json.write_text(json.dumps({"source_pdf": pdf_p.as_posix(), "method": method_used, "pages": pages}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        extracted_pdfs.append(
            {
                "pdf": pdf_p.as_posix(),
                "page_count": len(pages),
                "total_chars": sum(pg["char_count"] for pg in pages),
                "method": method_used,
                "pages_txt": out_txt.as_posix(),
                "pages_json": out_json.as_posix(),
            }
        )

    # 5. AST inspection & candidate code diff
    code_analyses = [analyze_python_file(py_p) for py_p in py_files]
    code_diffs: List[Dict[str, Any]] = []
    if len(py_files) >= 2:
        # Pairwise diff for up to first 4 python scripts
        cap = py_files[:4]
        for i in range(len(cap)):
            for j in range(i + 1, len(cap)):
                a_lines = cap[i].read_text(encoding="utf-8-sig", errors="replace").splitlines()
                b_lines = cap[j].read_text(encoding="utf-8-sig", errors="replace").splitlines()
                udiff = list(
                    difflib.unified_diff(
                        a_lines,
                        b_lines,
                        fromfile=cap[i].name,
                        tofile=cap[j].name,
                        lineterm="",
                        n=2,
                    )
                )
                diff_file = work_dir / f"diff_{cap[i].stem}_vs_{cap[j].stem}.patch"
                diff_file.write_text("\n".join(udiff) + "\n", encoding="utf-8")
                code_diffs.append(
                    {
                        "file_a": cap[i].as_posix(),
                        "file_b": cap[j].as_posix(),
                        "diff_line_count": len(udiff),
                        "patch_path": diff_file.as_posix(),
                        "preview": "\n".join(udiff[:80]),
                    }
                )

    # 6. Write full inspection bundle in /app/work/inspection_report.json
    inspection = {
        "case_id": case_id,
        "inspected_at_utc": utc_now_iso(),
        "case_json": case_obj,
        "output_contract_parsed": contract_info,
        "stale_label_warning": (
            f"Detected metadata labels {label_fields}: ALWAYS base scientific claims on actual paper text and candidate code, NEVER on domain labels."
            if label_fields
            else "Always base findings strictly on actual input files and paper text."
        ),
        "inventory": inventory,
        "extracted_pdfs": extracted_pdfs,
        "python_candidates_ast": code_analyses,
        "candidate_code_diffs": code_diffs,
        "env_snapshot_path": (out_dir / "env_snapshot.json").as_posix(),
    }
    insp_path = work_dir / "inspection_report.json"
    insp_path.write_text(json.dumps(inspection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 7. Save early honest partial result.json skeleton if not already finalized
    res_path = out_dir / "result.json"
    if not res_path.exists() or args.overwrite_skeleton:
        skeleton = build_initial_result_skeleton(case_id, case_obj, contract_info, inventory, env_snap)
        res_path.write_text(json.dumps(skeleton, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = {
        "case_id": case_id,
        "total_input_files": len(inventory),
        "pdfs_extracted": len(extracted_pdfs),
        "python_scripts_analyzed": [c["name"] for c in code_analyses],
        "required_contract_fields": contract_info["required_fields"],
        "inspection_report": insp_path.as_posix(),
        "env_snapshot": (out_dir / "env_snapshot.json").as_posix(),
        "early_result_skeleton": res_path.as_posix(),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


# ---------------------------------------------------------------------------
# Subcommand 2: run-candidate
# ---------------------------------------------------------------------------


def _try_parse_metrics_from_stdout(text: str) -> Dict[str, Any]:
    """Opportunistically extract JSON object or key=value numeric metrics from stdout."""
    parsed: Dict[str, Any] = {}
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    # Check if whole stdout or last line is JSON
    for candidate_str in ([text.strip()] + list(reversed(lines[-5:]))):
        if candidate_str.startswith("{") and candidate_str.endswith("}"):
            try:
                obj = json.loads(candidate_str)
                if isinstance(obj, dict):
                    return obj
            except Exception:
                pass
    # Fallback: parse key = number or key: number lines
    kv_pat = re.compile(r"^([A-Za-z0-9_./\- ()]+?)\s*[:=]\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*$")
    for ln in lines:
        m = kv_pat.match(ln)
        if m:
            key = m.group(1).strip()
            try:
                parsed[key] = float(m.group(2))
            except ValueError:
                pass
    return parsed


def cmd_run_candidate(args: argparse.Namespace) -> int:
    cid = re.sub(r"[^A-Za-z0-9_.\-]", "_", args.id)
    cwd = Path(args.cwd)
    log_dir = Path(args.log_dir)
    cwd.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env.setdefault("PYTHONHASHSEED", str(args.seed))
    env.setdefault("OMP_NUM_THREADS", "1")
    env.setdefault("OPENBLAS_NUM_THREADS", "1")
    env.setdefault("MKL_NUM_THREADS", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")

    started_utc = utc_now_iso()
    t0 = time.monotonic()
    timed_out = False
    exit_code: Optional[int] = None
    stdout_text = ""
    stderr_text = ""

    try:
        proc = subprocess.run(
            args.cmd,
            shell=True,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=args.timeout,
        )
        exit_code = proc.returncode
        stdout_text = proc.stdout or ""
        stderr_text = proc.stderr or ""
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        exit_code = -1
        stdout_text = (exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or ""))
        stderr_text = (exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")) + f"\n[TIMEOUT after {args.timeout}s]"

    runtime_s = round(time.monotonic() - t0, 4)
    finished_utc = utc_now_iso()

    stdout_path = log_dir / f"{cid}.stdout.log"
    stderr_path = log_dir / f"{cid}.stderr.log"
    stdout_path.write_text(stdout_text, encoding="utf-8")
    stderr_path.write_text(stderr_text, encoding="utf-8")

    auto_metrics = _try_parse_metrics_from_stdout(stdout_text)

    record = {
        "candidate_id": args.id,
        "command": args.cmd,
        "cwd": cwd.as_posix(),
        "env_overrides": {
            "PYTHONHASHSEED": env["PYTHONHASHSEED"],
            "OMP_NUM_THREADS": env["OMP_NUM_THREADS"],
        },
        "started_at_utc": started_utc,
        "finished_at_utc": finished_utc,
        "runtime_s": runtime_s,
        "timed_out": timed_out,
        "exit_code": exit_code,
        "status": "timeout" if timed_out else ("succeeded" if exit_code == 0 else "failed"),
        "stdout_log": stdout_path.as_posix(),
        "stdout_sha256": sha256_file(stdout_path),
        "stderr_log": stderr_path.as_posix(),
        "stderr_sha256": sha256_file(stderr_path),
        "stdout_preview": stdout_text[:2000],
        "stderr_preview": stderr_text[:1000],
        "auto_parsed_metrics": auto_metrics,
    }
    rec_path = log_dir / f"{cid}.run.json"
    rec_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False, indent=2))
    return 0 if exit_code == 0 else 1


# ---------------------------------------------------------------------------
# Subcommand 3: compare-metrics
# ---------------------------------------------------------------------------


def evaluate_single_comparison(item: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate one metric comparison item:
      {
        "metric_name": "...",
        "candidate_id": "candidate_a",
        "target_value": 0.864,          # null if no target / unverified
        "measured_value": 0.891,        # null if crashed / missing
        "tolerance_type": "abs" | "rel" | "bounds" | "upper_bound",
        "tolerance_value": 0.015,       # or [low, high] for bounds
        "tolerance_source": "case.json#tolerances.r2 (Page 4 Table 1)"
      }
    """
    mname = str(item.get("metric_name", "unnamed_metric"))
    cid = str(item.get("candidate_id", "unknown_candidate"))
    target = item.get("target_value")
    measured = item.get("measured_value")
    ttype = str(item.get("tolerance_type", "abs")).lower()
    tval = item.get("tolerance_value")
    tsrc = str(item.get("tolerance_source", "unspecified"))

    out: Dict[str, Any] = {
        "metric_name": mname,
        "candidate_id": cid,
        "target_value": target,
        "measured_value": measured,
        "tolerance_type": ttype,
        "tolerance_value": tval,
        "tolerance_source": tsrc,
        "signed_diff": None,
        "abs_diff": None,
        "rel_diff": None,
        "tolerance_margin_ratio": None,
        "within_tolerance": None,
        "comparison_status": "evaluated",
    }

    if measured is None or not isinstance(measured, (int, float)) or not math.isfinite(float(measured)):
        out["comparison_status"] = "missing_measured_value"
        return out

    m_f = float(measured)

    if ttype == "upper_bound":
        if tval is None or not isinstance(tval, (int, float)):
            out["comparison_status"] = "missing_tolerance_bound"
            return out
        ub = float(tval)
        out["within_tolerance"] = m_f <= ub + 1e-15
        out["tolerance_margin_ratio"] = round(m_f / max(abs(ub), 1e-30), 6) if ub > 0 else None
        if isinstance(target, (int, float)) and math.isfinite(float(target)):
            t_f = float(target)
            out["signed_diff"] = round(m_f - t_f, 12)
            out["abs_diff"] = round(abs(m_f - t_f), 12)
        return out

    if ttype == "bounds":
        if isinstance(tval, (list, tuple)) and len(tval) == 2 and all(isinstance(x, (int, float)) for x in tval):
            lo, hi = float(tval[0]), float(tval[1])
            out["within_tolerance"] = (lo - 1e-15) <= m_f <= (hi + 1e-15)
            if isinstance(target, (int, float)) and math.isfinite(float(target)):
                t_f = float(target)
                out["signed_diff"] = round(m_f - t_f, 12)
                out["abs_diff"] = round(abs(m_f - t_f), 12)
            return out
        out["comparison_status"] = "invalid_bounds_tolerance"
        return out

    if target is None or not isinstance(target, (int, float)) or not math.isfinite(float(target)):
        out["comparison_status"] = "unverifiable_missing_target"
        return out

    t_f = float(target)
    sdiff = m_f - t_f
    adiff = abs(sdiff)
    rdiff = adiff / max(abs(t_f), 1e-15)

    out["signed_diff"] = round(sdiff, 12)
    out["abs_diff"] = round(adiff, 12)
    out["rel_diff"] = round(rdiff, 12)

    if tval is None or not isinstance(tval, (int, float)) or not math.isfinite(float(tval)):
        out["comparison_status"] = "missing_pre_agreed_tolerance"
        return out

    tol_f = float(tval)
    if ttype in ("rel", "relative"):
        out["within_tolerance"] = rdiff <= tol_f + 1e-15
        out["tolerance_margin_ratio"] = round(rdiff / max(tol_f, 1e-30), 6)
    else:  # abs
        out["within_tolerance"] = adiff <= tol_f + 1e-15
        out["tolerance_margin_ratio"] = round(adiff / max(tol_f, 1e-30), 6)

    return out


def cmd_compare_metrics(args: argparse.Namespace) -> int:
    spec_p = Path(args.spec)
    raw = json.loads(spec_p.read_text(encoding="utf-8-sig"))
    items = raw if isinstance(raw, list) else raw.get("comparisons", [])

    evaluated = [evaluate_single_comparison(it) for it in items]
    summary = {
        "total_comparisons": len(evaluated),
        "within_tolerance_count": sum(1 for e in evaluated if e["within_tolerance"] is True),
        "outside_tolerance_count": sum(1 for e in evaluated if e["within_tolerance"] is False),
        "unverifiable_count": sum(1 for e in evaluated if e["within_tolerance"] is None),
        "comparisons": evaluated,
    }

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.csv_out:
        csv_p = Path(args.csv_out)
        csv_p.parent.mkdir(parents=True, exist_ok=True)
        cols = [
            "metric_name",
            "candidate_id",
            "target_value",
            "measured_value",
            "signed_diff",
            "abs_diff",
            "rel_diff",
            "tolerance_type",
            "tolerance_value",
            "tolerance_margin_ratio",
            "within_tolerance",
            "comparison_status",
            "tolerance_source",
        ]
        with csv_p.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            for row in evaluated:
                w.writerow({c: row.get(c) for c in cols})

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


# ---------------------------------------------------------------------------
# Subcommand 4: render-report
# ---------------------------------------------------------------------------


def cmd_render_report(args: argparse.Namespace) -> int:
    res_p = Path(args.result)
    res = json.loads(res_p.read_text(encoding="utf-8-sig"))

    cid = res.get("case_id", "unknown")
    st = res.get("status", "unknown")
    sb = res.get("scope_boundary") or {}
    rc = res.get("reproduction_conclusion") or {}

    lines: List[str] = [
        f"# 论文数值方法运行与差异归因验算报告 — `{cid}`\n",
        f"- **运行状态 (`status`)**：`{st}`",
        f"- **总体复现分级 (`overall_verdict`)**：`{rc.get('overall_verdict', st)}`",
        f"- **推荐/更优候选方法**：`{rc.get('preferred_candidate', 'N/A')}`",
        f"- **结论摘要**：{rc.get('summary', '')}\n",
        "## 1. 试验性质与不越界声明（Scope & Non-Overclaim Boundary）\n",
        f"> {sb.get('statement', '本试验为包内候选方法合成/局部验算，不等同于原作者代码运行、物理实验或全量 PMLB 基准复现。')}\n",
    ]

    missing = res.get("missing_materials") or []
    if missing:
        lines.append("### 显式保留的缺失原始材料 / 仓库\n")
        for m in missing:
            if isinstance(m, dict):
                lines.append(f"- **`{m.get('item', 'missing_item')}`**（状态：`{m.get('status', 'missing')}`）：{m.get('impact', '')}")
            else:
                lines.append(f"- {m}")
        lines.append("")

    env = res.get("environment_snapshot") or {}
    lines.extend(
        [
            "## 2. 实际运行环境快照与差异核对\n",
            f"- **Python**：`{env.get('python_version')}` | **平台**：`{env.get('platform')}`",
            f"- **核心科学计算包**：`{json.dumps(env.get('installed_scientific_packages', {}), ensure_ascii=False)}`",
            f"- **完整快照文件**：`{env.get('snapshot_file', '/app/output/env_snapshot.json')}`\n",
        ]
    )
    for ed in env.get("environment_discrepancies") or []:
        lines.append(f"- 环境差异：{ed}")
    lines.append("")

    params = res.get("parameter_alignment") or []
    if params:
        lines.extend(
            [
                "## 3. 参数来源三分法与双候选代码对齐表\n",
                "| 参数 / 机制 | 论文设定与出处 | 来源分类 | Candidate A 实现与定位 | Candidate B 实现与定位 | 一致性判定 |",
                "|---|---|---|---|---|---|",
            ]
        )
        for p in params:
            if isinstance(p, dict):
                lines.append(
                    f"| `{p.get('parameter')}` | {p.get('paper_value')} ({p.get('paper_locator', 'N/A')}) "
                    f"| `{p.get('provenance_class')}` | `{p.get('candidate_a_value')}` ({p.get('candidate_a_locator', '')}) "
                    f"| `{p.get('candidate_b_value')}` ({p.get('candidate_b_locator', '')}) | {p.get('alignment_verdict')} |"
                )
        lines.append("")

    runs = res.get("candidate_runs") or []
    if runs:
        lines.extend(
            [
                "## 4. 两份候选数值方法实跑记录\n",
                "| 候选 ID | 执行命令 | 退出码 | 耗时 (s) | 日志路径 | 实测核心指标 |",
                "|---|---|---:|---:|---|---|",
            ]
        )
        for r in runs:
            if isinstance(r, dict):
                lines.append(
                    f"| `{r.get('candidate_id')}` | `{r.get('command')}` | `{r.get('exit_code')}` "
                    f"| `{r.get('runtime_s')}` | `{r.get('stdout_log')}` | `{json.dumps(r.get('metrics', r.get('auto_parsed_metrics', {})), ensure_ascii=False)}` |"
                )
        lines.append("")

    tols = res.get("tolerance_comparisons") or []
    if tols:
        lines.extend(
            [
                "## 5. 事前容差指标对比表\n",
                "| 指标 | 候选方法 | 参考/目标值 | 实测值 | 绝对偏差 | 相对偏差 | 事前容差及来源 | 是否在容差内 |",
                "|---|---|---:|---:|---:|---:|---|---|",
            ]
        )
        for t in tols:
            if isinstance(t, dict):
                 lines.append(
                    f"| `{t.get('metric_name')}` | `{t.get('candidate_id')}` | `{t.get('target_value')}` "
                    f"| `{t.get('measured_value')}` | `{t.get('abs_diff')}` | `{t.get('rel_diff')}` "
                    f"| `{t.get('tolerance_type')}={t.get('tolerance_value')}` ({t.get('tolerance_source')}) | **`{t.get('within_tolerance')}`** |"
                )
        lines.append("")

    attrs = res.get("discrepancy_attributions") or []
    if attrs:
        lines.extend(
            [
                "## 6. 差异归因（区分可解释偏差 vs 证据不足项）\n",
                "| 现象 / 偏差项 | 归因类别 | 可解释性状态 | 证据链（论文定位 + 代码定位 + 实测证据） | 修正或复核建议 |",
                "|---|---|---|---|---|",
            ]
        )
        for a in attrs:
            if isinstance(a, dict):
                lines.append(
                    f"| {a.get('phenomenon')} | `{a.get('category')}` | **`{a.get('evidence_status')}`** "
                    f"| {a.get('evidence')} | {a.get('recommendation', '')} |"
                )
        lines.append("")

    uncs = res.get("uncertainty") or []
    if uncs:
        lines.append("## 7. 不确定性与未决边界\n")
        for u in uncs:
            lines.append(f"- {u}")
        lines.append("")

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"rendered_report": out_p.as_posix(), "bytes": out_p.stat().st_size}))
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Numerical Method Reproduction & Attribution Toolkit")
    sub = parser.add_subparsers(dest="subcmd", required=True)

    p_ins = sub.add_parser("inspect", help="Inspect /input, extract PDFs & Python ASTs, snapshot env, init partial result.json")
    p_ins.add_argument("--input-dir", default="/input")
    p_ins.add_argument("--work-dir", default="/app/work")
    p_ins.add_argument("--output-dir", default="/app/output")
    p_ins.add_argument("--overwrite-skeleton", action="store_true")
    p_ins.set_defaults(func=cmd_inspect)

    p_run = sub.add_parser("run-candidate", help="Deterministically execute a candidate method and capture logs/metrics")
    p_run.add_argument("--id", required=True, help="Candidate identifier, e.g. candidate_a")
    p_run.add_argument("--cmd", required=True, help="Shell command to execute")
    p_run.add_argument("--cwd", default="/app/work")
    p_run.add_argument("--log-dir", default="/app/output/logs")
    p_run.add_argument("--seed", type=int, default=42)
    p_run.add_argument("--timeout", type=int, default=180)
    p_run.set_defaults(func=cmd_run_candidate)

    p_cmp = sub.add_parser("compare-metrics", help="Compare measured metrics against pre-agreed tolerances")
    p_cmp.add_argument("--spec", required=True, help="Path to JSON comparison spec")
    p_cmp.add_argument("--out", required=True, help="Output JSON path")
    p_cmp.add_argument("--csv", dest="csv_out", default=None, help="Optional CSV output path")
    p_cmp.set_defaults(func=cmd_compare_metrics)

    p_rep = sub.add_parser("render-report", help="Render synchronized Markdown report from result.json")
    p_rep.add_argument("--result", required=True)
    p_rep.add_argument("--out", required=True)
    p_rep.set_defaults(func=cmd_render_report)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
