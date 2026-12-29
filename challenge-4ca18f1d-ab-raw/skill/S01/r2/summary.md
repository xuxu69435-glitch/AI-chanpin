# S01（audit 模式）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：4
- **待补证条目数（`pending.json`）**：3
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：22
- **变更记录数（`changes.json`）**：10
- **变更请求覆盖率**：N/A（非 maintain 模式）
<!-- stats:end -->

## 1. 旧表审计结论与处置总览

本次严格依据 `writing25-input@1.0` 契约与 `offline_materials_only` 约束，对 `S01` 自建旧表（`existing-library.json`，共 7 条）及既有证据（`existing-evidence.json`，共 10 条）逐条核验，全部整理条目均已完成自检（`review_status="self_checked"`；注：`collected` 与 `self_checked` 均仅表示整理者核验状态，不代表第三方评审最终结论）。

| 旧表 ID | 中文 / 英文 | 审计发现问题 (`issue_type`) | 最终处置 | 关键依据 |
|---|---|---|---|---|
| `TERM-001` | 微孔 / micropore | `boundary` | 保留收录（更新边界与证据） | 移除未获本包全文核验的 `2 nm` 上限表述；保留并补充 `SRC-EN-01`（`EX-EN01-01`、`EX-EN01-02`）与 `SRC-ZH-01`（`EX-ZH01-01`、`EX-ZH01-06`）。 |
| `TERM-002` | 介孔 / mesopore | `boundary` / 合并接收端 | 保留收录（吸收 `TERM-003` 并更新边界） | 接收 `TERM-003` 别名 `"中孔"` 与 `EV-LEG-005`；补充 `EX-EN01-04`（`> 4 nm` 回滞临界）；移除未核验的 `2-50 nm` 上下界。 |
| `TERM-003` | 中孔 / mesopore | `duplicate` | 合并至 `TERM-002` | `SRC-ZH-02` 同节混用“介孔”（p.4）与“中孔”（p.5），均指向 `mesopore`，按规范词形归并并保留可追溯记录。 |
| `TERM-004` | BET比表面积 / BET surface area | `boundary` | 保留收录（补强证据） | `SRC-ZH-01` 表 1 中英对照表题直接核验；补充 `EX-EN01-07`（微孔表观 `BET area`）、`EX-EN01-11` 与 `EX-ZH03-01` 经典压力区依据。 |
| `TERM-005` | 总孔容 / micropore volume | `concept_mismatch` | 移入 `pending.json` | 旧表引文 `EV-LEG-008` 仅指 `micropore volume`；`SRC-ZH-01` 表 1（`EX-ZH01-03`、`EX-ZH01-05`）明确“孔容 / pore volume”分列 `Vt`（总孔容）、`Vmicro`、`Vmeso`，属概念错配。 |
| `TERM-006` | 孔径分布 / pore size distribution | `boundary` | 保留收录（修订边界与补证） | 删除离线材料未提及的 `QSDFT`；补充 `EX-EN01-13`（BJH 可低估 30%）、`EX-EN01-14`（DFT）、`EX-EN02-07`（NLDFT）及 `EX-EN01-18`（吸附/脱附支选择）。 |
| `TERM-007` | 吸附等温线 / adsorption isotherm | `missing_source` | 移入 `pending.json` | 旧表仅凭个人实验笔记收录（`evidence_ids=[]`），缺少可回查学术短引文与定位，按 `audit` 规则转入待补证。 |
| `TERM-008`（新增待补证） | IUPAC 孔宽数值分类界限 / IUPAC pore-width classification boundaries | `access_limitation` | 单列至 `pending.json` | 依赖 `SRC-EN-03`（Thommes et al., 2015），因 `access_failed` 仅可读 OpenAlex 公开摘要，严禁凭记忆补写数值上下界。 |

## 2. 来源去重与数量控制说明

- **同文去重（`work_id`）**：`sources.json` 共 7 条来源条目，其中 `SRC-EN-01`（OSTI OA PDF）与 `SRC-EN-01-DUP`（DOI 落地页，`metadata_only`）同属 `work_id=W-THOMMES-2018`，已登记 `deduplicate_source`，独立文献实为 **6 篇**。
- **数量控制与不凑数原则**：`target_term_count=6` 作为范围上限；旧表 7 条经合并（1 条）与转待补证（2 条）后，正式收录 **4 条**（≤ 6，无溢出「暂缓候选」），未为凑足目标数量而编造或强行保留不合格条目。

## 3. 未完成部分与受限说明

- `SRC-EN-03`（`W-IUPAC-2015`）因出版商 HTTP 202 反爬且无开放获取全文，`access_status="access_failed"`、`read_scope="abstract_only"`，导致微孔/介孔/大孔具体纳米上下界与 BET 一致性准则暂无法从本包材料核验（已在 `TERM-001`、`TERM-002` 中剔除未核验数值并单列 `TERM-008`）。
- `TERM-005`（概念错配修正）与 `TERM-007`（学术来源补证）需在后续 `maintain` 流程中依据对应文献摘录完成修订与转正。
- 本次运行未使用外部网络（`network_used=false`），原始输出即最终输出，无人工修订。
