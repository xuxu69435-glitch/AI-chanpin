# S01 术语库审核结果摘要（mode=audit, r2）

## 1. 任务与完成情况
- **案例**：`S01`（材料科学 / 多孔材料的气体吸附与孔结构表征，`mode=audit`，`offline_materials_only`）
- **输入旧表**：`existing-library.json`（`0.9.0-selfbuilt-legacy`，共 7 条术语、10 条旧证据）
- **来源盘点**：`sources.json` 共 7 条入口，对应 **6 篇独立文献**（`SRC-EN-01` 与 `SRC-EN-01-DUP` 共享 `work_id=W-THOMMES-2018`，已去重；`SRC-EN-03` 为 `access_failed` / `abstract_only`）。
- **输出结果统计**：
  - 正式收录（`terms.json`）：**5 条**（`TERM-001`、`TERM-002`、`TERM-004`、`TERM-005`、`TERM-006`）
  - 待补证（`pending.json`）：**1 条**（`TERM-007`）
  - 归并消解：**1 条**（`TERM-003` 并入 `TERM-002`）
  - 文献证据（`evidence.json`）：**29 条**（全部逐字对应 `sources.json` 原文摘录）
  - 变更记录（`changes.json`）：**6 条**

## 2. 关键审核修订
1. **重复词形归并（`TERM-003` → `TERM-002`）**：旧表将“介孔（`TERM-002`）”与“中孔（`TERM-003`）”拆为两条。`SRC-ZH-02` 正文同时混用“介孔材料”（`EX-ZH02-02`）与“中孔”（`EX-ZH02-03`），均对应 `mesopore`，故将 `TERM-003` 并入 `TERM-002`，保留 `TERM-002` 稳定 ID，并将 `EV-LEG-005` 改挂至 `TERM-002`。
2. **概念错配修正（`TERM-005`）**：旧表将“总孔容”误对应为 `micropore volume`，所挂 `EV-LEG-008`（`EX-EN02-02`）实为微孔孔容。依据 `SRC-ZH-01` 表 1 中英对照表题（`EX-ZH01-03`：孔容 ↔ `pore volume`）及分列关系（`EX-ZH01-05`：`Vt = Vmicro + Vmeso`），并结合 `EX-EN01-09`、`EX-EN02-04` 与 `EX-ZH03-02`，将规范词条修正为 **孔容 / pore volume**（保留“总孔容”“Vt”作别名），同时废弃 `EV-LEG-008` 并记录于 `changes.json`。
3. **无来源条目补证与降级（`TERM-007`）**：旧表“吸附等温线 / adsorption isotherm”虽标为 `collected` 但 `evidence_ids=[]`（仅凭口头笔记）。本次从 `SRC-ZH-02`、`SRC-EN-02`、`SRC-EN-01` 补充了中英关键词对照（`EX-ZH02-05`/`EX-ZH02-06`）与 77 K 吸—脱附等温线实验用法（`EX-ZH02-01`、`EX-EN02-06`、`EX-EN01-01`），但“仅出现关键词不代表定义已核实”，离线材料缺乏正式定义句，故转入 `pending.json`。
4. **边界与表述收紧（`TERM-001`、`TERM-002`、`TERM-004`、`TERM-006`）**：依据 `SRC-EN-01` 等全文补充了 Ar/N2 充填差异、> 4 nm 回滞临界、微孔材料表观 “BET area” 限制及 BJH 低估风险（可达 30%）等边界，并移除未获 `SRC-EN-03` 全文实证的孔宽具体分界数字。

## 3. 未完成部分与限制
- `SRC-EN-03`（IUPAC 2015 Technical Report）在输入材料中为 `access_failed`（仅可读 OpenAlex 摘要），导致：
  1. `TERM-007`（吸附等温线）缺少权威 `definition` 引文，暂列 `pending`（使正式收录为 5 条而非目标上限 6 条，符合不凑数原则）。
  2. `TERM-001`（微孔）与 `TERM-002`（介孔）的精确 IUPAC 孔宽上下界需待获取 `SRC-EN-03` 全文后补充核验。
- 本次无人工修订，原始输出即最终输出。
