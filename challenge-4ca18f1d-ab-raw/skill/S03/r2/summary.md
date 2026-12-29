# S03（maintain 模式）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：7
- **待补证条目数（`pending.json`）**：2
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：33
- **变更记录数（`changes.json`）**：12
- **变更请求覆盖率**：100.0%
<!-- stats:end -->

## 搜集范围与来源限制说明

- 离线搜集范围（offline_materials_only）：仅使用本地提供的 7 条来源记录（按 work_id 去重后 6 篇独立文献；source-cards 与 sources.json 同源不重复计数），未执行外部联网检索。
- 来源声明（依 provenance）：输入旧表为场景模拟/待审材料，仅作核验与维护输入，不冒充整理者既有真实积累成果。
- 受限来源 SRC-EN-03：access_status=access_failed（read_scope=abstract_only），严禁宣称 full_text 或凭记忆编造未见正文标准数值。

## 关键核验与修订结论

- **请求 100% 覆盖与术语库更新（`maintain` 模式）**：在旧表 7 条基础上完成 `CR-01` 至 `CR-06` 全部 6 项变更请求及 `TERM-007` 补证，正式收录 **7 条**（`TERM-001`、`TERM-002`、`TERM-004`、`TERM-005`、`TERM-006`、`TERM-007`、`TERM-008`），待补证 **2 条**（`TERM-P01`、`TERM-P02`）。
- **概念错配修正（`CR-01`）**：将 `TERM-005` 由错误配对 `总孔容 / micropore volume` 修订为 `孔容 / pore volume`（将 `总孔容`、`total pore volume`、`Vt` 收入 `aliases`），并依据 `SRC-ZH-01` 表 1 与 `SRC-EN-02` 明确区分 `Vt`（总孔容）、`Vmicro`（微孔孔容）与 `Vmeso`（介孔孔容）。
- **重复词形归并（`CR-02`）**：确认 `TERM-003`（`中孔 / mesopore`）与 `TERM-002`（`介孔 / mesopore`）同义，将 `中孔` 并入 `TERM-002` 的 `aliases`，并在 `changes.json` 保留 `target_id="TERM-003"`、`merge_into="TERM-002"` 的完整变更轨迹。
- **同文多入口去重（`CR-03`）**：核实 `SRC-EN-01`（OSTI 全文）与 `SRC-EN-01-DUP`（DOI 落地页）共享 `work_id=W-THOMMES-2018`，且配套 `source-cards/` 与 `sources.json` 同源；总计 7 条来源记录对应 **6 篇独立文献**（其中 5 篇全文可用，1 篇仅摘要）。
- **新增条目与补证（`CR-05` & `TERM-007`）**：依据 `SRC-EN-01/02` 与 `SRC-ZH-01/02/03` 新增 `TERM-008`（`回滞环 / hysteresis loop`，含别名 `迟滞回路`、`滞后回线` 及 `> 4 nm` 毛细凝聚边界）；同时为旧表缺证条目 `TERM-007`（`吸附等温线 / adsorption isotherm`）补齐双语关键词对照与 77 K N2 吸—脱附实验证据。
- **访问受限评估与孔宽边界隔离（`CR-04`、`CR-06`）**：`SRC-EN-03`（Thommes et al. 2015 IUPAC 报告）因出版商反爬返回 HTTP 202 且无 OA 全文，状态为 `access_failed`（仅公开摘要）。未凭记忆编造 IUPAC 正式孔宽数值界限或 BET 一致性准则条文，已将二者隔离至 `pending.json`（`TERM-P01`、`TERM-P02`），同时保留由其他全文充分支撑的既有有效条目。

## 暂缓候选（遵守 target_term_count 范围控制）

- **大孔 / macropore**（`SRC-EN-01` `EX-EN01-01`、`SRC-EN-02` `EX-EN02-03`、`SRC-ZH-03` `EX-ZH03-04`）：具备中英文材料支撑，因严格遵守 `target_term_count = 7` 范围控制暂缓正式建条。
- **毛细凝聚 / capillary condensation**（`SRC-EN-01` `EX-EN01-03/10`、`SRC-ZH-03` `EX-ZH03-04`）：具备机理与双语语境证据，暂作为 `TERM-002` 与 `TERM-008` 边界说明的关联概念，暂缓独立建条。
- **微孔孔容 / micropore volume**（`SRC-EN-02` `EX-EN02-02/04`、`SRC-ZH-01` `EX-ZH01-05`）：已在 `TERM-005` 定义与使用边界中作为 `Vmicro` 明确区分，为控制主表规模暂缓单列。
