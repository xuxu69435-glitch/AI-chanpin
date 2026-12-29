# S01 术语库审核结果摘要（mode=audit，轮次 r1）

## 1. 完成情况概览
- **案例**：`S01`（材料科学｜多孔材料的气体吸附与孔结构表征）
- **运行模式**：`audit`（仅使用离线材料，`network_used=false`）
- **旧表输入**：`existing-library.json`（v0.9.0-selfbuilt-legacy，共 7 条旧记录 `TERM-001`–`TERM-007`，原均标为 `collected`）
- **审核产出**：
  - **正式收录（`terms.json`）**：**4 条**（`TERM-001`、`TERM-002`、`TERM-004`、`TERM-006`）
  - **待补证表（`pending.json`）**：**2 条**（`TERM-005`、`TERM-007`）
  - **合并去重**：**1 条**（`TERM-003`“中孔”并入 `TERM-002`“介孔”）
  - **文献证据（`evidence.json`）**：共 **26 条**逐字可回查证据（均与 `sources.json` 原文短摘录及定位一致）

## 2. 文献来源核查说明
- `sources.json` 共含 **7 条入口记录**，按 `work_id` 去重后为 **6 篇独立文献**（`SRC-EN-01` 与 `SRC-EN-01-DUP` 同属 `W-THOMMES-2018`）。
- `source-cards/cards.md` 为同一批文献的阅读版，未重复计入文献数量。
- `SRC-EN-03`（IUPAC 2015 技术报告，`W-IUPAC-2015`）状态为 `access_failed` / `abstract_only`，仅能读取 2 句公开摘要，未将其当成全文使用。

## 3. 关键审核与修订要点
1. **重复词形归并（`TERM-003` → `TERM-002`）**：旧表 `TERM-002`（介孔 / mesopore）与 `TERM-003`（中孔 / mesopore）指向同一概念，且 `SRC-ZH-02` 同篇文献混用“介孔”与“中孔”；本次将 `TERM-003` 合并入 `TERM-002`，保留 `TERM-002` 稳定 ID，将“中孔”加入 `aliases`，迁移 `EV-LEG-005`，并补充 `EX-EN01-04` 支持 >4 nm 临界回滞环边界。
2. **概念错配转待补证（`TERM-005`）**：旧表将“总孔容”误对应为“micropore volume（微孔孔容）”，`EV-LEG-008`（`EX-EN02-02`）仅涉及 `micropore volume`，构成 `concept_mismatch`。已补充 `SRC-ZH-01` 表题对照（`EX-ZH01-03`：孔容 ↔ pore volume）及 `Vt / Vmicro / Vmeso` 分列（`EX-ZH01-05`），因离线材料缺少“total pore volume”逐字英文引文，按不编造原则移入 `pending.json` 待维护阶段处理。
3. **缺来源旧笔记降级待补证（`TERM-007`）**：旧表 `TERM-007`（吸附等温线 / adsorption isotherm）`evidence_ids` 为空。本次从 `SRC-ZH-02` 与 `SRC-EN-02` 补充了 77 K 测量用法（`EX-ZH02-01`、`EX-EN02-06`）及中英文关键词对照（`EX-ZH02-05` / `EX-ZH02-06`）；但按“仅出现关键词不代表定义已核实”原则，离线摘录仍缺少定义性原文，且 `SRC-EN-03` 不可访问全文，故降级移入 `pending.json`。
4. **已收录条目证据补强（`TERM-001`、`TERM-002`、`TERM-004`、`TERM-006`）**：保留全部旧 ID，并从 `SRC-EN-01`、`SRC-ZH-03` 等全文摘录中补充了等温线子型（I(a)/I(b)）、经典 BET 压力区间与表观 `BET area` 限制、BJH 低估 30% 与孔阻/空化分支选择等边界证据。

## 4. 未完成部分与已知限制
- **IUPAC 2015 全文受限**：`SRC-EN-03` 未获取全文，微孔/介孔精确孔宽数值阈值（如 2 nm、2–50 nm）及“吸附等温线”权威定义原文尚待联网或获取开放权限后核验。
- **数量目标说明**：目标为 6 条；去重后共保留 6 个独立概念（4 条正式收录 + 2 条待补证），未为凑数而编造证据或强行保留有争议条目。
- **人工修订**：本轮无人工改动，原始输出即最终输出。
