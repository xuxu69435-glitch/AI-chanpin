# S02（build 模式）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：6
- **待补证条目数（`pending.json`）**：2
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：23
- **变更记录数（`changes.json`）**：0
- **变更请求覆盖率**：N/A（非 maintain 模式）
<!-- stats:end -->

## 1. 建表结果（`target_term_count = 6`）

- **正式收录（`terms.json`）**：**6 条**（`BTERM-001` 微孔、`BTERM-002` 介孔、`BTERM-003` BET比表面积、`BTERM-004` 孔容、`BTERM-005` 孔径分布、`BTERM-006` 吸附等温线），精准遵守 `target_term_count=6` 范围上限，全部完成逐条自检（`review_status="self_checked"`）；
- **待补证（`pending.json`）**：**2 条**（`BTERM-P01` IUPAC孔宽数值分类界限因 `SRC-EN-03` 全文 `access_failed`；`BTERM-P02` `cavitation` 因离线中文文献 `missing` 中文对应实证）；
- **变更记录（`changes.json`）**：建新表模式无旧表修订，为空数组 `[]`。

## 2. 暂缓候选（遵守 `target_term_count = 6` 范围控制）

离线材料 `sources.json`（v1.1.0）中还包含以下证据充分但超出本次 6 条目标范围的合格候选，暂缓收录并已在累计术语库 `runs/L01/` 中完整建条：
- **回滞环 / hysteresis loop**（中英多篇全文支撑）；
- **大孔 / macropore**、**毛细凝聚 / capillary condensation**、**BJH法 / BJH method**、**密度泛函理论法 / DFT method** 等（见 `runs/L01/terms.json`）。

## 3. 未完成与限制

- 离线模式（`network_used=false`）未发起外部联网检索；`SRC-EN-01` 与 `SRC-EN-01-DUP` 共享 `W-THOMMES-2018`（7 条记录对应 6 篇独立文献）；`SRC-EN-03` 全文受限已如实隔离。
