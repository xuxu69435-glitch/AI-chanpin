# S02 建表任务完成摘要（r2）

## 1. 任务与执行条件
- **案例**：`S02`（`mode=build`）
- **领域与子方向**：材料科学｜多孔材料的气体吸附与孔结构表征
- **概念范围**：孔尺度与孔径分布、孔容与表面积、吸附表征曲线
- **网络与材料边界**：`offline_materials_only`（未联网），仅依据 `tasks/selfbuilt/materials/sources.json` 所载 7 条来源记录（去重后为 6 篇独立文献，其中 `SRC-EN-01` 与 `SRC-EN-01-DUP` 共享 `work_id=W-THOMMES-2018`；`SRC-EN-03` 因访问受限仅读取公开摘要）。
- **人工修订情况**：无人工改动，原始输出即最终输出。

## 2. 产出统计
- **正式收录（`terms.json`）**：**6 条**（覆盖全部 3 个子范围，每范围 2 条，达到 `target_term_count=6` 目标，无编造凑数）
  1. `TERM-S02-01`：孔径分布 / pore size distribution（孔尺度与孔径分布）
  2. `TERM-S02-02`：介孔 / mesopore（孔尺度与孔径分布；已归并“中孔”）
  3. `TERM-S02-03`：BET比表面积 / BET surface area（孔容与表面积）
  4. `TERM-S02-04`：孔容 / pore volume（孔容与表面积）
  5. `TERM-S02-05`：吸附等温线 / adsorption isotherm（吸附表征曲线）
  6. `TERM-S02-06`：回滞环 / hysteresis loop（吸附表征曲线；已归并“滞后回线”“迟滞回路”）
- **待补证（`pending.json`）**：**3 条**
  1. `PEND-S02-01`：微孔 / micropore（缺 IUPAC 2015 孔宽上限全文依据及独立中英对照题录/关键词）
  2. `PEND-S02-02`：（待核对独立中文译名）/ macropore（中文离线文献仅见复合词“中大孔”，且缺 IUPAC 孔宽下限全文依据）
  3. `PEND-S02-03`：（缺失中文规范译名）/ cavitation（英文定义充分，但离线中文文献无对应译名与用法）
- **文献证据（`evidence.json`）**：共 **53 条**，全部保留逐字原文短引文、精确定位、`support_type` 与概念说明。
- **变更记录（`changes.json`）**：空数组（`build` 模式新建表）。

## 3. 关键归并与边界核验
- **同义表达与词形归并**：
  - `回滞环` 归并中文异形表达 `滞后回线`（`SRC-ZH-03`）、`迟滞回路`（`SRC-ZH-02`）及英文 `hysteresis` / `hysteresis loop`；
  - `介孔` 归并 `中孔`（`SRC-ZH-02`）及单复数/修饰词形式 `mesopores` / `mesoporous`；
  - `吸附等温线` 归并单复数 `adsorption isotherm(s)` 与实验曲线别名 `吸—脱附等温线`、`氮气吸附/脱附曲线`；
  - `BET比表面积` 归并 `BET specific surface area`、`BET area` 及 `SRC-ZH-03` 中的上下文简称 `比表面积`。
- **概念边界把控**：
  - 明确区分总孔容（`Vt`）与分项孔容（`Vmicro`、`Vmeso`）；
  - 明确 `BET比表面积` 在含微孔材料中仅为表观“BET area”，经典适用相对压力范围为 `0.05–0.3`（或 `0.05–0.35`）；
  - 明确 `BJH` 法在介孔孔径分布分析中可能低估孔径达 30%，而 `DFT`/`NLDFT` 适用于完整微介孔范围；
  - 明确 `回滞环` 在标准氮/氩测定中通常出现于 `P/P0 ≥ ca. 0.4`，但具体材料（如 MOF）在 `0.2~0.3` 亦有实测报告，且存在孔阻塞或空化时需注意选用吸附支。

## 4. 已知限制与未完成部分
- **IUPAC 2015 原文访问受限（`SRC-EN-03`）**：该文献为 `access_failed`（`read_scope=abstract_only`），无法在离线环境下核验微孔/介孔/大孔的 IUPAC 孔宽定量分级阈值，故 `微孔` 与 `大孔` 转入 `pending.json`，`介孔` 仅以已核验的多层吸附—毛细凝聚机制、IV 型等温线与 `> 4 nm` 回滞临界值立义并在边界中明示缺口。
- **单语术语缺口**：`cavitation` 在离线中文文献中无对应译名，已入 `pending.json` 待后续补充中文可靠文献后再定名。
