---
name: numerical-method-repro-auditor
description: >
  Run, verify, and audit numerical methods from research papers against actual paper sources,
  runtime environments, and pre-agreed tolerances. Trigger whenever asked to reproduce or
  validate paper numerical methods, compare two candidate implementations, align paper/appendix/code
  parameters, check pre-agreed metric tolerances, or attribute reproduction discrepancies without
  overclaiming beyond synthetic trials.
---

# 论文数值方法的运行与验算 Skill (`numerical-method-repro-auditor`)

本 Skill 面向“**参数 / 代码 / 指标验算与差异归因**”场景，提供确定性工具链 `scripts/repro_kit.py` 与十项门控校验器 `scripts/validate_repro_output.py`，指导 Agent 在固定预算（64 次请求 / 900 秒）内闭环完成：**找得齐（材料与缺失登记）→ 跑得对（环境快照与双候选实跑）→ 对得上（事前容差精确验算）→ 讲得清（证据绑定归因与不越界分级结论）**。

## 1. 四条核心铁律（决定评分上限）

1. **以实际输入文件与原论文为唯一事实依据**：绝不依据错误的领域标签补造数据或概念；PDF 必须实际提取并核对页码、章节、公式与表格定位。
2. **数字接近 ≠ 复现成功**：若候选方法使用了错误的仓库默认参数、耦合公式或数据泄漏，即便因误差抵消导致指标落在容差内，也必须判定为**参数/实现不一致（伪复现）**，绝不能仅凭数值接近宣告复现成功。
3. **严格区分合成验算与原作者完整复现（防越界防火墙）**：题包内的组织方合成试验仅用于候选数值方法的比较与验算，**绝不能当成原作者原始代码运行、真实物理实验或全量 PMLB 基准复现**；缺失的原始数据集、原作者仓库或未报告超参必须显式保留在 `missing_materials` 与 `uncertainty` 中。
4. **可解释偏差 vs 证据不足二分归因**：凡归因于参数、公式离散、归一化、随机种子或环境精度的偏差，必须同时给出**论文定位 + 代码行号 + 实测日志**；凡现有材料缺少判断依据的残差，必须诚实标记为 `insufficient_evidence`，严禁臆测补齐。

---

## 2. 7 步标准执行工作流（建议 8–14 次工具调用内完成）

默认 Skill 挂载路径为 `/skills/weekly-skill`（本地自测时替换为当前 Skill 根目录 `<skill>`）。所有临时文件写入 `/app/work`，正式交付产物写入 `/app/output`。

### 第 1 步：一键探查、环境快照、PDF/AST 提取与早期骨架落盘
首先执行 `inspect` 子命令（自动完成 `/input` 全文件 SHA-256 清点、`case.json` 契约解析、容器科学包版本快照、PDF 按页提取 `[Page N]`、候选 `.py` 脚本 AST 参数提取与代码 `diff`，并立即在 `/app/output/result.json` 保存诚实的 `partial` 初始骨架，防止超时丢分）：

```bash
python3 /skills/weekly-skill/scripts/repro_kit.py inspect \
  --input-dir /input \
  --work-dir /app/work \
  --output-dir /app/output
```

随后读取 `/input/case.json`、`task.md` 以及 `/app/work/inspection_report.json`。

### 第 2 步：核对原论文与材料清单（找得齐）
1. 阅读 `/app/work/extracted_texts/*.pages.txt`（或题包内的论文 XML/Markdown/文本）及 `environment/resources.yaml`（如有）。
2. 建立**材料与缺失账本**：
   - 已提供材料：记录路径、SHA-256 与实际角色（原论文、两份候选数值方法代码、合成试验数据、事前容差配置）；
   - **显式登记缺失项（`missing_materials`）**：对照论文声明的代码仓库 URL/commit、全量基准数据（如全量 PMLB 数据集、大型参考网格、物理实验原始记录），将包内未提供的部分逐项登记为 `missing` 并说明对结论范围的限制，绝不静默跳过。

### 第 3 步：三方参数对齐与代码静态审查（核对参数来源）
结合 `/app/work/inspection_report.json` 中的 `python_candidates_ast`、`candidate_code_diffs` 与两份候选方法源码，逐项对比**论文正文 / 附录 vs 候选方法 A vs 候选方法 B**：
- 每个关键参数、公式项、边界条件、数据切分与评价指标口径必须标注**参数来源四分类（`provenance_class`）**（详见 `resources/attribution-rules.md`）：
  - `paper_explicit`：论文正文/附录/表图明确给出（附 `Page X, Sec Y, Eq/Table Z`）；
  - `code_default_or_inferred`：论文未写明、由候选代码或第三方库默认值决定（附 `file.py:L<行号>`）；
  - `trial_configured_or_assumed`：组织方合成试验配置设定（附 `case.json#字段`）；
  - `unreported_missing`：论文与试验配置均未给出具体数值。
- 重点排查高频隐藏缺陷：库默认超参未覆盖（如 `alpha=1.0` vs 论文 `0.05`）、交叉验证前全量归一化数据泄漏、`ddof=0/1`、`log` vs `log10`、离散格式阶数/边界条件、耦合 L2 vs 解耦权重衰减、停止准则与随机种子固定方式。

### 第 4 步：实际运行两份候选数值方法并留存完整日志（跑得对）
使用 `run-candidate` 分别运行题包内的两份候选数值方法（严禁篡改 `/input` 原始脚本，如需传入命令行参数或复制对照，均在 `/app/work` 进行，并将完整日志落盘至 `/app/output/logs/`）：

```bash
python3 /skills/weekly-skill/scripts/repro_kit.py run-candidate \
  --id candidate_a \
  --cmd "python3 /input/<candidate_a_script_and_args>" \
  --cwd /app/work \
  --log-dir /app/output/logs

python3 /skills/weekly-skill/scripts/repro_kit.py run-candidate \
  --id candidate_b \
  --cmd "python3 /input/<candidate_b_script_and_args>" \
  --cwd /app/work \
  --log-dir /app/output/logs
```

- 若某候选方法因依赖冲突、缺数据或代码 bug 报错退出（`exit_code != 0`），**保留真实报错日志与退出码**作为归因证据，切勿伪造成功运行指标。
- **可选单变量归因验证实验（强烈推荐，耗时 < 30 秒时执行）**：若发现候选 A 与候选 B 存在 1–2 处关键代码/参数差异，可在 `/app/work/ablation_verify.py` 中仅切换该单一变量跑一次验证，用实测数值直接证明“该偏差 100% 由该参数/代码行引起”（铁证级归因！）。

### 第 5 步：按事前约定容差进行精确指标验算（对得上）
从 `case.json` 或 `task.md` 提取**事前约定容差（Pre-agreed Tolerance）**（严禁事后为了凑“通过”自行放宽容差！若题目未对某次要指标给容差，记 `tolerance_value: null` 并标 `missing_pre_agreed_tolerance`）。将对比项写入 `/app/work/metrics_spec.json` 并执行精确算术验算：

```bash
python3 /skills/weekly-skill/scripts/repro_kit.py compare-metrics \
  --spec /app/work/metrics_spec.json \
  --out /app/output/metric_comparison.json \
  --csv /app/output/metric_comparison.csv
```

### 第 6 步：证据绑定差异归因与落盘 `/app/output/result.json`（讲得清）
1. 按 `resources/output-schema.md` 更新 `/app/output/result.json`：
   - **最高优先级**：确保包含 `case_id` 以及 `/input/case.json` 中 `output_contract` 规定的**每一个字段名与类型/枚举约束**；
   - 同时完整保留 `status`、`scope_boundary`、`sources`、`missing_materials`、`environment_snapshot`、`parameter_alignment`、`candidate_runs`、`tolerance_comparisons`、`discrepancy_attributions`、`reproduction_conclusion`、`uncertainty`、`change_records`。
2. 同步渲染人类可读的完整复现与归因报告 `/app/output/reproduction_report.md`：
   ```bash
   python3 /skills/weekly-skill/scripts/repro_kit.py render-report \
     --result /app/output/result.json \
     --out /app/output/reproduction_report.md
   ```

### 第 7 步：十项门控自动化自检（交付前必跑）
```bash
python3 /skills/weekly-skill/scripts/validate_repro_output.py \
  --result /app/output/result.json \
  --case /input/case.json
```
确认 `"passed": true`（10/10 门控全过：JSON 合法、`output_contract` 齐全、Harbor 四支柱完整、防越界防火墙通过、缺失材料已登记、环境快照存在、参数来源分类与定位齐全、双候选实跑记录完整、容差算术零误差、归因状态合规）后再结束任务。

---

## 3. 异常处理与诚实降级策略

| 异常情形 | 标准处置动作 |
|---|---|
| PDF 为扫描件或无文本层 | `repro_kit.py inspect` 自动依次尝试 `pymupdf` → `pypdf` → `pdfplumber` → `pdftotext` → `pdftoppm + tesseract` OCR；仍无法辨认的公式/数值记入 `uncertainty`，绝不盲猜 |
| 候选方法运行超时或报错崩溃 | `run-candidate` 自动捕获超时/退出码与 `stderr.log`；在 `candidate_runs` 如实记录失败，并从源码行号定位崩溃根因 |
| 原始数据集（如全量 PMLB）或原作者仓库未随包提供 | 在 `missing_materials` 显式登记，在 `scope_boundary` 声明仅完成合成试验层面的候选方法验算，总体状态据实定为 `partial`（或契约规定的局部验证状态） |
| 论文未报告某超参/网格/初始化细节导致残差无法闭环 | 归因项 `evidence_status` 标为 `"insufficient_evidence"`，明确指出缺哪项原文信息，绝不强行编造解释 |

## 4. 配套资源索引

- `scripts/repro_kit.py`：一键探查（PDF/AST/Diff/环境快照/早期骨架）、确定性实跑、容差验算与报告生成工具。
- `scripts/validate_repro_output.py`：10 项门控契约、算术与防越界自检脚本。
- `resources/output-schema.md`：自适应 `output_contract` 对齐规范与 `result.json` 标准字段定义。
- `resources/attribution-rules.md`：参数来源四分类、伪复现识别、事前容差与二分归因判定细则。
- `examples/`：最小调用示例及示意输出。
- `bench/` 与 `runs/`：3 类双候选数值方法合成验算基准（`V01–V03`）、实跑结果与同模型 A/B 对照实验报告。
