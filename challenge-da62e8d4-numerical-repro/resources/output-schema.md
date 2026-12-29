# 输出契约与自适应字段规范（`resources/output-schema.md`）

## 1. 自适应契约对齐原则（最高优先级）

在 Harbor 运行环境中，`/input/case.json` 可能定义特定名称或结构的 `output_contract`（字段列表、JSON Schema `properties` 或描述字典）。生成 `/app/output/result.json` 时必须同时满足：

1. **原样满足 `/input/case.json` 的全部 `output_contract` 字段名、数据类型与允许枚举值**（`repro_kit.py inspect` 会自动将这些键初始化到 `/app/output/result.json` 顶层，并在 `inspection_report.json` 的 `output_contract_parsed` 中列出）；
2. **完整保留 Harbor 运行时契约要求的四大基础字段**（`case_id`、`status`、`sources`、`uncertainty`、`change_records`）以及本 Skill 的结构化验算证据表，使自动化校验与评审复核均能无歧义回查每一条结论。

## 2. `/app/output/result.json` 标准结构模板

```json
{
  "case_id": "从 /input/case.json 读取的真实 case_id",
  "status": "completed | partial | insufficient_evidence | failed",
  "status_detail": {
    "code": "partial",
    "verdict": "synthetic_trial_verified_full_repro_partial",
    "reason": "候选方法 B 在包内合成试验上与论文方程及事前容差一致；因全量 PMLB 数据集与原作者仓库未随包提供，完整原论文复现标为 partial。"
  },
  "scope_boundary": {
    "evaluation_type": "organizer_synthetic_verification_trial",
    "is_original_author_run": false,
    "is_physical_experiment": false,
    "is_full_pmlb_reproduction": false,
    "statement": "本结果基于题包内两份候选数值方法与合成试验数据验算得出，用于核对参数来源、代码实现与事前容差表现，不等同于原作者代码运行、物理实验或全量 PMLB 基准复现。"
  },
  "sources": [
    {
      "path": "materials/paper.pdf",
      "role": "paper_pdf",
      "sha256": "<64位hex>",
      "size_bytes": 123456
    }
  ],
  "missing_materials": [
    {
      "item": "原作者官方 GitHub 仓库及 commit 快照",
      "declared_in": "paper.pdf Page 2 Section 2 / Data & Code Availability",
      "status": "missing_in_offline_package",
      "impact": "无法直接比对原作者未公开辅助预处理脚本，仅能核验包内两份候选实现。"
    }
  ],
  "environment_snapshot": {
    "python_version": "3.12.x",
    "platform": "Linux-...",
    "installed_scientific_packages": {"numpy": "...", "scipy": "...", "scikit-learn": "..."},
    "snapshot_file": "/app/output/env_snapshot.json",
    "environment_discrepancies": [
      "论文声明 Python 3.9 + scikit-learn 1.1（Page 5 Sec 4.1），当前容器实际为 Python 3.12 + scikit-learn 1.5；经复算对闭式岭回归数值影响 < 1e-12。"
    ]
  },
  "parameter_alignment": [
    {
      "parameter": "l2_regularization_lambda",
      "paper_value": "0.05",
      "paper_locator": "paper.pdf Page 4, Section 3.1, Eq. (4)",
      "provenance_class": "paper_explicit",
      "candidate_a_value": "1.0 (library default)",
      "candidate_a_locator": "candidate_a.py:L24",
      "candidate_b_value": "0.05",
      "candidate_b_locator": "candidate_b.py:L27",
      "alignment_verdict": "Candidate B matches paper; Candidate A silently falls back to library default 1.0."
    }
  ],
  "candidate_runs": [
    {
      "candidate_id": "candidate_a",
      "command": "python3 /input/candidate_a.py --data /input/synthetic_trial.csv",
      "cwd": "/app/work",
      "exit_code": 0,
      "runtime_s": 0.412,
      "stdout_log": "/app/output/logs/candidate_a.stdout.log",
      "stdout_sha256": "<64位hex>",
      "stderr_log": "/app/output/logs/candidate_a.stderr.log",
      "metrics": {"cv_r2_mean": 0.8912}
    },
    {
      "candidate_id": "candidate_b",
      "command": "python3 /input/candidate_b.py --data /input/synthetic_trial.csv",
      "cwd": "/app/work",
      "exit_code": 0,
      "runtime_s": 0.438,
      "stdout_log": "/app/output/logs/candidate_b.stdout.log",
      "stdout_sha256": "<64位hex>",
      "stderr_log": "/app/output/logs/candidate_b.stderr.log",
      "metrics": {"cv_r2_mean": 0.8594}
    }
  ],
  "tolerance_comparisons": [
    {
      "metric_name": "cv_r2_mean",
      "candidate_id": "candidate_a",
      "target_value": 0.864,
      "measured_value": 0.8912,
      "signed_diff": 0.0272,
      "abs_diff": 0.0272,
      "rel_diff": 0.031481,
      "tolerance_type": "abs",
      "tolerance_value": 0.015,
      "tolerance_margin_ratio": 1.8133,
      "within_tolerance": false,
      "comparison_status": "evaluated",
      "tolerance_source": "case.json#tolerances.cv_r2_mean"
    }
  ],
  "discrepancy_attributions": [
    {
      "phenomenon": "Candidate A 的 cv_r2_mean (0.8912) 超出目标值 0.864 的事前容差 ±0.015（偏差 +0.0272）",
      "category": "data_leakage_and_parameter_mismatch",
      "evidence_status": "explainable_confirmed",
      "evidence": "论文 Page 4 Sec 3.1 要求折内样本标准差归一化且 lambda=0.05；candidate_a.py:L18 在 KFold 切分前对全表做均值方差缩放造成测试折信息泄漏，且 L24 使用默认 alpha=1.0。单变量消融修复泄漏后 R2 回落至 0.841，再将 alpha 改为 0.05 后得 0.8594（与 Candidate B 完全一致）。",
      "recommendation": "采用 Candidate B 的折内无泄漏归一化与显式 lambda=0.05。"
    }
  ],
  "reproduction_conclusion": {
    "overall_verdict": "partial",
    "preferred_candidate": "candidate_b",
    "summary": "在包内合成试验上，Candidate B 参数、方程与实测指标（|diff|=0.0046 <= 0.015）均通过验算；Candidate A 因全表预归一化泄漏与默认正则参数偏离原论文。因缺少全量 PMLB 数据集与原作者原始仓库，原论文全量结论维持 partial 边界。"
  },
  "uncertainty": [
    "全量 120 个 PMLB 数据集未随离线题包分发，当前仅验证了合成试验子集上的算法与数值行为。"
  ],
  "change_records": [
    {
      "timestamp_utc": "2026-12-29T00:00:00Z",
      "stage": "inspect_and_init",
      "action": "生成输入文件 SHA-256 清单、环境快照及初始 partial result.json。"
    },
    {
      "timestamp_utc": "2026-12-29T00:02:00Z",
      "stage": "execute_and_finalize",
      "action": "完成双候选方法实跑、事前容差对比、单变量归因验证与十项门控自检。"
    }
  ]
}
```

## 3. 配套落盘文件清单（`/app/output/`）

1. `/app/output/result.json`：机器可读主契约结果（必交）。
2. `/app/output/reproduction_report.md`：由 `repro_kit.py render-report` 同步生成的可独立审阅 Markdown 复现与归因报告。
3. `/app/output/env_snapshot.json`：完整运行环境与预装科学工具快照。
4. `/app/output/metric_comparison.csv`（及 `.json`）：精确到双精度的事前容差对比表。
5. `/app/output/logs/<candidate_id>.stdout.log` / `.stderr.log` / `.run.json`：带 SHA-256 的原始运行日志。
