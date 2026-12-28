# S01（audit 模式）运行摘要

- **案例**：自建验证集｜术语积累成果（提交表评审）
- **状态**：`completed`（离线运行，`network_used=false`，无人工修订）
- **来源统计**：`sources.json` 共 7 条来源记录，按 `work_id` 去重后为 **6 篇独立文献**（`SRC-EN-01` 与 `SRC-EN-01-DUP` 共享 `W-THOMMES-2018`），其中 1 篇（`SRC-EN-03`）全文 `access_failed`（仅读摘要）。
- **术语审计结果（原旧表 7 条）**：
  - 核验保留并收录（`terms.json`）：**4 条**（`TERM-001` 微孔、`TERM-002` 介孔、`TERM-004` BET比表面积、`TERM-006` 孔径分布）；
  - 重复词形归并：**1 条**（`TERM-003` 中孔 → 并入 `TERM-002` 介孔的 `aliases`，已在 `changes.json` 记录 `merge_into`）；
  - 转入待补证（`pending.json`）：**2 条**（`TERM-005` 总孔容/micropore volume 存在 `concept_mismatch`；`TERM-007` 吸附等温线在旧表中 `missing` 学术文献证据）。
- **未完成与限制**：因 `SRC-EN-03` 全文 `access_failed`，微孔/介孔精确数值孔宽边界暂未直接核实，已在 `usage_boundary` 如实标注。
