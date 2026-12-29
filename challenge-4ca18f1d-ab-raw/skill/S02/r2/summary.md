# S02（build 模式）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：6
- **待补证条目数（`pending.json`）**：2
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：38
- **变更记录数（`changes.json`）**：1
- **变更请求覆盖率**：N/A（非 maintain 模式）
<!-- stats:end -->

## 搜集范围与来源限制说明

- 离线搜集范围（offline_materials_only）：仅使用本地提供的 7 条来源记录（按 work_id 去重后 6 篇独立文献；source-cards 与 sources.json 同源不重复计数），未执行外部联网检索。
- 受限来源 SRC-EN-03：access_status=access_failed（read_scope=abstract_only），严禁宣称 full_text 或凭记忆编造未见正文标准数值。

## 建表范围与执行结论

- **离线来源去重**：输入材料含 7 条来源入口及同源 `source-cards/cards.md`，按 `work_id` 去重后共 **6 篇独立文献**（`SRC-EN-01` 与 `SRC-EN-01-DUP` 均指向 `W-THOMMES-2018`，已于 `changes.json` 记录 `deduplicate_source`）。
- **访问受限隔离**：`SRC-EN-03`（IUPAC 2015 技术报告，`W-IUPAC-2015`）因出版商 HTTP 202 反爬且无开放获取全文，实际阅读范围仅为 `abstract_only`（`access_status=access_failed`），未凭记忆补写 IUPAC 孔宽数值边界，相关标准细分项转入 `pending.json`（`TERM-P01`）。
- **正式收录与概念规范（6 条，符合 `target_term_count=6`）**：
  1. `TERM-001` 微孔 / `micropore`（低压连续充填与 I(a)/I(b) 型等温线特征）；
  2. `TERM-002` 介孔 / `mesopore`（多层吸附—毛细凝聚、IV(a)/IV(b) 型与 > 4 nm 回滞临界值，并将同篇混用词形“中孔”归入 `aliases`）；
  3. `TERM-003` 孔径分布 / `pore size distribution`（对照图题双语映射，界定 DFT/NLDFT 与 BJH 低估 30% 边界）；
  4. `TERM-004` BET 比表面积 / `BET surface area`（经典区间与含微孔材料表观“BET area”边界）；
  5. `TERM-005` 孔容 / `pore volume`（严格区分总孔容 `Vt` 与微/介孔子孔容 `Vmicro`/`Vmeso`，防止概念错配）；
  6. `TERM-006` 吸附等温线 / `adsorption isotherm`（同篇关键词双语对照与 IUPAC 等温线/分支选择边界）。
- **待补证条目（2 条）**：`TERM-P01`（`access_failed`，缺少 IUPAC 2015 孔宽数值标准全文）与 `TERM-P02`（`cavitation`，`missing` 中文双语实证对应）。

## 暂缓候选（遵守 target_term_count 范围控制）

- **回滞环 / hysteresis loop**（别名：迟滞回路、滞后回线；子方向：吸附表征曲线）：在 `SRC-EN-01`（`EX-EN01-04/05/10/16`）、`SRC-EN-02`（`EX-EN02-01`）、`SRC-ZH-01`（`EX-ZH01-01`）、`SRC-ZH-02`（`EX-ZH02-02`）和 `SRC-ZH-03`（`EX-ZH03-05`）中均有丰富分类（H2(b)、H3、H4）与形成机理证据；因遵守 `target_term_count=6` 范围控制且 `TOP-06` 优先收录“吸附等温线”，暂列为候选待扩充。
- **大孔 / macropore**（子方向：孔尺度与孔径分布）：`SRC-EN-01`（`EX-EN01-01/11`）界定其呈现 II 型等温线及适用经典 BET 区间，`SRC-EN-02`（`EX-EN02-03`）说明其作为气体外扩散通道的作用，`SRC-ZH-03`（`EX-ZH03-04`）存在“中大孔”用例；受 `target_term_count=6` 控制且中文文献多作“中大孔”连称，暂列为候选。
- **物理吸附 / physisorption**（子方向：吸附表征曲线）：`SRC-EN-02`（`EX-EN02-05`）以循环完全可逆脱附界定可逆物理吸附并区分于化学吸附，`SRC-ZH-02`（`EX-ZH02-09`）提及物理吸附作用力；受 `target_term_count=6` 上限控制，暂缓收录。
