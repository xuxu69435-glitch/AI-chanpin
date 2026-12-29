# 参数来源分类、事前容差与差异归因判定细则（`resources/attribution-rules.md`）

## 1. 参数来源四分类（`provenance_class`）

每个进入 `parameter_alignment` 的超参、离散步长、边界条件、数据切分或指标定义，必须严格归入以下四类之一，不得混为一谈：

| `provenance_class` | 适用定义 | 必填证据要求 |
|---|---|---|
| `paper_explicit` | 论文正文、附录、图表或伪代码明确写出的取值或公式 | 必须给出原文页码、章节、公式号或表号（如 `paper.pdf Page 4, Sec 3.1, Eq. 4`） |
| `code_default_or_inferred` | 论文未明确写出，实际取值来自候选代码硬编码或第三方库默认参数 | 必须给出候选代码文件与行号（如 `candidate_a.py:L24 (sklearn Ridge default alpha=1.0)`） |
| `trial_configured_or_assumed` | 由组织方 `case.json`、`task.md` 或合成试验脚本显式指定的试验规模/网格/随机种子 | 必须给出配置文件路径与键名（如 `case.json#trial_config.n_samples`） |
| `unreported_missing` | 论文与题包配置均未报告，导致候选实现只能各自假设 | 必须同时记入 `uncertainty`，对应残差归因为 `insufficient_evidence` |

---

## 2. 识别“伪复现”（数字接近 ≠ 复现成功）

评审高分与普通回答的核心分水岭在于识别**误差抵消型伪复现**：
- **典型陷阱**：某候选方法在算法结构或关键参数上与原论文明显不符（例如把解耦权重衰减写成耦合 L2 正则、把无偏标准差 `ddof=1` 写成 `ddof=0`、把隐式格式写成显式格式），但由于同时改大了温度/步长或在特定合成样本上巧合抵消，最终标量指标反而落在了事前容差内。
- **强制判定规则**：
  1. 候选方法只有**同时通过「代码/参数机制一致性核查」与「事前容差指标验算」**，才可判定为在当前合成试验上验算通过；
  2. 若指标落在容差内但存在明确的代码/参数违背，必须在 `discrepancy_attributions` 中揭露其参数/机制错误及误差抵消机理，将其判定为**机制不一致（不能选作忠实复现实现）**。

---

## 3. 事前容差（Pre-agreed Tolerance）验算纪律

1. **只用事前容差**：容差数值与口径（绝对容差 `abs`、相对容差 `rel`、区间 `bounds`、上界 `upper_bound`）必须取自 `case.json`、`task.md` 或论文明确声明的统计波动区间，并在 `tolerance_source` 写明出处。
2. **禁止事后凑容差**：若某候选实测偏差为 `0.033` 而事前容差为 `0.020`，必须如实输出 `within_tolerance: false`（`tolerance_margin_ratio = 1.65`），严禁自行声称“0.033 也在合理范围内”。
3. **区分随机数值抖动与方法性偏差**：
   - 当 `tolerance_margin_ratio <= 1.0` 且代码参数与论文完全一致时，小幅残差可结合多随机种子波动或浮点/求解器版本差异说明；
   - 当 `tolerance_margin_ratio > 1.0` 时，必须逐项排查参数冲突、公式实现差异、归一化/切分口径差异或未报告超参。

---

## 4. 差异归因二分法（`evidence_status`）

每一条偏差或两份候选方法之间的分歧，必须明确划分可解释性状态：

1. **`explainable_confirmed`（证据确凿的可解释偏差）**：
   - 必须形成三元闭环证据：**论文原文规定（含页码/公式） + 候选代码具体实现（含文件名:行号） + 实测输出/消融对照数值**；
   - 常见归因类别（`category`）：
     - `parameter_mismatch`（参数/默认超参不一致）
     - `formula_or_discretization_diff`（数学公式、离散阶数、边界条件或更新律实现差异）
     - `data_split_or_leakage_diff`（训练/验证切分、折外预处理泄漏、样本过滤差异）
     - `metric_definition_or_scaling_diff`（指标聚合方式、对数底数、反归一化口径差异）
     - `environment_or_seed_diff`（随机种子、库版本默认行为或浮点精度差异）
     - `synthetic_trial_scope_diff`（组织方合成数据规模/分布与原论文真实基准的固有范围差异）
2. **`insufficient_evidence`（现有材料缺少判断依据）**：
   - 当残差涉及论文未公开的初始化分布、未随包提供的原始外部数据/网格、或原作者未开源的后处理细节时，**必须诚实标记为 `insufficient_evidence`**，写明“需补充何种材料方可进一步裁决”，绝不凭空猜测。
3. **`within_expected_tolerance`（机制一致且在事前容差内）**：
   - 用于说明通过验算的候选方法与目标值之间的微小合理波动（如有限样本合成试验或双精度舍入）。

---

## 5. 试验范围与防越界结论分级

- 当题包仅提供**合成试验或局部数据集**，而原论文涉及**原作者私有/外部仓库、物理实验或全量基准（如全量 PMLB）**时：
  - `scope_boundary.is_original_author_run = false`
  - `scope_boundary.is_physical_experiment = false`
  - `scope_boundary.is_full_pmlb_reproduction = false`
  - 结论措辞规范：**“在题包提供的合成验算试验中，候选方法 X 的参数、代码机制与实测指标在事前容差内得到验证；受限于缺失的原始数据集/原作者仓库，本结论不外推为原论文全量实验或全量 PMLB 基准的完整复现。”**
