# S03（maintain 模式）运行摘要

- **案例**：自建验证集｜证据与维护能力（来源核查与更新验证）
- **状态**：`completed`（离线维护，`network_used=false`，无人工修订）
- **来源统计**：`sources.json` 共 7 条来源记录，按 `work_id` 去重后为 **6 篇独立文献**（`SRC-EN-01` 与 `SRC-EN-01-DUP` 共享 `W-THOMMES-2018`），其中 `SRC-EN-03` 全文 `access_failed`（`read_scope=abstract_only`）。
- **术语库维护结果（本目录即为当前最新积累的术语库）**：
  - 正式收录（`terms.json`）：**7 条**（`TERM-001` 微孔、`TERM-002` 介孔、`TERM-004` BET比表面积、`TERM-005` 孔容、`TERM-006` 孔径分布、`TERM-007` 吸附等温线、`TERM-008` 回滞环）；
  - 待补证（`pending.json`）：**1 条**（`TERM-P01` IUPAC 孔宽数值分类界限，因 `SRC-EN-03` 全文 `access_failed`）；
  - 变更记录（`changes.json`）：**7 条**，完整覆盖全部 6 项 `change-requests.json`（CR-01 至 CR-06）及 `TERM-007` 学术证据补齐。
- **6 项维护请求响应摘要**：
  1. `CR-01`：修复 `TERM-005` 的 `concept_mismatch`，修正为“孔容 / pore volume”并区分 `Vt`/`Vmicro`/`Vmeso`；
  2. `CR-02`：将 `TERM-003`（中孔）合并至 `TERM-002`（介孔）的 `aliases`，记录 `merge_into`；
  3. `CR-03`：识别并去重同一论文不同入口 `SRC-EN-01` 与 `SRC-EN-01-DUP`（共享 `W-THOMMES-2018`）；
  4. `CR-04`：核查孔宽边界，仅确认 > 4 nm 介孔回滞临界值，未编造 IUPAC `< 2 nm` / `2–50 nm` / `> 50 nm` 原文引证并记入 `TERM-P01`；
  5. `CR-05`：新增收录 `TERM-008`（回滞环 / hysteresis loop，含别名“滞后环 / 迟滞回路”）；
  6. `CR-06`：评估 `SRC-EN-03` 未取得全文的影响，未编造引文且未静默删除既有有效条目。
