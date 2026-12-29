# S03（maintain 模式）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：7
- **待补证条目数（`pending.json`）**：2
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：31
- **变更记录数（`changes.json`）**：12
- **变更请求覆盖率**：100.0%
<!-- stats:end -->

## 1. 变更请求逐项执行结果（覆盖率 100%）

| 请求 ID | 类型 | 处置结果 | 对应变更记录 |
|---|---|---|---|
| `CR-01` | `verify_bilingual_mapping` | 确认旧表 `TERM-005`（总孔容 / `micropore volume`）存在 `concept_mismatch`，修正为 `孔容 / pore volume`，保留“总孔容”和 `Vt` 为别名，明确区分 `Vt`、`Vmicro` 与 `Vmeso` 边界。 | `CHG-001` |
| `CR-02` | `merge_duplicate` | 确认 `TERM-003`（中孔 / `mesopore`）与 `TERM-002`（介孔 / `mesopore`）在 `SRC-ZH-02` 同节混用，已将“中孔”及证据 `EV-LEG-005` 并入 `TERM-002`，保留合并去向记录。 | `CHG-002` |
| `CR-03` | `deduplicate_source_work` | 核实 `SRC-EN-01`（OSTI 全文）与 `SRC-EN-01-DUP`（DOI 元数据页）同属 `work_id=W-THOMMES-2018`，按独立文献去重后计为 7 条来源条目 / 6 篇独立文献。 | `CHG-003` |
| `CR-04` | `verify_boundary` | 核查离线全文未包含 IUPAC 正式数值孔宽分界，清理 `TERM-001`、`TERM-002` 中未核实的数字占位表述，保留已实证的 `P/P0 < 0.015` 与 `> 4 nm` 条件，并将正式孔宽分界核验新建入 `pending.json`（`TERM-009`）。 | `CHG-004`、`CHG-005`、`CHG-006` |
| `CR-05` | `add_term` | 经 4 篇独立全文核验中英用法、定义与边界后，正式新增收录 `TERM-008`（回滞环 / `hysteresis loop`，别名含“滞后回线”“迟滞回路”）。 | `CHG-007` |
| `CR-06` | `assess_access_limitation` | 评估 `SRC-EN-03`（Thommes et al. 2015，`access_failed` / `abstract_only`）影响：保留具备其他全文充分支撑的既有条目（`TERM-001`、`TERM-002`、`TERM-004` 等），未编造原文引文，并将 `TERM-009`（IUPAC 孔宽数值分类界限）与 `TERM-010`（BET 一致性准则）列入 `pending.json`。 | `CHG-008`、`CHG-009`、`CHG-010` |

## 2. 例行核验与补证

- **补证去缺（`TERM-007` 吸附等温线 / `adsorption isotherm`）**：为旧表无文献证据的条目补充 `SRC-ZH-02`（中英文关键词对齐与 77 K N2 测定描述）及 `SRC-EN-02`（图题）共 4 条证据（`CHG-012`）。
- **边界实证清理（`TERM-006` 孔径分布 / `pore size distribution`）**：移除离线摘录中未出现的“QSDFT”表述，补充 `SRC-EN-01` 关于 BJH 低估达 30% 及吸附支选择的边界证据（`CHG-011`）。

## 3. 待补证与受限说明

- **待补证条目（`pending.json`，共 2 条）**：`TERM-009`（IUPAC 孔宽数值分类界限）与 `TERM-010`（BET 一致性准则），均因 `SRC-EN-03` 状态为 `access_failed`（`read_scope="abstract_only"`）而暂缓定论。
- **暂缓候选**：无；当前正式收录 7 条，恰好符合 `target_term_count = 7` 的范围控制要求。
- **修订说明**：原始输出即最终输出，无人工修订；全部术语已将 `review_status` 更新为 `self_checked`。
