# S02（build 模式）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：6
- **待补证条目数（`pending.json`）**：2
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：29
- **变更记录数（`changes.json`）**：1
- **变更请求覆盖率**：N/A（非 maintain 模式）
<!-- stats:end -->

## 搜集范围与来源限制说明

- 离线搜集范围（offline_materials_only）：仅使用本地提供的 7 条来源记录（按 work_id 去重后 6 篇独立文献；source-cards 与 sources.json 同源不重复计数），未执行外部联网检索。
- 受限来源 SRC-EN-03：access_status=access_failed（read_scope=abstract_only），严禁宣称 full_text 或凭记忆编造未见正文标准数值。

## 关键建表与核验结论

- **离线范围与来源去重**：严格仅使用本地离线材料（`sources.json` 与同源 `source-cards/cards.md`），未联网检索。7 条来源入口按 `work_id` 去重后为 6 篇独立文献（`SRC-EN-01` 与 `SRC-EN-01-DUP` 共享 `W-THOMMES-2018`），配套来源卡不重复计篇。
- **正式建表（6/6，符合范围控制）**：围绕 `brief.json` 的 6 个概念主题（`TOP-01` 至 `TOP-06`）逐一核验原文机理定义与双语对照证据，正式收录 `TERM-001` 微孔、`TERM-002` 介孔（合并同篇混用词形“中孔”至 `aliases`）、`TERM-003` 孔径分布、`TERM-004` BET比表面积、`TERM-005` 孔容（明确区分 `Vt` / `Vmicro` / `Vmeso` 防止概念错配）、`TERM-006` 吸附等温线，全部具备 `definition` 或 `bilingual_mapping` 强证据。
- **受限来源与待补证隔离（2 条）**：`SRC-EN-03`（W-IUPAC-2015）因出版商 HTTP 202 反爬且无 OA 全文，标记为 `access_status=access_failed`、`read_scope=abstract_only`，未凭记忆补写 IUPAC 孔宽数值标准或 BET 一致性准则，将 `TERM-P01`（IUPAC 孔宽数值分类界限）与 `TERM-P02`（大孔，兼缺独立中文定义）列入 `pending.json`。
- **暂缓候选（遵循 `target_term_count=6` 范围控制）**：以下候选条目在现有全文材料中具备一定双语或机理支撑，但为严守 `target_term_count=6` 范围控制暂缓列入正式表，留作后续扩充候选。

## 暂缓候选（遵守 target_term_count 范围控制）

- **回滞环 / hysteresis loop**（aliases: 迟滞回路、滞后回线）：`SRC-EN-01`（EX-EN01-04、EX-EN01-05、EX-EN01-16、EX-EN01-19）详述了 > 4 nm 介孔毛细凝聚回滞及孔道阻塞/空化/H2(a)/H2(b) 机制，`SRC-ZH-01/02/03`（EX-ZH01-01、EX-ZH02-02、EX-ZH03-05）亦有中文实证与 H2(b)/H3 分型描述；因遵守 `target_term_count=6` 上限暂缓收录。
- **物理吸附 / physisorption**：`SRC-EN-02`（EX-EN02-05）以循环容量完全恢复界定可逆物理吸附并区别于化学吸附，`SRC-ZH-02`（EX-ZH02-09）使用“物理吸附作用力”；因遵守 `target_term_count=6` 上限且偏基础吸附过程概念，暂缓收录。
