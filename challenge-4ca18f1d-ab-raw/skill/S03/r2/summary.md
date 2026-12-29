# S03（maintain 模式）维护运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：7
- **待补证条目数（`pending.json`）**：2
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：28
- **变更记录数（`changes.json`）**：11
- **变更请求覆盖率**：100.0%
<!-- stats:end -->

## 1. 变更请求（CR-01 至 CR-06）与旧表补证处理清单

| 请求 / 依据 | 操作对象 | 处理动作 | 核心结论与依据 |
|---|---|---|---|
| **CR-01** | `TERM-005` | 概念纠偏 (`update`) | 识别旧表“总孔容 / micropore volume”存在 `concept_mismatch`；依据 `SRC-ZH-01` 表 1 中英对照（`孔容 / pore volume`）及 `Vt / Vmicro / Vmeso` 分列和 `SRC-EN-02`，修正为 `孔容 / pore volume`，将“总孔容”“Vt”“total pore volume”纳入 `aliases` 并界定子概念边界。 |
| **CR-02** | `TERM-003` → `TERM-002` | 同义合并 (`merge`) | 依据 `SRC-ZH-02`（2.1(3) 节同篇混用“介孔”与“中孔”）及一致的英文对应 `mesopore`，将 `TERM-003` 合并至 `TERM-002`，保留 `TERM-002` 稳定 ID，将“中孔”并入 `aliases` 并留存合并记录与 `EV-LEG-005`。 |
| **CR-03** | `SRC-EN-01` / `SRC-EN-01-DUP` | 同文去重 (`deduplicate_source`) | 核实二者共享同一 `work_id`（`W-THOMMES-2018`）与 DOI（`10.1016/j.eng.2018.06.001`），在 `sources.json` 保留去重说明，来源总计 **7 条条目、去重后 6 篇独立文献**（中文 3 篇、英文 3 篇）。 |
| **CR-04** | `TERM-001`、`TERM-002`、`TERM-009` | 边界核查 (`update` + `move_to_pending`) | 核查全部离线可及全文仅直接支持低压微孔充填（`P/P0 < 0.015`）及较大介孔（`> 4 nm`）回滞特征，未直接出现 IUPAC 正式孔宽数值分界（`< 2 nm`、`2–50 nm`、`> 50 nm`）。已移除旧表边界中的未核实数值猜测，并单列 `TERM-009`（IUPAC 孔宽数值分类界限）进入 `pending.json`。 |
| **CR-05** | `TERM-008` | 新增收录 (`add`) | 依据 `SRC-EN-01`、`SRC-EN-02`、`SRC-ZH-01`、`SRC-ZH-02`、`SRC-ZH-03` 5 篇全文的交叉定义与类型证据，新增“回滞环 / hysteresis loop”，收录“迟滞回路”“滞后回线”别名及毛细凝聚 `> 4 nm`、H2(a)/H2(b)/H3/H4 等边界。 |
| **CR-06** | `SRC-EN-03`、`TERM-004`、`TERM-010` | 受限评估 (`assess_limitation` + `update` + `move_to_pending`) | 如实记录 `SRC-EN-03` 为 `access_failed` / `read_scope=abstract_only`；不静默删除已有其他全文支撑的有效条目，同时在 `TERM-004` 边界标注 BET 一致性准则暂未从标准原文核验，并单列 `TERM-010`（BET 一致性准则）进入 `pending.json`。 |
| **历史缺口补证** | `TERM-007` | 补充证据 (`update`) | 为旧表缺少学术引文的 `TERM-007`（吸附等温线 / adsorption isotherm）补齐来自 `SRC-ZH-02` 中英文关键词直接对照及 77 K 表征语境、`SRC-EN-01` 与 `SRC-EN-02` 的 5 条证据，实现证据闭环。 |

## 2. 暂缓候选说明

本次维护完成后，正式收录术语为 **7 条**（`TERM-001`、`TERM-002`、`TERM-004`、`TERM-005`、`TERM-006`、`TERM-007`、`TERM-008`），恰好符合 `input.json` 设定的 `target_term_count = 7` 范围控制目标，无超额溢出候选；离线材料中另有大孔（`macropore`）、孔堵塞（`pore blocking`）、空化（`cavitation`）、Langmuir/Freundlich 吸附等温线方程等概念出现，未超出本轮请求范围另行扩增。

## 3. 未完成部分与来源受限说明

- **未联网声明**：严格遵循 `network_policy=offline_materials_only`，未进行外部联网检索。
- **关键标准全文缺失（`SRC-EN-03`）**：Thommes et al. (2015) IUPAC Technical Report 全文不可及，导致以下 2 项标准细则进入 `pending.json` 等待后续取得全文后补证：
  1. `TERM-009`：IUPAC 孔宽数值分类界限（`access_failed`）
  2. `TERM-010`：BET 一致性准则（`access_failed`）
- **自检与第三方评审区分**：所有已收录与待补证条目均已完成整理者逐条核对（`review_status="self_checked"`），该状态仅表示离线材料内自检完成，不替代第三方专家评审结论。
