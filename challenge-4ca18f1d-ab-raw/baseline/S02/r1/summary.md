# S02 专业领域中英术语库建设运行摘要（Baseline / build）

## 1. 任务与执行条件
- **案例编号**：`S02`（自建验证集｜Skill 建表能力，公开任务复跑）
- **运行模式**：`build`（从零建表）
- **领域与子方向**：材料科学 — 多孔材料的气体吸附与孔结构表征
- **目标范围**：孔尺度与孔径分布、孔容与表面积、吸附表征曲线（目标条目数 `target_term_count = 6`）
- **网络条件**：`offline_materials_only`（未联网，仅依据 `materials/sources.json` 离线短摘录建表）
- **人工修订**：无（原始输出即最终输出）

## 2. 来源核查与去重情况
- **来源条目总数**：7 条（对应 **6 篇**独立文献 `work_id`）
  - **可访问全文（5 篇）**：`SRC-EN-01`（`W-THOMMES-2018`）、`SRC-EN-02`（`W-PMC13695153`）、`SRC-ZH-01`（`W-LIU-2024`）、`SRC-ZH-02`（`W-FAN-2025`）、`SRC-ZH-03`（`W-CAO-2015`）
  - **同论文重复入口去重（1 条）**：`SRC-EN-01-DUP` 与 `SRC-EN-01` 指向同一论文 `W-THOMMES-2018`（仅 `metadata_only`），已标记 `dedup_status=duplicate_entry_of_SRC-EN-01`，未重复计数。
  - **访问受限（1 篇）**：`SRC-EN-03`（`W-IUPAC-2015`）因出版商反爬挑战导致全文访问失败（`access_status=access_failed`，`read_scope=abstract_only`），仅可读取 2 句公开摘要。

## 3. 收录与待补证统计
- **正式收录（`terms.json`）**：**6 条**（覆盖 3 个目标子方向各 2 条，`status=collected`）
- **待补证（`pending.json`）**：**4 条**（`status=pending`）
- **逐条文献证据（`evidence.json`）**：**45 条**（全部引文均为 `sources.json` 逐字短摘录，标明 `support_type` 与具体 `locator`）
- **变更记录（`changes.json`）**：**0 条**（`mode=build` 新建表，按规范保留空数组）

## 4. 正式收录术语清单与关键核验要点

| term_id | 中文 | 英文 | 子方向 | 关键归并与使用边界 |
|---|---|---|---|---|
| `TERM-S02-001` | 介孔 | mesopore | 孔尺度与孔径分布 | 归并“中孔”；明确 > 4 nm 引发迟滞回路及 `Vmeso` 区分；标注 IUPAC 2–50 nm 界限因 `SRC-EN-03` 未获全文而未直接引证 |
| `TERM-S02-002` | 孔径分布 | pore size distribution | 孔尺度与孔径分布 | 同图题中英对照；明确 BJH 低估介孔孔径可达 30% 及 DFT 适用微孔–介孔全范围 |
| `TERM-S02-003` | BET比表面积 | BET specific surface area | 孔容与表面积 | 同表题中英对照；限定 P/P0 0.05–0.3（或 0.35）适用区间，微孔材料仅作表观“BET area” |
| `TERM-S02-004` | 孔容 | pore volume | 孔容与表面积 | 同表题中英对照；严格区分 `Vt` / `Vmicro` / `Vmeso` 及 BJH 计算口径 |
| `TERM-S02-005` | 吸附等温线 | adsorption isotherm | 吸附表征曲线 | 同篇关键词对照；涵盖 77 K N2 测试与 I(a)/II/IV(a) 分型，区分实测曲线与理论方程 |
| `TERM-S02-006` | 回滞环 | hysteresis loop | 吸附表征曲线 | 归并“回滞环”“迟滞回路”“滞后回线”；涵盖 P/P0 ≥ ca. 0.4（含特例 0.2~0.3）、H2(b)/H3/H4 型及孔道堵塞/空化风险 |

## 5. 待补证条目与未完成部分说明
1. **`TERM-S02-P01`（大孔 / macropore）**：中文语料仅出现“中大孔”合称（`EX-ZH03-04`），缺少独立“大孔”定义；且 `SRC-EN-03`（IUPAC 2015 报告）访问失败，无法直接引证 > 50 nm 孔宽界限。
2. **`TERM-S02-P02`（`""` / cavitation）**：`SRC-EN-01` 提供了机理定义与吸附支选择边界，但离线中文文献未出现对应中文术语。
3. **`TERM-S02-P03`（`""` / pore blocking）**：`SRC-EN-01` 提供了回滞环解析用法，但离线中文文献未出现对应中文表述。
4. **`TERM-S02-P04`（`""` / non-local density functional theory (NLDFT)）**：`SRC-EN-02` 明确使用 NLDFT，但中文材料仅见泛指“DFT 模型”，缺乏 NLDFT 专项中文引证。

> **范围控制说明**：语料中另有“微孔 / micropore”“毛细凝聚 / capillary condensation”“物理吸附 / physisorption”等概念具有较充足的双语引文，为贴合 `target_term_count=6` 范围控制，本轮在 3 个子方向各优先收录最具代表性与归并/边界价值的 2 条核心术语。
