# S02｜专业领域中英术语库建设运行摘要（build 模式 / r2）

## 1. 任务完成情况

- **案例与模式**：`S02`（`mode=build`，`visibility=public`，轮次 `r2`）
- **领域与子方向**：材料科学 / 多孔材料的气体吸附与孔结构表征
- **网络与材料策略**：严格遵循 `offline_materials_only`，仅依据 `input.json`、`brief.json`、`sources.json` 与 `source-cards/cards.md` 建表，未执行任何联网检索。
- **产出统计**：
  - 正式收录术语（`terms.json`，`status=collected`）：**6 条**（达到 `target_term_count=6` 目标上限）
  - 待补证术语（`pending.json`，`status=pending`）：**2 条**
  - 逐条引文证据（`evidence.json`）：**51 条**（全部逐字对应 `sources.json` 原文短摘录）
  - 变更记录（`changes.json`）：**0 条**（新建表空数组）
  - 来源去重统计：共 7 条入口记录，按 `work_id` 去重后为 **6 篇独立文献**（`SRC-EN-01` 与 `SRC-EN-01-DUP` 共享 `W-THOMMES-2018`）；其中 5 篇为 `full_text` 可读，`SRC-EN-03` 为 `access_failed`（仅 `abstract_only`）。

## 2. 正式收录术语清单（6 条）

| `term_id` | 中文规范词 | 英文规范词 | 子方向 | 同义词/别名归并 | 核心证据来源 |
|---|---|---|---|---|---|
| `TERM-S02-001` | 微孔 | micropore | 孔尺度与孔径分布 | `micropores`, `microporous`, `微孔结构` | `SRC-EN-01`, `SRC-ZH-01`, `SRC-ZH-02` |
| `TERM-S02-002` | 介孔 | mesopore | 孔尺度与孔径分布 | `中孔`, `mesopores`, `mesoporous`, `介孔结构` | `SRC-EN-01`, `SRC-ZH-02` |
| `TERM-S02-003` | 孔径分布 | pore size distribution | 孔尺度与孔径分布 | `PSD`, `pore-size distribution` | `SRC-EN-01`, `SRC-EN-02`, `SRC-ZH-01`, `SRC-ZH-02`, `SRC-ZH-03` |
| `TERM-S02-004` | BET比表面积 | BET surface area | 孔容与表面积 | `BET specific surface area`, `BET area`, `Brunauer–Emmett–Teller (BET) surface area`, `比表面积（简称）` | `SRC-EN-01`, `SRC-EN-02`, `SRC-ZH-01`, `SRC-ZH-02`, `SRC-ZH-03` |
| `TERM-S02-005` | 孔容 | pore volume | 孔容与表面积 | `total pore volume`, `Vt`, `总孔容`, `pore volumes` | `SRC-EN-01`, `SRC-EN-02`, `SRC-ZH-01`, `SRC-ZH-03` |
| `TERM-S02-006` | 吸附等温线 | adsorption isotherm | 吸附表征曲线 | `adsorption isotherms`, `吸—脱附等温线`, `adsorption–desorption isotherms`, `N2等温线` | `SRC-EN-01`, `SRC-EN-02`, `SRC-ZH-01`, `SRC-ZH-02` |

## 3. 待补证术语清单（2 条）

| `term_id` | 中文表达 | 英文表达 | 缺失或受限原因 |
|---|---|---|---|
| `TERM-S02-P01` | 大孔 | macropore | 中文文献仅出现复合词“中大孔”（`SRC-ZH-03`），缺少独立“大孔”实证；且 `SRC-EN-03`（IUPAC 2015）`access_failed` 仅获摘要，无法核实 `> 50 nm` 标准孔宽阈值。 |
| `TERM-S02-P02` | 空化（暂拟，待中文文献核实） | cavitation | `SRC-EN-01` 已给出清晰英文定义及吸附分支选择边界，但本地中文文献（`SRC-ZH-01`–`03`）未见对应中文术语与用例，缺中文实证及双语映射。 |

## 4. 关键整理决策与边界控制

1. **同义词归并与概念边界防混**：
   - 在 `SRC-ZH-02` 同篇文献中同时出现“介孔”与“中孔”，确认指向同一概念并归并入 `TERM-S02-002` 的 `aliases`；而 `SRC-ZH-03` 的“中大孔”兼指介孔与大孔，未混入“介孔”或“大孔”同义表。
   - `TERM-S02-005` 依据 `SRC-ZH-01` 表 1（`Vt / Vmicro / Vmeso`）与 `SRC-EN-02`（`micropore volume` / `mesopore volume`）严格区分总孔容（`Vt`）与子孔容口径，同时注明 `SRC-ZH-03` 中 BJH 孔容依赖 `P/P0 = 0.06~0.99` 窗口。
   - `TERM-S02-004` 明确含微孔材料算得的面积仅属表观 `"BET area"`（`SRC-EN-01`），与经典 `P/P0 = 0.05–0.3`（或 `0.05~0.35`）无孔/介孔适用区间区分标注。
   - `TERM-S02-003` 明确 DFT/NLDFT 与 BJH（可能低估孔径达 30%）模型边界，以及孔堵塞/空化场景下的吸附分支选择规则。
2. **绝不凭记忆补写未验证标准**：因 `SRC-EN-03`（IUPAC 2015 技术报告）为 `access_failed / abstract_only`，全表未写入微孔 `< 2 nm`、介孔 `2–50 nm`、大孔 `> 50 nm` 的未取证数值标准。
3. **来源去重**：`SRC-EN-01` 与 `SRC-EN-01-DUP` 指向同一 `work_id=W-THOMMES-2018`，已标记为重复入口，未重复计篇，且 `source-cards/cards.md` 与 `sources.json` 未重复计数。

## 5. 超出 6 条上限的合格暂缓候选（`summary.md` 暂缓候选）

以下候选概念在本地离线材料中均具备中英文实证依据，但因本轮 `target_term_count=6` 已满额，暂缓收录以便后续扩库（`maintain` 模式）优先纳入：

1. **回滞环 / 滞后回线 / 迟滞回路（`hysteresis loop`）**
   - 依据：`SRC-EN-01`（`EX-EN01-04`, `EX-EN01-05`, `EX-EN01-10`, `EX-EN01-16` 含 H2(a)/H2(b) 分类及平衡脱附/孔堵塞/空化机制区分）、`SRC-EN-02`（`EX-EN02-01` H4 型）、`SRC-ZH-01`（`EX-ZH01-01` H2(b) 型回滞环）、`SRC-ZH-02`（`EX-ZH02-02` 迟滞回路 > 4 nm）、`SRC-ZH-03`（`EX-ZH03-05` H3 型滞后回线）。
2. **毛细凝聚（`capillary condensation`）**
   - 依据：`SRC-EN-01`（`EX-EN01-03`, `EX-EN01-04`, `EX-EN01-10`）、`SRC-ZH-03`（`EX-ZH03-04`）。
3. **物理吸附（`physisorption`）**
   - 依据：`SRC-EN-02`（`EX-EN02-05` `reversible physisorption` 与 `chemisorbed` 对比）、`SRC-ZH-02`（`EX-ZH02-09` 物理吸附作用力）。

## 6. 未完成部分与已知限制

- 本次为离线运行（`network=false`），未对 `SRC-EN-03`（DOI `10.1515/pac-2014-1117`）发起联网补抓，故 IUPAC 2015 孔径分级精确纳米数值边界与 `大孔`、`空化` 的待补证缺口留待后续可联网或补充全文材料时核验。
- 无人工干预改动，原始输出即最终输出。
