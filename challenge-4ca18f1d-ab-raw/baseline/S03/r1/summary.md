# S03 维护任务执行摘要（baseline / r1）

## 1. 任务完成情况与数量统计

- **案例与模式**：`S03`（`mode=maintain`，离线材料模式 `offline_materials_only`）
- **版本演进**：`0.9.0-selfbuilt-legacy` → `1.0.0`
- **正式收录术语（`terms.json`）**：**7 条**（`TERM-001`、`TERM-002`、`TERM-004`、`TERM-005`、`TERM-006`、`TERM-007`、`TERM-008`），达到 `target_term_count=7` 范围目标且无编造凑数。
- **待补证术语条目（`pending.json`）**：**0 条**；另在 `pending.json` 的 `pending_verifications` 中记录 **2 项**因 `SRC-EN-03` 访问受限导致的细则待核验不确定性（`PV-001` 孔宽纳米数值分界、`PV-002` BET 一致性准则细则）。
- **文献来源统计（`sources.json`）**：共 **7 条**入口记录，按 `work_id` 去重后为 **6 篇独立文献**（其中 5 篇 `full_text` 可用，1 篇 `SRC-EN-03` 为 `access_failed` / `abstract_only`）。
- **文献证据（`evidence.json`）**：共 **40 条**逐字摘录证据，全部回溯至 `sources.json` 原文 `excerpt_id` 与具体位置。
- **变更记录（`changes.json`）**：共 **8 条**结构化变更记录，完整覆盖 `CR-01` 至 `CR-06` 及旧表 `TERM-007`/`TERM-006` 补证。

## 2. 逐项请求响应与关键修订

1. **`CR-01` 核对孔容对应（`TERM-005`）**：确认旧表将“总孔容”对应为“micropore volume”属于 `concept_mismatch`。依据 `SRC-ZH-01`（`EX-ZH01-03`、`EX-ZH01-05`、`EX-ZH01-02`）与 `SRC-EN-01/02`，将英文修正为 `pore volume`，在定义与使用边界中严格区分总孔容（`Vt`）与微孔孔容（`Vmicro / micropore volume`）、介孔孔容（`Vmeso / mesopore volume`），并拆离原不匹配的 `EV-LEG-008`。
2. **`CR-02` 合并重复词形（`TERM-003` → `TERM-002`）**：依据 `SRC-ZH-02` 同篇混用“介孔”与“中孔”（`EX-ZH02-02`、`EX-ZH02-03`）且均对应 `mesopore`，将 `TERM-003`（中孔）并入 `TERM-002`（介孔）的 `aliases`，并将 `EV-LEG-005` 转移至 `TERM-002`，在 `changes.json` 保留完整合并去向与前后快照。
3. **`CR-03` 处理同一论文的不同入口（`SRC-EN-01` 与 `SRC-EN-01-DUP`）**：核实二者共享 `work_id=W-THOMMES-2018`、相同标题、作者与 DOI（`10.1016/j.eng.2018.06.001`），在 `sources.json` 标记 `SRC-EN-01` 为主入口、`SRC-EN-01-DUP` 为元数据重复入口，去重计为 1 篇独立文献（总计 6 篇）。
4. **`CR-04` 核对孔宽边界（`TERM-001`、`TERM-002`）**：逐条核查离线材料，确认除 `IV(a)` 型等温线中较大介孔出现回滞环的临界孔宽（`> 4 nm`，`EX-EN01-04` / `EX-ZH02-02`）外，已获取全文均未直接给出 IUPAC 正式微孔/介孔/大孔数值上下界。未凭记忆补写，已在 `TERM-001` 与 `TERM-002` 的 `usage_boundary` 及 `pending.json`（`PV-001`）中显式标注待核验。
5. **`CR-05` 新增条目“回滞环”（`TERM-008`）**：结合 `SRC-ZH-01/02/03` 与 `SRC-EN-01/02` 共 5 篇独立全文证据，完成定义、同义词形（`滞后回线`、`迟滞回路`、`hysteresis`）、IUPAC 分类（H2(a)/H2(b)/H3/H4）及毛细凝聚边界（`> 4 nm`，`P/P0 ≥ ca. 0.4`）核验，正式收录为 `TERM-008`。
6. **`CR-06` 评估未取得全文的影响（`SRC-EN-03`）**：`SRC-EN-03`（IUPAC 2015 报告）因出版商反爬挑战且无 OA 全文仅获 2 句摘要，导致 IUPAC 正式孔宽数值分界（`PV-001`）与微孔材料 BET 一致性准则（`PV-002`）无法直接核验。按要求不编造引文，也不静默删除既有有效条目（`TERM-001`、`TERM-002`、`TERM-004`），而通过边界说明与待核验记录保持透明。
7. **旧表遗留项补证（`TERM-007`、`TERM-006`）**：为旧表无文献证据的 `TERM-007`（吸附等温线）补齐 `SRC-ZH-02` 中英关键词对照（`EX-ZH02-05`/`06`）及 77 K 测定语境（`EX-ZH02-01`、`EX-EN02-06`）等 6 条证据；为 `TERM-006`（孔径分布）补充 BJH 低估风险、DFT 方法与吸附支选择边界证据。

## 3. 未完成部分与已知限制

- 因离线运行且 `SRC-EN-03`（IUPAC 2015）全文 `access_failed`，微孔/介孔/大孔的 IUPAC 正式纳米数值边界与微孔材料 BET 一致性准则细则尚未完成原文逐字核验（已登记于 `pending.json` 的 `pending_verifications`）。
- 本轮无人工改动（`actor=agent`），原始输出即最终输出。
