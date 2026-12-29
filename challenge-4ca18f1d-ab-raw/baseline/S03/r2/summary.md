# S03 维护运行总结（Baseline / maintain / r2）

## 1. 任务概况与输入基线
- **案例编号**：`S03`（`mode=maintain`，轮次 `r2`）
- **领域与子方向**：材料科学｜多孔材料的气体吸附与孔结构表征
- **运行条件**：纯离线材料（`network_used=false`），无人工改动（原始输出即最终输出）
- **旧表基线**：`0.9.0-selfbuilt-legacy`（7 条原始记录，含 1 组重复词形、1 处中英概念错配、1 条无文献来源旧笔记）
- **新版词库版本**：`1.0.0-maintained`

## 2. 成果统计
| 项目 | 数量 | 说明 |
|---|---:|---|
| 正式收录（`terms.json`, `status=collected`） | 7 | `TERM-001`, `TERM-002`, `TERM-004`, `TERM-005`, `TERM-006`, `TERM-007`, `TERM-008`（达到目标 7 条且均具全文实证） |
| 待补证整词（`pending.json`, `status=pending`） | 0 | 无整词因缺证或冲突被降级/搁置；3 项子边界不确定性已记入 `pending.json` 的 `subclaim_uncertainties` 与各词条 `usage_boundary` |
| 文献来源（`sources.json`） | 7 条入口 / 6 篇独立文献 | 按 `work_id` 去重：`SRC-EN-01` 与 `SRC-EN-01-DUP` 共享 `W-THOMMES-2018`；5 篇全文可获取，1 篇（`SRC-EN-03`）仅摘要且 `access_failed` |
| 逐条证据（`evidence.json`） | 39 | 保留/归并旧表 10 条（`EV-LEG-001`~`010`），新增 29 条逐字短引文证据（`EV-MNT-001`~`029`） |
| 变更记录（`changes.json`） | 7 | 覆盖 `CR-01`~`CR-06` 全部 6 项请求及 `TERM-004`/`TERM-006`/`TERM-007` 补证（`CHG-007`） |

## 3. 逐项维护与核查结果
1. **CR-01｜核对孔容对应（`TERM-005`）**：确认旧表将“总孔容”对应为 `micropore volume` 存在 `concept_mismatch`（原 `EV-LEG-008` 仅支持微孔孔容）。依据 `SRC-ZH-01` 表题中英对照（`EX-ZH01-03`）及孔容分列 `Vt / Vmicro / Vmeso`（`EX-ZH01-05`），将 `en` 修正为 `pore volume`（别名含 `孔容`、`Vt`、`total pore volume`），并在边界中明确区分总孔容（`Vt`）与微孔孔容（`Vmicro` / `micropore volume`）、介孔孔容（`Vmeso` / `mesopore volume`）。
2. **CR-02｜合并重复词形（`TERM-003` → `TERM-002`）**：依据 `SRC-ZH-02` 同篇混用“介孔材料”（`EX-ZH02-02`）与“微孔和中孔”（`EX-ZH02-03`），确认 `TERM-003`（中孔 / `mesopore`）与 `TERM-002`（介孔 / `mesopore`）同义。已将“中孔”并入 `TERM-002.aliases`，将 `EV-LEG-005` 归属调整至 `TERM-002`，并在 `changes.json`（`CHG-002`）完整记录合并去向，未静默删除。
3. **CR-03｜同文不同入口去重（`SRC-EN-01` 与 `SRC-EN-01-DUP`）**：核实二者均指向 `work_id=W-THOMMES-2018`（DOI: `10.1016/j.eng.2018.06.001`）。在 `sources.json` 中保留双入口并标注 `SRC-EN-01-DUP` 为元数据重复入口（`counts_as_independent_work=false`），统计独立文献数为 6 篇。
4. **CR-04｜核对孔宽边界（`TERM-001`、`TERM-002`）**：逐条核查离线材料后确认，已获取全文中**未直接出现** IUPAC 正式数值孔宽分界（仅出现 Type IV(a) 等温线产生回滞的临界介孔宽度 `> 4 nm` 及示例孔径 `11 Å`/`27 Å`）。遵循不凭记忆补写原则，已在 `TERM-001`、`TERM-002` 的 `usage_boundary` 与 `pending.json` 子项不确定性中显式标注。
5. **CR-05｜尝试新增“回滞环”（`TERM-008`）**：结合 `SRC-ZH-01`、`SRC-ZH-02`、`SRC-ZH-03`、`SRC-EN-01`、`SRC-EN-02` 共 9 条逐字引文（`EV-MNT-021`~`029`），核实定义（吸/脱附曲线较高相对压力不重合）、别名（迟滞回路、滞后回线、`hysteresis`）、`> 4 nm` 与 `P/P0` 边界及 IUPAC H2(a)/H2(b)/H3/H4 分类后，正式新增收录 `TERM-008`。
6. **CR-06｜评估 `SRC-EN-03` 未取得全文的影响**：`SRC-EN-03`（IUPAC 2015 报告）因出版商反爬返回 HTTP 202 仅获 OpenAlex 摘要。受此限制，微孔/介孔精确数值孔宽分界、BET 一致性准则细节及吸附等温线权威定义原句暂无法从该源直接核验；但按规定不编造引文，亦未因此静默删除既有有效条目。
7. **旧表遗留补证（`CHG-007`）**：为旧表无文献来源的 `TERM-007`（吸附等温线）补充了 `SRC-ZH-02`、`SRC-EN-02`、`SRC-EN-01` 的 77 K 吸—脱附实验用法与配对关键词证据（`EV-MNT-016`~`020`），同时补充了 `TERM-004` 与 `TERM-006` 的方法边界证据。

## 4. 未完成部分与限制
- 因离线受限且 `SRC-EN-03` 未获全文，IUPAC 2015 官方数值孔宽分界、BET 一致性准则原文与吸附等温线权威定义原句仍待后续获取 `SRC-EN-03` 全文后补齐核验。
