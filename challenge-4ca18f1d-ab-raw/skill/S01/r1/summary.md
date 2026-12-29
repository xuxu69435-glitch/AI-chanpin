# S01（audit 模式）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：4
- **待补证条目数（`pending.json`）**：3
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：15
- **变更记录数（`changes.json`）**：9
- **变更请求覆盖率**：N/A（非 maintain 模式）
<!-- stats:end -->

## 搜集范围与来源限制说明

- 离线搜集范围（offline_materials_only）：仅使用本地提供的 7 条来源记录（按 work_id 去重后 6 篇独立文献；source-cards 与 sources.json 同源不重复计数），未执行外部联网检索。
- 来源声明（依 provenance）：输入旧表为场景模拟/待审材料，仅作核验与维护输入，不冒充整理者既有真实积累成果。
- 受限来源 SRC-EN-03：access_status=access_failed（read_scope=abstract_only），严禁宣称 full_text 或凭记忆编造未见正文标准数值。

## 关键核验与修订结论

- **旧表审查概览**：对自建模拟旧表（`0.9.0-selfbuilt-legacy`）共 7 条初始条目逐条核验，最终正式收录 **4 条**（`TERM-001` 微孔、`TERM-002` 介孔、`TERM-004` BET比表面积、`TERM-006` 孔径分布），合并 **1 条**重复词形（`TERM-003` 中孔 → `TERM-002`），转入待补证表 **2 条**既有条目（`TERM-005` 概念错配、`TERM-007` 缺文献证据），并针对访问受限的核心标准源新增 **1 条**待补证项（`TERM-P01` IUPAC 孔宽数值界限）。正式收录 4 条 ≤ `target_term_count=6`，遵循范围控制且不编造凑数。
- **来源去重与访问受限**：`sources.json` 共 7 条记录，按 `work_id` 去重后为 **6 篇独立文献**（`SRC-EN-01` 与 `SRC-EN-01-DUP` 同属 `W-THOMMES-2018`；`source-cards/cards.md` 为同源说明卡不重复计篇）。`SRC-EN-03`（Thommes et al. 2015）因出版商反爬呈 `access_failed`（`read_scope=abstract_only`），未凭记忆补写 IUPAC 精确孔宽数值界限，亦未因该篇受限而静默删除由其他全文充分支撑的有效条目。
- **概念错配与缺证据处置**：`TERM-005`（总孔容 / micropore volume）存在典型宽窄概念错配（`concept_mismatch`），已移入 `pending.json` 待后续维护拆分为 `孔容 / pore volume（Vt）` 与 `微孔孔容 / micropore volume（Vmicro）`；`TERM-007`（吸附等温线 / adsorption isotherm）因旧表无学术引文（`missing`）移入 `pending.json`（注：离线来源 `SRC-ZH-02` 与 `SRC-EN-01` 已具相关材料，可在后续 `maintain` 阶段完成补证）。
- **状态与未人工修订声明**：所有正式与待补证条目均完成整理者自检（`review_status=self_checked`），不冒充第三方评审结论；本轮严格离线执行（`network_used=false`），原始输出即最终输出，无人工修订。

## 暂缓候选（遵守 target_term_count 范围控制）

- **大孔 / macropore**（`SRC-EN-01/EX-EN01-01`、`SRC-EN-02/EX-EN02-03`）：文献中已出现与 II 型等温线及外部扩散通道相关描述，本次 `audit` 聚焦既有 7 条旧表审查，暂不越界扩收。
- **滞后回线 / hysteresis loop**（`SRC-EN-01/EX-EN01-05`、`SRC-ZH-03/EX-ZH03-05`）：文献中已出现 H2(a)/H2(b)/H3 型滞后回线用法，留待后续扩充维护阶段评估收录。
