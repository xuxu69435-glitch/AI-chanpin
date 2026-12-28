# S02（build 模式）运行摘要

- **案例**：自建验证集｜Skill 建表能力（公开任务复跑）
- **状态**：`completed`（离线建表，`network_used=false`，无人工修订）
- **来源统计**：`sources.json` 共 7 条来源记录，按 `work_id` 去重后为 **6 篇独立文献**（`SRC-EN-01` 与 `SRC-EN-01-DUP` 共享 `W-THOMMES-2018`），其中 1 篇（`SRC-EN-03`）仅读摘要（全文 `access_failed`）。
- **建表结果（目标 6 条）**：
  - 正式收录（`terms.json`）：**6 条**（`BTERM-001` 微孔、`BTERM-002` 介孔、`BTERM-003` BET比表面积、`BTERM-004` 孔容、`BTERM-005` 孔径分布、`BTERM-006` 吸附等温线），均附可核查中英原文短引文；
  - 待补证（`pending.json`）：**1 条**（`BTERM-P01` 大孔 / macropore，因离线材料缺少中文对应摘录且 `SRC-EN-03` 全文 `access_failed` 无法核验 > 50 nm 数值下界）；
  - 变更记录（`changes.json`）：建新表模式为空数组 `[]`。
- **未完成与限制**：离线模式未发起外部联网检索；精确 IUPAC 孔宽数值分界需待取得标准原文后补充核验。
