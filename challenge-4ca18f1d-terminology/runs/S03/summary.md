# S03（maintain 模式）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：7
- **待补证条目数（`pending.json`）**：1
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：28
- **变更记录数（`changes.json`）**：10
- **变更请求覆盖率**：100.0%
<!-- stats:end -->

## 1. 6 项维护请求（CR-01 至 CR-06）响应摘要

1. `CR-01`：修复 `TERM-005` 的 `concept_mismatch`，修正为“孔容 / pore volume”并明确区分 `Vt`、`Vmicro`、`Vmeso`；
2. `CR-02`：将 `TERM-003`（中孔）合并至 `TERM-002`（介孔）的 `aliases`，记录 `merge_into` 且不静默删除；
3. `CR-03`：识别并去重同一论文不同入口 `SRC-EN-01` 与 `SRC-EN-01-DUP`（共享 `W-THOMMES-2018`，7 条来源对应 6 篇独立文献）；
4. `CR-04`：核查 `TERM-001` 与 `TERM-002` 孔宽边界，仅确认 > 4 nm 介孔回滞临界值，未凭记忆补写 IUPAC `< 2 nm` / `2–50 nm` / `> 50 nm` 数值分界并登记 `TERM-P01`；
5. `CR-05`：新增收录 `TERM-008`（回滞环 / hysteresis loop，含别名“滞后环 / 迟滞回路”）；
6. `CR-06`：评估 `SRC-EN-03` 未取得全文（`access_failed`）的影响，隔离至 `TERM-P01`，未编造引文且未静默删除既有有效条目。

## 2. 其他维护修订

- 补齐 `TERM-007`（吸附等温线）旧表缺失的学术证据链，保留稳定 ID `TERM-007`；
- 全部收录与待补证条目均已逐条核验并标为 `review_status="self_checked"`；进一步扩充至 24 条的累计术语库见 `runs/L01/`。
