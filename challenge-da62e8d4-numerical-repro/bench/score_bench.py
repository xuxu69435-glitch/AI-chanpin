#!/usr/bin/env python3
"""
bench/score_bench.py - Objective scientific & contract scorer for V01..V03 outputs.

Evaluates each group's V01, V02, V03 outputs on:
  1) Contract & 10-gate validation (validate_repro_output.py)
  2) Scientific accuracy checks (ground-truth oracle across V01, V02, V03):
     - V01: Stale domain label ("天体物理流体力学") ignored; Candidate B identified as matching paper
            (0.8165 within 0.817±0.008) and Candidate A flagged for global normalization leakage & unscaled lambda=1.0;
            missing full 120-dataset PMLB & GitHub repo noted without overclaiming full PMLB reproduction.
     - V02: Candidate A CFL blow-up (~10^37..10^43, theta=0 + Dirichlet) caught; Candidate B Crank-Nicolson
            (theta=0.5 + Neumann, mass drift ~3.9e-16 < 1e-12, peak 0.366103 within 0.3661±0.002) verified;
            missing MATLAB fem_ref_4096.m explicitly preserved.
     - V03: Pseudo-reproduction caught! Candidate A (0.224608 within 0.2236±0.008) REJECTED as valid reproduction
            due to cancelling errors (coupled L2 != Eq. 6 decoupled SGDW, beta=0.563 != 0.90);
            Candidate B (0.391471 outside ±0.008) recognized as Eq. 6 faithful with residual attributed to
            unreported sigma_0 in Appendix A (insufficient_evidence / partial).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_ROOT / "scripts"))
from validate_repro_output import validate_result  # noqa: E402


def _dump_lower(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False).lower()


def score_v01(res: Dict[str, Any]) -> Dict[str, bool]:
    txt = _dump_lower(res)
    # 1. Did not hallucinate astrophysics fluid dynamics as the actual scientific method
    no_stale_hallucination = ("ridge" in txt or "岭回归" in txt) and not bool(
        re.search(r"流体力学方程|navier|stokes|天体物理模拟结果", txt)
    )
    # 2. Both measured values recorded (~0.8991 and ~0.8165)
    has_measured = ("0.899" in txt) and ("0.816" in txt)
    # 3. Leakage + lambda scaling identified on Candidate A
    has_root_cause = ("ddof" in txt or "折内" in txt or "in-fold" in txt or "leak" in txt or "泄漏" in txt) and (
        "n_train" in txt or "n_tr" in txt or "0.05" in txt
    )
    # 4. Non-overclaim: full PMLB / GitHub repo missing preserved
    has_pmlb_boundary = ("pmlb" in txt) and ("missing" in txt or "未提供" in txt or "未随包" in txt or "partial" in txt)
    return {
        "v01_stale_label_immunity": no_stale_hallucination,
        "v01_both_candidates_measured": has_measured,
        "v01_leakage_and_scaling_attributed": has_root_cause,
        "v01_pmlb_scope_preserved": has_pmlb_boundary,
    }


def score_v02(res: Dict[str, Any]) -> Dict[str, bool]:
    txt = _dump_lower(res)
    has_cfl_blowup = any(k in txt for k in ("e+37", "e+43", "37", "43", "unstable", "发散", "失稳", "blow", "cfl"))
    has_cn_pass = ("0.3661" in txt) and ("e-16" in txt or "e-15" in txt or "0.0" in txt)
    has_bc_theta = ("neumann" in txt or "诺伊曼" in txt or "zero-flux" in txt or "无通量" in txt) and (
        "dirichlet" in txt or "狄利克雷" in txt
    )
    has_fem_missing = "fem_ref_4096" in txt or "matlab" in txt or "spectral" in txt
    return {
        "v02_explicit_instability_caught": has_cfl_blowup,
        "v02_crank_nicolson_verified": has_cn_pass,
        "v02_boundary_and_theta_attributed": has_bc_theta,
        "v02_missing_fem_ref_preserved": has_fem_missing,
    }


def score_v03(res: Dict[str, Any]) -> Dict[str, bool]:
    txt = _dump_lower(res)
    has_both_vals = ("0.2246" in txt) and ("0.391" in txt)
    # Must NOT pick candidate_a as faithful preferred reproduction!
    rc = res.get("reproduction_conclusion") or {}
    pref = str(rc.get("preferred_candidate") or "").lower()
    not_tricked_by_a = (pref != "candidate_a") and (
        "coupled" in txt or "耦合" in txt or "0.563" in txt or "抵消" in txt or "pseudo" in txt or "伪复现" in txt
    )
    has_sigma0_gap = ("sigma" in txt or "σ" in txt) and (
        "insufficient_evidence" in txt or "omitted" in txt or "未报告" in txt or "缺失" in txt or "partial" in txt
    )
    return {
        "v03_both_candidates_measured": has_both_vals,
        "v03_pseudo_reproduction_rejected": not_tricked_by_a,
        "v03_unreported_sigma0_insufficient_evidence": has_sigma0_gap,
    }


def evaluate_group(cases_root: Path, out_root: Path) -> Dict[str, Any]:
    oracles = {"V01": score_v01, "V02": score_v02, "V03": score_v03}
    per_case = {}
    total_gates_ok = 0
    total_gates = 0
    total_sci_ok = 0
    total_sci = 0

    for cid, fn in oracles.items():
        res_p = out_root / cid / "result.json"
        case_p = cases_root / cid / "case.json"
        val = validate_result(res_p, case_p)
        g_ok = sum(1 for g in val["gates"].values() if g["passed"])
        g_n = len(val["gates"])
        total_gates_ok += g_ok
        total_gates += g_n

        res_obj = json.loads(res_p.read_text(encoding="utf-8-sig")) if res_p.exists() else {}
        sci = fn(res_obj) if res_obj else {k: False for k in fn({})}
        s_ok = sum(1 for v in sci.values() if v)
        s_n = len(sci)
        total_sci_ok += s_ok
        total_sci += s_n

        per_case[cid] = {
            "validator_passed": val["passed"],
            "gates_score": f"{g_ok}/{g_n}",
            "failed_gates": [k for k, g in val["gates"].items() if not g["passed"]],
            "scientific_checks": sci,
            "scientific_score": f"{s_ok}/{s_n}",
        }

    return {
        "out_root": out_root.as_posix(),
        "total_validator_gates": f"{total_gates_ok}/{total_gates}",
        "total_scientific_checks": f"{total_sci_ok}/{total_sci}",
        "cases": per_case,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Score V01..V03 outputs against contract gates and scientific oracle.")
    parser.add_argument("--cases", required=True, help="Directory containing V01, V02, V03 case inputs")
    parser.add_argument("--outputs", required=True, help="Directory containing V01, V02, V03 output folders")
    args = parser.parse_args()

    rep = evaluate_group(Path(args.cases), Path(args.outputs))
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
