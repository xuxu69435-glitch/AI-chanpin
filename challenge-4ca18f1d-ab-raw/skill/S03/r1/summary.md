# S03（maintain 模式）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：7
- **待补证条目数（`pending.json`）**：2
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：35
- **变更记录数（`changes.json`）**：11
- **变更请求覆盖率**：100.0%
<!-- stats:end -->

## 搜集范围与来源限制说明

- 离线搜集范围（offline_materials_only）：仅使用本地提供的 7 条来源记录（按 work_id 去重后 6 篇独立文献；source-cards 与 sources.json 同源不重复计数），未执行外部联网检索。
- 来源声明（依 provenance）：输入旧表为场景模拟/待审材料，仅作核验与维护输入，不冒充整理者既有真实积累成果。
- 受限来源 SRC-EN-03：access_status=access_failed（read_scope=abstract_only），严禁宣称 full_text 或凭记忆编造未见正文标准数值。

## 关键核验与修订结论

- **CR-01（孔容概念错配修正）**：核实旧表 `TERM-005`（总孔容 / `micropore volume`）存在 `concept_mismatch`。依据 `SRC-ZH-01` 表 1 中英对照（`孔容` ↔ `pore volume`）、分列符号（`Vt` / `Vmicro` / `Vmeso`）及 `SRC-EN-02` 用法，将 `TERM-005` 修订为 `孔容 / pore volume`（别名保留 `总孔容`、`total pore volume`、`Vt`），并在边界中明确区分总孔容与微孔/介孔孔容。
- **CR-02（重复词形追溯合并）**：依据 `SRC-ZH-02` 同篇正文混用“介孔”与“中孔”且均对应 `mesopore`（`SRC-EN-01`），将 `TERM-003`（中孔）合并至 `TERM-002`（介孔）的 `aliases`，在 `changes.json` 保留 `merge` 记录与 `merge_into="TERM-002"` 去向，未静默删除。
- **CR-03（同文多入口去重）**：核实 `SRC-EN-01`（OSTI 全文）与 `SRC-EN-01-DUP`（DOI 落地页，`metadata_only`）共享 `work_id=W-THOMMES-2018`，同源 `source-cards/cards.md` 亦仅作阅读说明；本轮 7 条来源入口对应 **6 篇独立文献**（其中 5 篇全文、1 篇 `access_failed` 仅摘要），不重复计篇。
- **CR-04（孔宽数值边界核验）**：逐条核查全部离线已获取全文，仅见 IV(a) 型介孔出现毛细凝聚回滞的 `> 4 nm` 临界值（`EX-EN01-04`、`EX-ZH02-02`），未见 IUPAC 官方微孔/介孔/大孔孔宽数值分界。已从 `TERM-001`/`TERM-002` 边界中消除未经原文核实的数值表述，并将 `IUPAC 孔宽数值分界`（`TERM-P01`）单列至 `pending.json`。
- **CR-05（新增回滞环与补证既有条目）**：依据 `SRC-EN-01`、`SRC-EN-02` 与 `SRC-ZH-01`~`03` 充分证据，新增收录 `TERM-008`（`回滞环 / hysteresis loop`，别名 `迟滞回路`、`滞后回线`）；同时利用 `SRC-ZH-02` 中英关键词对照及 77 K 实验用法补全原缺失证据的 `TERM-007`（`吸附等温线 / adsorption isotherm`）。
- **CR-06（`SRC-EN-03` 访问受限影响评估）**：`SRC-EN-03`（Thommes et al. 2015 IUPAC 报告）因出版商 HTTP 202 反爬受限处于 `access_failed`（仅获 OpenAlex 公开摘要），导致无法核验 **IUPAC 孔宽数值分界**（`TERM-P01`）与 **BET 一致性准则**（`TERM-P02`）细则；严守离线红线未编造任何引文，同时保留由其他已获取全文充分支撑的 `TERM-001`、`TERM-002`、`TERM-004` 等有效条目。

## 暂缓候选（遵守 target_term_count 范围控制）

- **大孔 / macropore**（`EX-EN01-01`、`EX-EN02-03`、`EX-ZH03-04`）：离线材料已出现 `macropores` 及传输通道用法，因本轮优先执行 `change-requests.json` 的 6 项维护请求且已达到 `target_term_count = 7`，暂缓收录至后续扩充轮次。
- **Langmuir / Freundlich 吸附等温线方程**（`EX-ZH02-07`、`EX-ZH02-08`）：中文文献提供单层/多层假设界定，尚缺同篇或独立英文等温线方程定义对应引文，且已达范围控制上限，暂缓收录。
