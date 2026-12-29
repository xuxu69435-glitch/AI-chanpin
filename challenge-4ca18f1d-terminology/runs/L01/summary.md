# L01（build 模式｜24 条累计术语库）运行摘要

<!-- stats:begin -->
- **收录条目数（`terms.json`）**：24
- **待补证条目数（`pending.json`）**：3
- **来源条目 / 独立文献（按 `work_id` 去重）**：7 条 / 6 篇
- **证据记录数（`evidence.json`）**：79
- **变更记录数（`changes.json`）**：3
- **变更请求覆盖率**：N/A（非 maintain 模式）
<!-- stats:end -->

## 1. 建表概况与 ID 延续性

- **任务背景**：基于冻结的离线真实文献验证集 `tasks/selfbuilt/materials/sources.json`（`v1.1.0`，7 条来源记录 / **6 篇独立文献**，49 条 100% 逐字核验短摘录），在 `writing25-input@1.0` 契约下完成 24 条目标的累计中英术语库建设（`network_used=false`，无人工修订）。
- **稳定 ID 延续**：完整保留 `runs/S03` 中的 7 条既有稳定 ID（`TERM-001` 微孔、`TERM-002` 介孔[已合并 `TERM-003` 中孔]、`TERM-004` BET比表面积、`TERM-005` 孔容、`TERM-006` 孔径分布、`TERM-007` 吸附等温线、`TERM-008` 回滞环），并自 `TERM-009` 至 `TERM-025` 新增 17 条双语证据充分的专业术语，合计 **24 条正式收录**（精准命中 `target_term_count=24`）。
- **领域覆盖分布**：
  - 孔尺度与孔径分布（6 条）：`TERM-001` 微孔、`TERM-002` 介孔、`TERM-006` 孔径分布、`TERM-009` 大孔、`TERM-019` BJH法、`TERM-020` 密度泛函理论法；
  - 孔容与表面积（5 条）：`TERM-004` BET比表面积、`TERM-005` 孔容、`TERM-010` 比表面积、`TERM-011` 微孔孔容、`TERM-012` 介孔孔容；
  - 吸附表征曲线（13 条）：`TERM-007` 吸附等温线、`TERM-008` 回滞环、`TERM-013` 毛细凝聚、`TERM-014` 单层吸附、`TERM-015` 多层吸附、`TERM-016` 相对压力、`TERM-017` 物理吸附、`TERM-018` 脱附、`TERM-021` I型等温线、`TERM-022` IV型等温线、`TERM-023` H2型回滞环、`TERM-024` 77 K氮气吸附、`TERM-025` 吸附剂。

## 2. 待补证项（`pending.json`，共 3 条）

1. `TERM-P01`（IUPAC孔宽数值分类界限）：因 `SRC-EN-03` 全文 `access_failed`（仅 OpenAlex 摘要），不凭记忆硬写 `< 2 nm` / `2–50 nm` / `> 50 nm` 数值分界；
2. `TERM-P02`（`pore blocking` / 孔阻塞）：`SRC-EN-01` 提供英文机理与吸附支选择边界，但离线中文文献缺失对应中文规范用法（`missing`）；
3. `TERM-P03`（`cavitation` / 空化脱附）：`SRC-EN-01` 提供明确定义，但离线中文文献缺失中文规范译名证据（`missing`）。

## 3. 暂缓候选（遵守 `target_term_count=24` 范围控制）

离线全文中尚有以下相关候选词条，为严格遵守 `target_term_count=24` 的范围上限（避免超量膨胀），暂不编入本版 `terms.json`，留待下一维护批次评估：
- **H3型滞后回线 / Type H3 hysteresis loop**（`SRC-ZH-03` 报道页岩狭缝孔 H3 型滞后回线，但离线英文全文缺少直接 H3 定义，仅 `SRC-EN-02` 涉及 H4）；
- **Langmuir 等温线方程 / Langmuir isotherm model**（`SRC-ZH-02` 给出 4 条假设定义，偏重数学拟合模型而非基础孔结构核心词，优先让位于孔结构与吸附机制主干术语）；
- **273 K 二氧化碳吸附 / CO2 adsorption at 273 K**（适用于超微孔补充表征，已在 `SRC-EN-01`/`SRC-EN-02` 出现，暂缓待后续微孔专项扩充）。

## 4. 已知限制

- 本累计术语库基于选手自建真实开放获取文献套件（`v1.1.0`）产出，不冒充主办方容器内隐藏或内部材料；
- `SRC-EN-01` 与 `SRC-EN-01-DUP` 已按 `work_id=W-THOMMES-2018` 去重，未重复计篇；
- `SRC-EN-03` 全文 `access_failed` 的影响已隔离至 `TERM-P01`，未静默删除其他全文充分支撑的有效条目。

## 5. 人工复核与原始输出留痕（`raw/` + `actor="human"`）

- 自动生成的原始术语表已原样保存于 `runs/L01/raw/terms.json`（`library_version: "2.0.0-cumulative-auto"`）；
- 人工复核针对 `TERM-019`（BJH法）核对了中英文献中的人名拼写差异（`SRC-ZH-03` 原文印作 `Johner`，`SRC-EN-01` 规范拼写为 `Joyner`），在保持 `quote` 100% 逐字原貌不改字的前提下补充了使用边界提示，并在 `changes.json`（`CHG-L01-003`）中标记 `actor="human"`、`review_status="human_reviewed"`。
