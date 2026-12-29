# S01（mode=audit）审核总结

## 1. 任务与执行概况

- **案例与模式**：`S01`（`mode=audit`，轮次 `r1`），领域为「材料科学｜多孔材料的气体吸附与孔结构表征」，严格基于离线输入材料完成，未联网检索，无人工改动（原始输出即最终输出）。
- **审核结果统计**：
  - 旧表输入：7 条（`TERM-001`–`TERM-007`）
  - **正式收录（`terms.json`）**：**6 条**（符合 `target_term_count = 6`）
  - **待补证（`pending.json`）**：**0 条**
  - **合并归并**：**1 条**（`TERM-003`「中孔」合并入 `TERM-002`「介孔」）
  - **证据条目（`evidence.json`）**：**32 条**（保留有效旧证据 9 条、移除错配旧证据 `EV-LEG-008` 1 条、新增补证/边界证据 23 条）
  - **变更记录（`changes.json`）**：**6 条**

## 2. 来源核查与去重

- 共计 7 条来源条目，按 `work_id` 去重后对应 **6 篇独立文献**：
  - **全文可及（5 篇）**：`SRC-EN-01`（`W-THOMMES-2018`）、`SRC-EN-02`（`W-PMC13695153`）、`SRC-ZH-01`（`W-LIU-2024`）、`SRC-ZH-02`（`W-FAN-2025`）、`SRC-ZH-03`（`W-CAO-2015`）。
  - **同论文重复入口（1 条）**：`SRC-EN-01-DUP`（`read_scope=metadata_only`）与 `SRC-EN-01` 同属 `W-THOMMES-2018`，已去重不重复计数。
  - **访问受限（1 篇）**：`SRC-EN-03`（`W-IUPAC-2015`）状态为 `access_failed`（`read_scope=abstract_only`），未引用其未读取的全文内容，相关孔宽数值边界限制已在各术语 `usage_boundary` 中注明。

## 3. 逐条审核与关键修订

1. **`TERM-001`（微孔 / micropore）**：保留收录。补充 `EX-EN01-15`、`EX-ZH01-06` 对 IUPAC I(a)/I(b) 型等温线的对应证据，清理未在摘录中出现的别名「微孔孔道」，注明 2 nm 阈值需待 IUPAC 2015 全文核验。
2. **`TERM-002`（介孔 / mesopore）← 合并 `TERM-003`（中孔）**：`SRC-ZH-02` 同篇混用「介孔」与「中孔」（`EX-ZH02-02`、`EX-ZH02-03`），且中英文关键词（`EX-ZH02-05` 与 `EX-ZH02-06`）证实「介孔」与 `mesoporous` 对应。将 `TERM-003` 合并入 `TERM-002`，保留「中孔」于 `aliases`，原证据 `EV-LEG-005` 改挂 `TERM-002`，并补充 `> 4 nm` 毛细凝聚回滞证据（`EX-EN01-04`）。
3. **`TERM-004`（BET比表面积 / BET surface area）**：保留收录。补充经典压力区间 `P/P0 = 0.05–0.3`（`EX-EN01-11`）、`0.05~0.35`（`EX-ZH03-01`）、含微孔材料仅作表观 `BET area` 的限制（`EX-EN01-07`）及别名 `BET specific surface area`（`EX-EN02-06`）。
4. **`TERM-005`（孔容 / pore volume，原旧表「总孔容 / micropore volume」）**：**关键概念错配修正**。旧表将「总孔容」误对应为 `micropore volume` 且 `EV-LEG-008`（`EX-EN02-02`）仅涉及微孔孔容；核查 `SRC-ZH-01` 双语表题（`EX-ZH01-03`：`孔容` ↔ `pore volume`）与表 1 分列（`EX-ZH01-05`：`Vt = Vmicro + Vmeso`）及 `EX-EN01-09` 后，移除错配证据 `EV-LEG-008`，将主词规范修订为「孔容 / pore volume」，保留 `Vt` 与 `pore volumes` 为别名，并注明「total pore volume」未在当前离线摘录中逐字出现。
5. **`TERM-006`（孔径分布 / pore size distribution）**：保留收录。补充 `EX-EN01-14`（DFT）、`EX-EN01-13`（BJH 低估可达 30%）、`EX-EN01-18`（孔道阻塞/空化时须选用吸附支）与 `EX-EN02-07`（NLDFT），清理摘录中未出现的「QSDFT」与旧别名「PSD」「pore-size distribution」。
6. **`TERM-007`（吸附等温线 / adsorption isotherm）**：**缺证补证并转正**。解除旧表仅有口头笔记、无学术文献证据的问题，依据 `SRC-ZH-02` 中英文关键词对照（`EX-ZH02-05`/`06`）及 `EX-ZH02-01`、`EX-EN02-06`、`EX-EN01-01`、`EX-ZH01-06` 全文用法完成补证。

## 4. 已知限制与未完成部分

- **未完成外部全文核验**：`SRC-EN-03`（IUPAC 2015 技术报告）因 `access_failed` 仅能读取公开摘要，微孔（< 2 nm）与介孔（2–50 nm）的官方原文孔宽界定及标准术语原文定义尚待后续可访问全文时补充。
- **离线运行边界**：本次任务严格在离线材料范围内完成，未检索外部数据库。
