# 术语核对、归并、待补证与受限处置判定规则 (v2.0)

本文档给出 `bilingual-term-library` Skill 的 8 条核心判定准则与正反例。所有示例均取自本包自建真实文献验证集（`tasks/selfbuilt/materials/sources.json`），不冒充主办方隐藏材料。

## 规则 1：中英概念必须等值对应（`concept_mismatch` 拦截）

- **判定标准**：中文术语与英文术语的物理外延、统计口径必须一致；严禁将“整体概念”对应到“局部子概念”。
- **正例（正确修正）**：
  - `SRC-ZH-01`（刘金辉等 2024，表 1）同时给出中英对照表题“吸附剂的 BET比表面积和孔容 / Table1 BET surface area and pore volume of the adsorbents.”以及分列“孔容/(cm3·g-1) Vt ... Vmicro ... Vmeso ...”，可见“孔容”对应 `pore volume`，总孔容对应 `Vt / total pore volume`，而 `micropore volume` 仅指微孔孔容（`Vmicro`）。
- **反例（必须拦截）**：
  - 旧表 `TERM-005` 将中文“总孔容”配对为英文 `micropore volume`，且引用 `SRC-EN-02`（“with the micropore volume of 0.24 cm 3 g − 1”）。这是典型的 `concept_mismatch`：在 `audit` 模式中应将原配对判为冲突并移入 `pending.json`（在 `changes.json` 标记 `issue_type="concept_mismatch"` 与 `basis`），在 `maintain` 模式按 `CR-01` 修正为 `孔容 / pore volume` 并补全 `Vt` / `Vmicro` / `Vmeso` 使用边界。

## 规则 2：关键词出现 ≠ 定义已核实（区分 `support_type`）

- **判定标准**：
  - 原文仅在材料描述或关键词中出现术语名称，只能标为 `term_usage`；
  - 原文中英对照表题、图题、关键词或括号双语对应，可标为 `bilingual_mapping`；
  - 只有原文明确阐述物理机制、计算方程或判别条件时，才可标为 `definition`。
  - 建表（`build`）正式收录条目应具备至少 1 条 `definition` 或 `bilingual_mapping` 强证据；仅在单语语境顺带提及、缺乏定义或双语对齐依据的条目应进入 `pending.json`。
- **正例**：
  - `SRC-EN-01`（Cychosz & Thommes 2018, p.5）“The filling of micropores is a continuous process that occurs at low pressures (P/P0 < 0.015).”→ 明确机制，标为 `definition`。
  - `SRC-ZH-02`（范文涛等 2025, p.5）“图 4 材料的 DFT 孔径分布图 Fig.4 DFT pore size distribution diagram of the material”→ 直接中英对照，标为 `bilingual_mapping`。
- **反例**：
  - 仅凭某篇摘要关键词中出现“比表面积”就将整条定义标为 `definition`，或把编者自己写的总结句放进 `quote` 字段——二者均违规。

## 规则 3：同义词形归并必须可追溯（禁止静默删除）

- **判定标准**：当两条目指向同一物理概念且文献证实互换使用时，合并至更规范/主流的中文词形，保留主条目的稳定 `term_id`，将旧词形收入 `aliases`，并在 `changes.json` 写出 `action="merge"`、`target_id`、`merge_into`、`before`、`after` 与证据（`audit` 模式另加 `issue_type="duplicate"` 与 `basis`）。
- **正例**：
  - `SRC-ZH-02`（范文涛等 2025）在同一节先后使用“有序介孔材料”（p.4）与“同时存在微孔和中孔”（p.5），均指向 `mesopore`。因此可将 `TERM-003`（中孔）合并至 `TERM-002`（介孔），在 `TERM-002.aliases` 中加入 `"中孔"`，并在 `changes.json` 记录 `TERM-003 -> TERM-002`。
- **反例**：
  - 直接从 `terms.json` 中删掉 `TERM-003` 而不在 `changes.json` 留下任何记录（静默删除），或将不同概念（如“微孔”与“超微孔”、“总孔容”与“微孔孔容”）强行合并。

## 规则 4：同一论文不同入口与来源卡均不得重复计数（`work_id` 去重）

- **判定标准**：同一研究的不同 URL/载体（如 OSTI 开放获取 PDF `SRC-EN-01` 与 DOI 落地页 `SRC-EN-01-DUP`）必须共享相同 `work_id`（`W-THOMMES-2018`）。引用与统计“独立文献数”时按 `work_id` 去重。同样，若任务同时提供 `sources.json` 与 `source-cards/`，二者为同一来源的不同表示，绝不重复计篇。
- **正例**：在 `sources.json` 中为两条入口均标注 `"work_id": "W-THOMMES-2018"`，在 `summary.md` 写明「来源条目 7 条，去重后独立文献 6 篇」，在 `changes.json` 记录 `action="deduplicate_source"`。
- **反例**：将 `SRC-EN-01` 与 `SRC-EN-01-DUP` 算作两篇独立英文综述来夸大证据数量。

## 规则 5：证据不足与访问受限（`pending.json` 与 `access_failed`）

- **判定标准**：
  - 离线材料中无可靠学术引文支撑的旧条目（如 `TERM-007` 在旧表中 `evidence_ids=[]`）：在 `audit` 阶段若未从可用来源完成补证，必须转入 `pending.json`（标记 `issue_type="missing_source"`）；在 `maintain` 阶段若离线 `sources.json` 已提供真实文献（如 `SRC-ZH-02` 关键词中英对照与 `SRC-EN-01` 分类阐述），则可完成补证并在 `changes.json` 如实记录 `before`（空证据）与 `after`（补证后证据）。
  - 关键标准文献无法取得全文（如 `SRC-EN-03` Thommes et al. 2015 因出版商 HTTP 202 反爬且无 OA 全文，状态为 `access_failed`、`read_scope="abstract_only"`）：
    1. 只能摘录实际读到的 OpenAlex 公开摘要句子，**严禁将 `read_scope` 标为 `full_text`**，严禁凭模型记忆补写 IUPAC 2015 正文中的具体数值边界（如 `< 2 nm`、`2–50 nm`、`> 50 nm`）或 BET 一致性四准则；
    2. 对依赖该未获取全文的细分标准项（例如“IUPAC 数值孔宽分类界限”），新建或转入 `pending.json` 并注明 `access_failed` 原因；
    3. **不得因某篇核心文献未取得全文，就静默删除已有其他全文充分支撑的有效条目**（如由 `SRC-EN-01` 与中文全文充分支撑的 `TERM-001` 微孔、`TERM-002` 介孔）。

## 规则 6：状态枚举固定词表

所有缺失、未读、受限、冲突原因均须显式落入以下 4 个标准词之一（配合中文说明）：
- `missing`：输入包未提供该材料或术语缺少对应证据；
- `unread`：材料已存在但受预算限制尚未读取；
- `access_failed`：访问失败（反爬、付费墙、链接失效等）未能取得全文；
- `concept_mismatch`：中英文概念外延、定义或量纲存在实质错配。

## 规则 7：目标数量作为范围控制与「暂缓候选」机制

- **判定标准**：`input.json` 中的 `target_term_count` 是范围控制目标而非硬性凑数指标：
  - 若合格术语少于 `target_term_count`，如实少收并在 `pending.json` 与 `summary.md` 解释缺口，**绝不编造凑数**；
  - 若合格术语多于 `target_term_count`，优先收录核心且双语证据最充分的前 `target_term_count` 条进 `terms.json`，其余合格候选写入 `summary.md` 的「**暂缓候选**」列表并说明暂缓理由，以兼顾范围纪律与信息完整性（超出时 `validate_outputs.py` 会发出 `warning` 提示）。

## 规则 8：收录状态与自检状态分离（`status` vs `review_status`）

- `status`（`collected` / `pending`）表达条目当前是否归入正式术语表；
- `review_status`（`unreviewed` / `self_checked`）表达整理者是否已完成逐条证据核查：`termlib.py scaffold` 载入旧表时一律标为 `unreviewed`，完成核查后改为 `self_checked`。任何整理者标注均不替代第三方评审结论。
