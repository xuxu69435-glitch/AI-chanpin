# S03 术语库维护任务总结（mode=maintain）

## 1. 完成情况概览

- **任务案例**：S03（`writing25-input@1.0`，`mode=maintain`，领域：材料科学 / 多孔材料的气体吸附与孔结构表征）
- **运行条件**：纯离线材料核查（`offline_materials_only`，未联网，无人工改动，原始输出即最终输出）
- **版本演进**：`0.9.0-selfbuilt-legacy` → `1.0.0`
- **数量统计**：
  - 旧表基线：7 条（`TERM-001` ~ `TERM-007`）
  - **正式收录（`terms.json`）**：**6 条**（`TERM-001` 微孔、`TERM-002` 介孔、`TERM-004` BET比表面积、`TERM-005` 总孔容、`TERM-006` 孔径分布、`TERM-008` 回滞环）
  - **待补证（`pending.json`）**：**2 条**（`TERM-007` 吸附等温线、`PEND-001` 微孔与介孔 IUPAC 定量孔宽分界）
  - **有效证据记录（`evidence.json`）**：33 条（保留 8 条旧证据、迁移合并 1 条旧证据、移除 1 条错配旧证据 `EV-LEG-008`、新增 24 条核验证据）
  - **说明**：`input.json` 的 `target_term_count` 为 7，因 `TERM-007` 在现有离线摘录中仅有关键词双语对照与实验测定提及、缺乏概念定义原文，依“仅出现关键词不代表定义已核实”与“不得凑数”原则转为待补证，故正式收录 6 条。

## 2. 文献来源去重与访问受限评估（CR-03、CR-06）

- **来源条目与独立文献统计**：`sources.json` 共载有 **7 条** `source` 入口，去重后对应 **6 篇独立文献（`work_id`）**：
  - 可访问全文（`full_text`）：5 篇（`SRC-EN-01`、`SRC-EN-02`、`SRC-ZH-01`、`SRC-ZH-02`、`SRC-ZH-03`）。
  - **同论文重复入口去重（CR-03）**：`SRC-EN-01`（OSTI 接受稿全文）与 `SRC-EN-01-DUP`（DOI 落地页 `metadata_only`）共享同一 `work_id=W-THOMMES-2018` 及 DOI `10.1016/j.eng.2018.06.001`。两者在 `sources.json` 中保留追溯入口，但已标记 `canonical_source_id="SRC-EN-01"` 与 `counted_in_unique_works=false`，避免重复计数。
  - **访问受限全文（CR-06）**：`SRC-EN-03`（Thommes et al., 2015 IUPAC Technical Report）状态为 `access_failed`（仅获 OpenAlex 公开摘要 `abstract_only`）。
- **未取得 `SRC-EN-03` 全文的影响评估**：
  1. **孔宽定量分界**：离线可访问全文未直接出现 IUPAC 正式孔宽数值界限（如微孔/介孔/大孔具体纳米分界），仅见介孔 `> 4 nm` 产生毛细凝聚回滞环的临界条件（`EX-EN01-04`、`EX-ZH02-02`）。因此未将未经原文证实的定量分界写入 `TERM-001`、`TERM-002` 定义，而是明确标注边界不确定性并建项 `PEND-001` 待补证。
  2. **BET 一致性准则**：无法从 `SRC-EN-03` 原文核验微孔材料 BET 计算的 Rouquerol / BET 一致性准则具体条文，已在 `TERM-004` 的 `usage_boundary` 中如实声明，同时保留 `SRC-EN-01` 关于经典 `0.05–0.3` 区间及微孔材料仅应称“BET area”的全文边界证据。
  3. **等温线与回滞环完整分类**：完整 IUPAC 亚型界定限于本地全文已覆及的类型（I(a)、I(b)、IV(a)、IV(b) 与 H2(a)、H2(b)、H3、H4）。
  4. 遵循不编造引文、不因外部访问受限而静默删除既有有效条目的原则，`TERM-001`、`TERM-002`、`TERM-004` 均保留为 `collected`。

## 3. 关键修订与维护明细（CR-01 ~ CR-06 及旧表巡检）

| 请求 / 编号 | 目标条目 | 动作 | 关键结果 |
|---|---|---|---|
| **CR-01** | `TERM-005`（总孔容） | 修正 `concept_mismatch` | 将误配英文 `micropore volume` 修正为 `pore volume`（`EX-ZH01-03` 中英对照）；移除错配旧证据 `EV-LEG-008`，补充 `EX-ZH01-05`（明确区分总孔容 `Vt` 与微孔孔容 `Vmicro`、介孔孔容 `Vmeso`）及 `SRC-EN-01/02` 英文证据；注明英文语料中未直接出现 `total pore volume` 原文短语。 |
| **CR-02** | `TERM-003` → `TERM-002` | 合并重复词形 | 依 `EV-LEG-005` 证实“中孔”与“介孔”为同义词形，将 `TERM-003` 合并入 `TERM-002` 的 `aliases`，迁移 `EV-LEG-005` 归属并在 `changes.json` 留存合并前后记录。 |
| **CR-03** | `SRC-EN-01` / `SRC-EN-01-DUP` | 同论文入口去重 | 确认共享 `W-THOMMES-2018`，去重后不重复计为两篇独立文献。 |
| **CR-04** | `TERM-001`、`TERM-002` | 核对孔宽边界 | 确认离线材料无 IUPAC 定量孔宽上下界原文，禁止凭记忆补写；更新边界说明并新增 `PEND-001`。 |
| **CR-05** | `TERM-008`（回滞环） | 新增正式条目 | 结合 `SRC-ZH-03` 定义句（别名“滞后回线”）、`SRC-ZH-01`（“回滞环”）、`SRC-ZH-02`（别名“迟滞回路”及 `>4 nm` 条件）与 `SRC-EN-01/02`（`hysteresis loop` 及孔阻塞/空化机理），正式收录进 `terms.json`。 |
| **CR-06** | `SRC-EN-03` | 评估访问受限影响 | 完整记录影响范围，保持零引文编造且不静默删条。 |
| **巡检补证** | `TERM-007`（吸附等温线） | 补证后转 `pending` | 补齐 `SRC-ZH-02` 中英关键词对照与 77 K N2 等温线测定用法（`EV-024`~`EV-027`），因仍缺明确定义句而转入 `pending.json`。 |
| **巡检补强** | `TERM-004`、`TERM-006` | 补充边界证据 | 为 `TERM-004` 补充经典相对压力区间与表观 BET area 界定；为 `TERM-006` 补充 BJH 低估达 30% 与 DFT/NLDFT 模型边界。 |

## 4. 未完成与待补证事项

1. **`TERM-007`（吸附等温线 / adsorption isotherm）**：需在开放教材或可访问文献中补充界定“恒温条件下气体吸附量随压力/相对压力变化曲线”的原文定义句。
2. **`PEND-001`（微孔与介孔 IUPAC 定量孔宽分界）**：需后续在可合法访问环境获取 `SRC-EN-03`（IUPAC 2015 Technical Report）全文，核验 `< 2 nm`、`2–50 nm`、`> 50 nm` 原文分界及 BET 一致性准则条文后回填至 `TERM-001`、`TERM-002` 与 `TERM-004`。
