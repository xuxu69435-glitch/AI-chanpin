# S01（audit 模式）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：4
- **待补证条目数（`pending.json`）**：2
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：15
- **变更记录数（`changes.json`）**：9
- **变更请求覆盖率**：N/A（非 maintain 模式）
<!-- stats:end -->

## 审计结论（原旧表 7 条）

- **核验保留并收录（`terms.json`）**：**4 条**（`TERM-001` 微孔、`TERM-002` 介孔、`TERM-004` BET比表面积、`TERM-006` 孔径分布），均已逐条核验并标为 `review_status="self_checked"`；
- **重复词形归并**：`TERM-003`（中孔）→ 并入 `TERM-002`（介孔）的 `aliases`，在 `changes.json` 记录 `merge_into`、`issue_type="duplicate"` 与 `basis`；
- **转入待补证（`pending.json`）**：**2 条**——`TERM-005`（`concept_mismatch`：总孔容误配 `micropore volume`）与 `TERM-007`（`missing_source`：旧表无学术来源）；
- **同文去重与受限来源**：`SRC-EN-01` 与 `SRC-EN-01-DUP` 共享 `W-THOMMES-2018`（7 条记录对应 6 篇独立文献）；`SRC-EN-03` 全文 `access_failed`（仅读 OpenAlex 摘要），微孔/介孔精确数值孔宽边界未凭记忆补写。
