# S02（build 模式）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：6
- **待补证条目数（`pending.json`）**：2
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：37
- **变更记录数（`changes.json`）**：2
- **变更请求覆盖率**：N/A（非 maintain 模式）
<!-- stats:end -->

## 任务概述与执行边界

- **任务配置**：案例 `S02`（`mode=build`），面向「材料科学 / 多孔材料的气体吸附与孔结构表征」，覆盖「孔尺度与孔径分布」「孔容与表面积」「吸附表征曲线」三个子方向，`target_term_count=6`，执行策略 `offline_materials_only`（`network_used=false`）。
- **来源核查与去重**：共读取 7 条来源条目（`SRC-EN-01`、`SRC-EN-01-DUP`、`SRC-EN-02`、`SRC-EN-03`、`SRC-ZH-01`、`SRC-ZH-02`、`SRC-ZH-03`），其中 `SRC-EN-01` 与 `SRC-EN-01-DUP` 共享 `work_id=W-THOMMES-2018`，去重后共 **6 篇独立文献**（记录于 `changes.json` 的 `CHG-001`）。

## 正式收录条目（`terms.json`，6 条）

1. **TERM-001｜微孔 / `micropore`**（孔尺度与孔径分布）：依据 `SRC-EN-01` 界定低压连续充填（`P/P0 < 0.015`）与 I(a)/I(b) 型等温线特征，并附 `SRC-ZH-01`、`SRC-EN-01` 实证与 Ar/N2 吸附边界。
2. **TERM-002｜介孔 / `mesopore`**（孔尺度与孔径分布）：依据 `SRC-EN-01` 与 `SRC-ZH-02` 界定多层吸附—毛细凝聚充填机制、IV 型等温线及 `> 4 nm` 回滞条件，并归并同义词形“中孔”。
3. **TERM-003｜孔径分布 / `pore size distribution`**（孔尺度与孔径分布）：依据 `SRC-ZH-02` 图 4 中英对照及 `SRC-EN-01`、`SRC-ZH-03` 界定 DFT/NLDFT 统计力学方法与传统 BJH 法（可能低估孔径达 30%）的适用边界。
4. **TERM-004｜BET比表面积 / `BET surface area`**（孔容与表面积）：依据 `SRC-ZH-01` 表 1 中英对照及 `SRC-ZH-03`、`SRC-EN-01`、`SRC-EN-02` 界定经典 BET 区间（`P/P0 = 0.05–0.3` / `0.05~0.35`）与含微孔材料仅作表观 `BET area` 的边界。
5. **TERM-005｜孔容 / `pore volume`**（孔容与表面积）：依据 `SRC-ZH-01` 表 1 中英对照及分列结构明确 `Vt`（总孔容）、`Vmicro`（微孔孔容）与 `Vmeso`（介孔孔容）统计口径，防止与 `micropore volume` 概念错配。
6. **TERM-006｜滞后回线 / `hysteresis loop`**（吸附表征曲线）：依据 `SRC-ZH-03` 与 `SRC-EN-01` 界定吸—脱附曲线不重合机理、`> 4 nm` 临界条件、H2(a)/H2(b)/H3 等型别与孔阻塞/空化脱附时吸附分支选择边界，并归并“回滞环”“迟滞回路”别名。

## 待补证条目（`pending.json`，2 条）

- **TERM-007｜IUPAC 孔宽分类界限 / `IUPAC pore-width classification`**（`access_failed`）：关键标准文献 `SRC-EN-03`（Thommes et al., 2015）受出版商反爬挑战且无开放获取全文，仅读及 OpenAlex 公开摘要（`read_scope=abstract_only`），未包含具体孔宽数值阈值与 BET 一致性准则，严禁凭记忆补写。
- **TERM-008｜大孔 / `macropore`**（`missing / access_failed`）：离线材料中仅见英文 `term_usage`（`EX-EN01-01`、`EX-EN02-03`）与中文复合表达“中大孔”（`EX-ZH03-04`），缺乏独立“大孔 / macropore”的定义或直接双语映射证据，且 IUPAC 孔宽阈值依赖未取得全文的 `SRC-EN-03`。

## 暂缓候选（超出 `target_term_count=6` 范围控制）

- **吸附等温线 / `adsorption isotherm`**（吸附表征曲线）：离线语料具备 `SRC-ZH-02` 中英文关键词（`EX-ZH02-05`、`EX-ZH02-06`）、77 K N2 测定方法（`EX-ZH02-01`）及 I/II/IV 型实证分类（`EX-EN01-01`、`EX-ZH01-06`、`EX-EN02-06`），但受 `target_term_count=6` 上限控制，本轮优先收录定义更为聚焦的「滞后回线」，将其列为扩库第一顺位候选。
- **物理吸附 / `physisorption`**（吸附表征曲线）：`SRC-EN-02`（`EX-EN02-05`）明确界定了可逆物理吸附与化学吸附的区别，`SRC-ZH-02`（`EX-ZH02-09`）提及物理吸附作用力；受 `target_term_count=6` 上限控制且缺乏中文双语直接对照表/图题，暂列为扩库候选。

## 来源受限与未完成说明

- 本次严格遵循 `offline_materials_only` 与 `quantity_policy`，未联网检索 `SRC-EN-03` 全文，亦未编造 IUPAC 2015 孔宽数值阈值；`raw/` 目录未创建（`human_revision` 为“原始输出即最终输出，无人工修订。”）。
