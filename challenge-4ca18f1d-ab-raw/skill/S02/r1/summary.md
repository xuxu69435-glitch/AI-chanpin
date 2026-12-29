# S02（build 模式）专业领域中英术语库建设摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：6
- **待补证条目数（`pending.json`）**：2
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：32
- **变更记录数（`changes.json`）**：2
- **变更请求覆盖率**：N/A（非 maintain 模式）
<!-- stats:end -->

## 一、任务范围与来源核查说明

- **领域与子方向**：材料科学 — 多孔材料的气体吸附与孔结构表征，覆盖 `孔尺度与孔径分布`、`孔容与表面积`、`吸附表征曲线` 三个子方向。
- **执行策略**：严格遵守 `offline_materials_only`（未联网），仅基于 `tasks/selfbuilt/materials/sources.json` 建表，未凭记忆补写离线材料未载明的数值或文献内容。
- **来源去重与阅读范围**：共处理 `sources.json` 来源条目 7 条，按 `work_id` 同文去重后为 **6 篇独立文献**：
  - 全文可读（`full_text`）：`SRC-EN-01`（`W-THOMMES-2018`）、`SRC-EN-02`（`W-PMC13695153`）、`SRC-ZH-01`（`W-LIU-2024`）、`SRC-ZH-02`（`W-FAN-2025`）、`SRC-ZH-03`（`W-CAO-2015`）。
  - 仅元数据（`metadata_only`）：`SRC-EN-01-DUP`（与 `SRC-EN-01` 同属 `W-THOMMES-2018`，已去重，未重复计篇）。
  - 访问受限（`access_failed`, `abstract_only`）：`SRC-EN-03`（`W-IUPAC-2015`，因出版商 HTTP 202 反爬且无开放获取全文，仅读到 OpenAlex 公开摘要两句）。

## 二、正式收录条目清单（`terms.json`，共 6 条，符合 `target_term_count = 6`）

| `term_id` | 中文 | 英文 | 子方向 | 关键依据与边界说明 |
|---|---|---|---|---|
| `TERM-001` | 微孔 | `micropore` | 孔尺度与孔径分布 | `EX-EN01-02`（`definition`）、`EX-EN01-15`、`EX-EN01-12`、`EX-ZH01-01`；低压（`P/P0 < 0.015` / `0.00~0.02`）连续充填，不适用经典 BET 区间 |
| `TERM-002` | 介孔 | `mesopore` | 孔尺度与孔径分布 | `EX-EN01-03` & `EX-ZH02-02`（`definition`）、`EX-ZH02-05`/`06`（`bilingual_mapping`）、`EX-ZH02-03`；归并同义词形“中孔” |
| `TERM-003` | 孔径分布 | `pore size distribution` | 孔尺度与孔径分布 | `EX-ZH02-04`（`bilingual_mapping`）、`EX-EN01-14`（`definition`）、`EX-EN01-13`、`EX-EN01-18`、`EX-ZH03-02`；区分 DFT/NLDFT 与 BJH 低估边界 |
| `TERM-004` | BET比表面积 | `BET surface area` | 孔容与表面积 | `EX-ZH01-03`（`bilingual_mapping`）、`EX-ZH03-01` & `EX-EN01-11`（`definition`）、`EX-EN01-07`；含微孔材料仅作表观“BET area” |
| `TERM-005` | 孔容 | `pore volume` | 孔容与表面积 | `EX-ZH01-03`（`bilingual_mapping`）、`EX-ZH01-05`（`definition`）、`EX-EN02-02`、`EX-ZH03-02`；区分总孔容 `Vt` 与 `Vmicro`/`Vmeso` |
| `TERM-006` | 吸附等温线 | `adsorption isotherm` | 吸附表征曲线 | `EX-ZH02-05`/`06`（`bilingual_mapping`）、`EX-EN01-01`（`definition`）、`EX-ZH01-06`、`EX-EN02-06`；需注明测试温度、吸附质与复合型特征 |

## 三、待补证条目清单（`pending.json`，共 2 条）

| `term_id` | 中文 | 英文 | 原因类型 | 待补证说明 |
|---|---|---|---|---|
| `TERM-P01` | IUPAC 孔宽分类界限 | `IUPAC pore width classification` | `access_failed` | `SRC-EN-03` 仅取得 OpenAlex 摘要，无法核实 2015 IUPAC 报告正文中的具体孔宽数值分类边界，禁止凭记忆补写 |
| `TERM-P02` | 大孔 | `macropore` | `missing` / `access_failed` | 离线材料中英文仅在等温线类型（Type II）与扩散通道语境出现 `term_usage`，中文仅见“中大孔”混合词形，缺少独立定义、双语对照与标准尺度下限 |

## 四、暂缓候选（超出 `target_term_count = 6` 的合格候选）

为严格控制范围不超限（`target_term_count = 6`），以下在离线材料中同样具有明确机制或双语线索的术语暂未收入 `terms.json`，保留作为后续扩充候选：

1. **回滞环 / `hysteresis loop`**（别名：`滞后回线`、`迟滞回路`；子方向：`吸附表征曲线`）：见 `SRC-EN-01`（`EX-EN01-04`/`05`/`16`）、`SRC-ZH-01`（`EX-ZH01-01`）、`SRC-ZH-02`（`EX-ZH02-02`）、`SRC-ZH-03`（`EX-ZH03-05`），对应孔径 `> 4 nm` 介孔毛细凝聚及 H2(b)/H3/H4 类型划分，因配额已满暂缓收录。
2. **毛细凝聚 / `capillary condensation`**（子方向：`吸附表征曲线`）：见 `SRC-EN-01`（`EX-EN01-03`/`10`）与 `SRC-ZH-03`（`EX-ZH03-04`），为介孔充填及滞后现象的核心物理机制，暂缓收录。
3. **物理吸附 / `physisorption`**（子方向：`吸附表征曲线`）：见 `SRC-EN-02`（`EX-EN02-05`，与化学吸附 `chemisorbed` 对比的可逆循环判据）及 `SRC-ZH-02`（`EX-ZH02-09`），暂缓收录。
4. **密度泛函理论（孔径计算） / `density functional theory (DFT)`**（含 `NLDFT`；子方向：`孔尺度与孔径分布`）：见 `SRC-EN-01`（`EX-EN01-14`）、`SRC-EN-02`（`EX-EN02-07`）与 `SRC-ZH-02`（`EX-ZH02-01`/`04`），当前已在 `TERM-003`（孔径分布）定义与边界中覆盖，暂缓单列。

## 五、关键治理记录与未完成/受限说明

- **同文去重（`CHG-001`）**：已识别 `SRC-EN-01-DUP` 与 `SRC-EN-01` 共享 `work_id = W-THOMMES-2018`，独立文献数按 6 篇计。
- **受限来源评估（`CHG-002`）**：已评估 `SRC-EN-03` 访问失败对 IUPAC 数值孔宽界限与“大孔”条目的直接影响，未编造任何数值，亦未因单一文献受限而错误删减已有其他全文充分支撑的核心条目。
- **未完成部分**：受 `offline_materials_only` 与 `SRC-EN-03` 仅摘要可读限制，`TERM-P01` 与 `TERM-P02` 需在后续允许获取标准全文后完成核验补证；若后续放宽配额，可优先吸纳上述「暂缓候选」。
