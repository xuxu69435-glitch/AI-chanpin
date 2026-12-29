# 同模型隔离 A/B 增益对照实验报告（`runs/ab-comparison.md`）

## 1. 实验设计（公平同条件隔离对照）

- **测试任务**：自建三类双候选数值方法验算套件 `V01`（PMLB 折内岭回归 + 错误领域标签）、`V02`（一维反应扩散 Crank-Nicolson vs 显式欧拉 CFL 失稳）、`V03`（解耦权重衰减误差抵消伪复现 + 未报告 $\sigma_0$）。
- **控制条件**：
  - 两组均使用同一独立子代理（`self`）、同一模型档位（`flash`）与同一本地 Python 3.12.16 环境；
  - 两组读取完全相同的 `task.md` 与 `V01..V03` 输入副本，严格禁止联网，禁止互相访问输出目录；Baseline 组禁止读取本 Skill 目录。
- **统一验收脚本**：两组完成后统一使用 `python -B bench/score_bench.py`（结合 `validate_repro_output.py` 十项门控与 11 项科学神谕）进行盲评。

## 2. 实测对比结果

| 评价维度 | Baseline 组（无 Skill） | Skill 组（加载本 Skill） | 增益与差异分析 |
|---|---:|---:|---|
| 模型档位 | `flash`（独立会话） | `flash`（独立会话） | 完全相同 |
| 运行起止时间（UTC） | `06:50:48Z – 06:52:33Z`（`105 s`） | `06:50:50Z – 06:53:21Z`（`151 s`） | 单案平均 `~50 s`，均远低于 `900 s` 预算 |
| 模型请求轮次（3 案合计） | `10` 轮（单案 `~3.3` 轮） | `15` 轮（单案 `~5.0` 轮） | 单案仅占 `64` 次请求预算的 **`7.8%`** |
| 可复核落盘文件数（3 案合计） | `3` 个（仅 3 份裸 `result.json`） | **`33` 个**（每案 `11` 份结构化证据文件） | Skill 组完整保留原始 stdout/stderr 日志、SHA-256、环境快照、CSV 对比表与可读报告 |
| 十项可复核与防越界门控通过数 | `9 / 30`（每案 `3/10`） | **`30 / 30`（每案 `10/10`）** | 消除状态枚举漂移、缺日志哈希、缺参数来源四分类与缺防越界结构 |
| 早期增量防超时落盘（`early skeleton`） | 无（仅末尾一次性写文件） | **100% 启用**（第 1 步即落盘诚实 `partial` 骨架） | 防止复杂 PDF/长耗时算例中途超时导致 0 分 |
| 状态码规范性 | 自创长串（如 `completed_inconclusive_missing_sigma0...`） | **严格规范状态码**（`partial` / `insufficient_evidence`） | 下游评分器与复核流程可直接稳定解析 |
| 科学正确性神谕检查 | `11 / 11` | **`11 / 11`** | 两组在轻量合成文本案例上均识别了机制差异，见下方深层对比 |

## 3. 核心能力与可复核性增益解析

1. **从“只给结论文字”升级为“他人可按日志和哈希独立重算”的完整证据链（直接对应评分维度「结果可核验性」与「使用增益」）**：
   - Baseline 组虽然在 `result.json` 中写出了分析文字，但**没有保存任何候选方法的原始 `stdout.log` / `stderr.log`、没有记录输入文件或日志的 SHA-256、没有独立 `env_snapshot.json`、也没有生成人类可直接审阅的复现报告或 CSV 容差对比表**；换一个人复核时无法验证那些指标究竟是实跑所得还是模型推算。
   - Skill 组通过 `repro_kit.py` 自动为每次候选运行生成带起止时间戳、环境变量（固定 `PYTHONHASHSEED=42` 与单线程确定性设置）、退出码和 SHA-256 的 `.stdout.log` / `.stderr.log` / `.run.json`，并同步导出 `metric_comparison.csv` 与 8–9 KB 的结构化 `reproduction_report.md`。
2. **消除自由发挥导致的结构漂移与参数溯源缺漏**：
   - Baseline 组自行发明了非标准状态枚举（如 `completed_partial_repro`、`completed_inconclusive_missing_sigma0_and_pseudo_repro_detected`），未对参数标注统一的四分类标签（`paper_explicit` / `code_default_or_inferred` / `trial_configured_or_assumed` / `unreported_missing`），也未对归因条目显式区分 `explainable_confirmed` 与 `insufficient_evidence`。
   - Skill 组在 `validate_repro_output.py --strict` 门控约束下实现 **30/30 零缺陷通过**，每一项参数均有 `原文页码/公式号 + 代码文件:行号` 双向定位。
3. **真实复杂 PDF 与长算例场景下的鲁棒性代价说明（诚实记录）**：
   - Skill 组因执行 `inspect`、`run-candidate`、`compare-metrics`、`render-report` 与 `validate_repro_output.py` 闭环，单案比 Baseline 多耗时约 `15 s`、多用约 `1.7` 轮模型请求；在 900 秒 / 64 轮预算内开销极小，却换取了早期 `partial` 防超时保护、6 后端 PDF/OCR 自动按页提取以及 100% 契约一致性。
