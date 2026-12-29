# S01（audit 模式）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：4
- **待补证条目数（`pending.json`）**：3
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：17
- **变更记录数（`changes.json`）**：9
- **变更请求覆盖率**：N/A（非 maintain 模式）
<!-- stats:end -->

## 搜集范围与来源限制说明

- 离线搜集范围（offline_materials_only）：仅使用本地提供的 7 条来源记录（按 work_id 去重后 6 篇独立文献；source-cards 与 sources.json 同源不重复计数），未执行外部联网检索。
- 来源声明（依 provenance）：输入旧表为场景模拟/待审材料，仅作核验与维护输入，不冒充整理者既有真实积累成果。
- 受限来源 SRC-EN-03：access_status=access_failed（read_scope=abstract_only），严禁宣称 full_text 或凭记忆编造未见正文标准数值。

## 审查结论与关键修订

本次依据离线材料（7 条来源条目，按 `work_id` 去重为 6 篇独立文献；其中 `SRC-EN-03` 因出版商 HTTP 202 反爬仅获摘要，`access_status=access_failed`）对旧表 7 条模拟条目完成逐条 `audit` 核查：

1. **正式保留与边界加固（4 条）**：`TERM-001`（微孔 / micropore）、`TERM-002`（介孔 / mesopore）、`TERM-004`（BET比表面积 / BET surface area）与 `TERM-006`（孔径分布 / pore size distribution）均有可用全文的中英文直接证据支撑。修订中移除了 `TERM-001`、`TERM-002` 原边界中未在当前离线原文实证的记忆数值（`2 nm`、`2-50 nm`），仅保留原文实证的 `> 4 nm` 滞后临界值，并补充 `EX-EN01-07`、`EX-EN01-11`、`EX-EN01-13`、`EX-EN01-14`、`EX-EN01-15` 等直接依据。
2. **重复词形可追溯合并（1 组）**：依据 `SRC-ZH-02`（`EX-ZH02-02`、`EX-ZH02-03`）同篇混用“介孔”与“中孔”指代 `mesopore`，将 `TERM-003`（中孔）合并至 `TERM-002` 的 `aliases`，并在 `changes.json` 完整记录 `merge_into` 与前后快照。
3. **概念错配与缺证转待补证（2 条）**：`TERM-005`（总孔容 / micropore volume）存在整体概念误配局部子概念的 `concept_mismatch`；`TERM-007`（吸附等温线 / adsorption isotherm）在旧表中 `evidence_ids=[]` 属 `missing` 缺陷。二者均保留稳定 ID 移入 `pending.json`。
4. **访问受限隔离（1 条新增待补证）**：因 `SRC-EN-03`（IUPAC 2015）未取得全文，将“IUPAC 数值孔宽分类界限”单列为 `TERM-P01` 收入 `pending.json`（`access_failed`），同时不因该文献受限而删除由其他全文充分支撑的 `TERM-001`、`TERM-002`。
5. **数量说明**：正式收录 4 条（低于 `target_term_count=6`），系因 `audit` 模式严格剔除重复条、错配条与无证旧笔记且不编造凑数；若后续进入维护扩充阶段，离线语料中另有 `大孔 / macropore`、`回滞环 / hysteresis loop`、`物理吸附 / physisorption` 等具原文支撑的候选词可评估纳入。

## 暂缓候选（遵守 target_term_count 范围控制）

- **大孔 / macropore**：`SRC-EN-01`（`EX-EN01-01`、`EX-EN01-11`）、`SRC-EN-02`（`EX-EN02-03`）及 `SRC-ZH-03`（`EX-ZH03-04`）均含相关语境，旧表未收录，可留待后续建表或维护阶段补入。
- **回滞环 / hysteresis loop（滞后回线）**：`SRC-EN-01`（`EX-EN01-04`、`EX-EN01-05`、`EX-EN01-10`、`EX-EN01-16`）与 `SRC-ZH-01/02/03` 均有直接论述，旧表未收录，可留待维护阶段增补。
