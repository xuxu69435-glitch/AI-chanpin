# S01（audit 模式）术语库审查摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：4
- **待补证条目数（`pending.json`）**：3
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：21
- **变更记录数（`changes.json`）**：10
- **变更请求覆盖率**：N/A（非 maintain 模式）
<!-- stats:end -->

## 1. 审计结论总览

本次严格依据离线材料包（`network_policy=offline_materials_only`，`network_used=false`）对自建旧表 `existing-library.json`（共 7 条初始条目）及 `existing-evidence.json`（共 10 条初始证据）执行逐条审计：

- **正式保留收录（4 条，均已改为 `review_status="self_checked"`）**：`TERM-001`（微孔 / micropore）、`TERM-002`（介孔 / mesopore，已合并 `TERM-003`）、`TERM-004`（BET比表面积 / BET surface area）、`TERM-006`（孔径分布 / pore size distribution）。正式收录数（4 条）控制在 `target_term_count=6` 上限以内。
- **同义词形合并（1 条）**：将旧表重复条目 `TERM-003`（中孔 / mesopore）合并至 `TERM-002`（介孔 / mesopore），保留主条目 ID `TERM-002`，将 `"中孔"` 收入 `aliases` 并承接 `EV-LEG-005`。
- **移入/新增待补证（3 条，`pending.json`）**：
  - `TERM-005`（总孔容 / micropore volume）：判为 `concept_mismatch`，移入 `pending.json`；
  - `TERM-007`（吸附等温线 / adsorption isotherm）：判为 `missing`（旧表 `evidence_ids=[]` 缺少学术文献来源），移入 `pending.json`；
  - `TERM-008`（IUPAC 孔宽分类数值界限 / IUPAC pore size classification thresholds）：因依赖文献 `SRC-EN-03` 访问受限（`access_failed`），新建项列入 `pending.json`。
- **来源去重**：`sources.json` 共 7 条来源记录，其中 `SRC-EN-01` 与 `SRC-EN-01-DUP` 共享 `work_id="W-THOMMES-2018"`，按 `work_id` 去重后独立文献为 **6 篇**（中文全文 3 篇、英文全文 2 篇、英文仅摘要受限文献 1 篇）。

## 2. 逐项审计问题与修订清单

| 变更 ID | 目标 ID | 问题类型 (`issue_type`) | 动作 (`action`) | 审计依据与处置说明 |
|---|---|---|---|---|
| `CHG-001` | `TERM-001` | `boundary` | `update` | 移除旧表 `usage_boundary` 中未见于离线全文的 `2 nm` 数值上限，标注 `SRC-EN-03` 摘要受限；补充 `EV-011`（`EX-EN01-15`）支撑 I(a)/I(b) 型等温线特征。 |
| `CHG-002` | `TERM-003` | `duplicate` | `merge` | 依据 `SRC-ZH-02`（范文涛等 2025）同节混用“介孔”与“中孔”（`EX-ZH02-02`、`EX-ZH02-03`），将 `TERM-003` 合并入 `TERM-002`。 |
| `CHG-003` | `TERM-002` | `boundary` | `update` | 接收 `TERM-003` 别名与证据；移除未获 `SRC-EN-03` 全文核验的 `2-50 nm` 上下界，保留有全文依据的 `>4 nm` 迟滞临界特征（`EV-012`）。 |
| `CHG-004` | `TERM-004` | `boundary` | `update` | 依据 `SRC-EN-01`（`EX-EN01-07`、`EX-EN01-11`）与 `SRC-ZH-03`（`EX-ZH03-01`）补充经典 BET 压力区间（0.05–0.3 / 0.05–0.35）及微孔表观“BET area”边界（`EV-013`–`EV-015`）。 |
| `CHG-005` | `TERM-005` | `concept_mismatch` | `move_to_pending` | `SRC-ZH-01` 表 1（`EX-ZH01-03`、`EX-ZH01-05`）明确区分 `孔容 (pore volume)`、`总孔容 (Vt)`、`微孔孔容 (Vmicro)` 与 `介孔孔容 (Vmeso)`，而旧表将“总孔容”错配为 `micropore volume` 且仅引 `SRC-EN-02` 微孔孔容数值（`EV-LEG-008`），已附反证 `EV-019`、`EV-020` 移入 `pending.json`。 |
| `CHG-006` | `TERM-006` | `boundary` | `update` | 移除未见于离线材料摘录的 `QSDFT`，改按 `SRC-EN-01`（`EX-EN01-13`、`EX-EN01-14`、`EX-EN01-18`）补充 DFT/NLDFT 与 BJH（最高低估 30%）精度对比及孔阻塞/空化下的吸附支选择边界（`EV-016`–`EV-018`）。 |
| `CHG-007` | `TERM-007` | `missing_source` | `move_to_pending` | 旧表仅凭个人实验笔记收录且 `evidence_ids=[]`，审计移入 `pending.json`；离线材料 `SRC-ZH-02`（关键词中英对照）与 `SRC-EN-01` 已包含可补证线索，留待后续维护阶段补证。 |
| `CHG-008` | `SRC-EN-01-DUP` | `duplicate` | `deduplicate_source` | 与 `SRC-EN-01` 同属 `W-THOMMES-2018`，去重不重复计篇。 |
| `CHG-009` | `SRC-EN-03` | `access_limitation` | `assess_limitation` | `SRC-EN-03` 为 `access_failed` / `abstract_only`，禁止凭记忆补填 IUPAC 2015 正文数值界限或 BET 四准则，但不影响已有全文支撑的 `TERM-001`、`TERM-002` 收录。 |
| `CHG-010` | `TERM-008` | `access_limitation` | `add` | 新增待补证项以显式记录 `SRC-EN-03` 受限对 IUPAC 孔宽分类数值界限核验的阻塞（关联 `EV-021`）。 |

## 3. 待补证与受限说明

- **未完成/受限来源**：`SRC-EN-03`（Thommes et al., 2015, `W-IUPAC-2015`）因出版商 HTTP 202 反爬且无开放获取全文，`read_scope="abstract_only"`；故精确 IUPAC 孔宽分类数值上下界及 BET 一致性准则暂留 `pending.json`（`TERM-008`）。
- **后续维护建议**：在 `maintain` 模式下可按规范修订 `TERM-005`（改为 `孔容 / pore volume` 并厘清 `Vt`/`Vmicro`/`Vmeso`）、为 `TERM-007` 补充 `SRC-ZH-02` 与 `SRC-EN-01` 原文证据，并在取得 `SRC-EN-03` 合法全文后核验 `TERM-008`。
- **状态声明**：`status="collected"` 与 `review_status="self_checked"` 均仅代表整理者基于离线材料的自检结论，不替代第三方专家评审意见；本次运行无人工修订，原始输出即最终输出。
