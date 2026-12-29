# SUBMISSION.md — 论文数值方法的运行与验算 (`numerical-method-repro-auditor`)

## 好任务

- **解决的真实问题**：在复现计算科学与机器学习论文时，“代码能跑出接近论文的数字”并不等于复现成功——常见隐患包括：第三方库默认超参悄然覆盖了论文公式参数、交叉验证前全量预处理导致信息泄漏、离散格式或权重衰减耦合方式写错却因另一处参数偏差巧合抵消（**伪复现**），以及把局部合成小试验夸大成“已完整复现原作者全量基准（如全量 PMLB）或物理实验”。
- **面向的子场景与边界**：
  - 本 Skill 精准聚焦本题明确界定的**“参数 / 代码 / 指标验算与差异归因”**子场景：针对题包内提供的原论文材料、两份候选数值方法实现与事前约定容差，完成**材料清点与缺失登记（找得齐）→ 环境快照与双候选确定性实跑（跑得对）→ 事前容差精确比对（对得上）→ 可解释偏差 vs 证据不足二分归因及不越界结论（讲得清）**。
  - **明确不处理/不越界**：绝不依据错误的领域标签凭空补造数据；绝不事后放宽容差凑“通过”；绝不将组织方合成试验冒充为原作者原始代码运行、真实物理实验或全量 PMLB 基准复现。

## 好作品

- **模块分工与可复用工具链**：
  1. `SKILL.md`：定义四条核心铁律（原论文与实际文件唯一事实源、数字接近≠复现成功、防越界防火墙、二分归因）以及适配 64 次请求 / 900 秒预算的 **7 步标准工作流**。
  2. `scripts/repro_kit.py`（纯 Python 标准库核心 + 多后端 PDF/OCR 自适应）：
     - `inspect`：一键完成 `/input` 全文件 SHA-256 清点、`/input/case.json` `output_contract` 动态解析、运行环境与科学包版本快照（`env_snapshot.json`）、6 后端 PDF 按页 `[Page N]` 提取（含扫描件 `pdftoppm + tesseract` 回退）、两份候选 `.py` 脚本的 **Python AST 参数/默认值/随机种子提取与 `unified_diff` 对比**，并立即保存诚实的 `partial` `result.json` 初始骨架以防止长任务超时无产物；
     - `run-candidate`：固定 `PYTHONHASHSEED` 与单线程环境变量确定性运行候选数值方法，完整保存 `stdout.log` / `stderr.log` 及其 SHA-256 并自动解析输出指标；
     - `compare-metrics`：严格依据事前约定容差（`abs` / `rel` / `bounds` / `upper_bound`）执行双精度算术验算，导出 `metric_comparison.json` 与 `.csv`；
     - `render-report`：从 `result.json` 1:1 渲染结构化人类可读复现报告 `reproduction_report.md`。
  3. `scripts/validate_repro_output.py`：**10 项门控自动校验器**，逐一核查 `case_id`、`output_contract` 全字段、Harbor 四支柱（`status`/`sources`/`uncertainty`/`change_records`）、防越界防火墙（拦截越界措辞）、缺失材料显式保留、环境快照、参数来源四分类（`paper_explicit` / `code_default_or_inferred` / `trial_configured_or_assumed` / `unreported_missing`）与定位串、双候选实跑记录、容差算术零误差以及归因状态合法性。
  4. `resources/output-schema.md` 与 `resources/attribution-rules.md`：沉淀自适应契约映射模板、伪复现判定准则与二分归因细则。
  5. `examples/`、`bench/` 与 `runs/`：提供最小调用示例、三类双候选数值方法自建基准（`V01–V03`）、自动评分器 `bench/score_bench.py` 及真实运行与 A/B 对照记录。

## 好效果

以下仅报告本包实际执行并落盘可查的本地验证与对照结果，不编造任何平台测试分数：

1. **三类双候选数值方法合成基准全量验证（`bench/results.md`、`runs/V01..V03/`）**：
   - **`V01-PMLB-RIDGE`（抗错误领域标签 + 折外泄漏与正则缩放归因 + PMLB 边界保留）**：成功忽略 `case.json` 中故意植入的错误标签 `"天体物理流体力学"`；实跑测得 `candidate_b`（`cv_r2_mean=0.816506`，`|diff|=0.000494 <= 0.008`）完全契合论文 Eq. (3)–(4)，并通过单变量消融证实 `candidate_a`（`0.899112`）偏离源于全表预归一化数据泄漏、`ddof=0` 及漏乘 $N_{\text{train}}$（默认 $\lambda=1.0$）；同时显式保留缺失的 120 数据集 PMLB 归档与原作者仓库，定级 `partial`。
   - **`V02-PDE-CN`（CFL 显式失稳诊断 + 缺失外部谱有限元参考代码分级）**：实跑捕获 `candidate_a`（显式欧拉 $\theta=0$ 在 $r=1.0>0.5$ 下数值爆炸至 `4.78e+43` 且误用零狄利克雷边界），验证 `candidate_b`（Crank-Nicolson $\theta=0.5$ + 诺伊曼无通量边界，质量漂移 `3.89e-16 <= 1e-12`，峰值 `0.366103` 落在 `0.3661 ± 0.002` 内），并将相对未随包提供的 MATLAB `fem_ref_4096.m` 的 `<1e-4` 截断差异诚实归为 `insufficient_evidence`。
   - **`V03-PSEUDO-REPRO`（识破“数字接近但机制错误”伪复现 + 附录漏报超参诚实归因）**：`candidate_a` 虽因误差抵消得出 `0.224608`（落在 `0.2236 ± 0.008` 容差内！），但被 AST 审查与消融实跑精准识破为**伪复现**（将 Eq. 6 解耦权重衰减错写为耦合 $L_2$ 动量且篡改 $\beta=0.563 \neq 0.90$）；确认 `candidate_b` 方程与显式参数完全忠实于论文，其 `0.391471` 偏差源于论文附录漏报初始化尺度 $\sigma_0$，诚实定为 `insufficient_evidence`。
   - 三案均 **10/10（合计 `30/30`）** 通过 `validate_repro_output.py --strict`，科学检查 **`11/11`** 全过。
2. **同模型（`flash`）严格隔离 A/B 对照实验（`runs/ab-comparison.md`）**：
   - 在相同输入与模型条件下，Baseline 组仅落盘 **3 个裸 JSON 文件**（无任何原始运行日志、无日志 SHA-256、无独立环境快照、无 CSV 对比表与可读报告，且自创非标长状态串），十项可复核门控仅过 **`9 / 30`**；
   - 加载本 Skill 后，Agent 以单案平均 **`~50 s`、`5` 轮请求**（仅占 64 轮预算的 `7.8%`）交付 **33 个带 SHA-256 可独立重算的结构化产物**，早期防超时骨架 100% 启用，十项门控提升至 **`30 / 30`（+70 个百分点）**。
3. **已知限制**：
   - 若论文为高噪点低分辨率手写扫描 PDF 且容器未安装 `tesseract` 语言包，OCR 提取可能残缺，需按 `uncertainty` 机制标记人工复核位置；
   - `repro_kit.py` 的 AST 静态参数提取原生面向 Python 候选代码，若遇到 C++/Fortran/Julia 候选源码则退化为文本正则与 `unified_diff` 比对。
