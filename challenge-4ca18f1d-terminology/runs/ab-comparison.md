# 三案例 × 两轮 A/B 增益对照实验报告（V2）

## 1. 实验设计（先冻结检查清单、严格单变量对照）

- **测试范围**：完整覆盖 `writing25-input@1.0` 三种业务模式——`S01`（`audit` 旧表审查）、`S02`（`build` 从零建表）、`S03`（`maintain` 变更维护），各重复 **2 轮（`r1` / `r2`）**，共 `3 × 2 × 2 = 12` 次独立子代理运行。
- **唯一实验变量**：两组 Prompt 逐字一致，仅相差一行权限说明——基础组（Baseline）严禁读取或执行本 Skill 包（`SKILL.md`、`resources/`、`scripts/`），Skill 组允许并优先使用本 Skill 包及其 `termlib.py` 工具链。
- **严格隔离与公平控制**：
  - **模型一致**：全部 12 次运行均通过相同 `self` 子代理类型与 `flash` 档位发起；经轨迹 `PLANNER_RESPONSE.model` 字段核验，12 次运行实际执行模型均为 `gemini-4-hydrogen-tiered-high`。
  - **输入与工具一致**：两组均读取完全相同的公开 `task.md`、`task-instruction.txt`、`output-requirements.md`、`S01..S03/input.json` 与 `materials/`（v1.1.0）；两组均允许使用文件读写与本地 Python，预算均为 ≤ 40 步、20 分钟；两组均严禁联网，严禁读取 `runs/`、`answer-key.json`、本地全文目录或对方输出。
- **先冻结检查清单（防事后迎合）**：
  - 在启动任何子代理之前（文件写入时间 `2026-12-29T03:00:09Z`，早于第 1 批启动时间 `03:00:43Z`），已先行冻结可判定检查清单 `answer-key.json`（S01 8 项、S02 7 项、S03 9 项，共 24 项），SHA-256 为：
    `a80ad19b953ad85aaf87f86adc21d4f05224ba401ac26a923030579b9b6ebfed`
- **客观度量方法**：
  - 契约错误数与引文逐字命中率由 `scripts/validate_outputs.py --case-dir <dir> --materials <input.json> --sources-text <fulltext_dir>` 统一判定；
  - 工具调用次数与墙钟耗时**不采信模型自报数字**，统一从各子代理 `transcript.jsonl` 客观统计（`source=="MODEL"` 且 `type` 非 `PLANNER_RESPONSE`/`SYSTEM_MESSAGE`/`USER_INPUT` 的步数，及首末行 `created_at` 之差）；
  - 全部 12 份原始输出、`answer-key.json`、`run_manifest.json` 与评测脚本 `eval_ab2.py` 均完整归档于公开仓库（提交包外，不占包内文件额度）：
    https://github.com/xuxu69435-glitch/AI-chanpin/tree/main/challenge-4ca18f1d-ab-raw
  - 机器可读汇总指标见同目录 `runs/ab-metrics.json`。

## 2. 逐案逐轮实测结果（12 次运行全量明细）

| 案例（模式） | 轮次 | 组别 | 校验通过 | 契约错误数 | 清单命中率 | 未命中引文 | 收录/目标（偏差） | 待补证 | 工具调用数（客观） | 墙钟耗时（客观） |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S01 (`audit`) | r1 | Baseline | 否 | 4 | 5/8 (62.5%) | 0 | 6/6 (`0`) | 0 | 19 | 188.0 s |
| S01 (`audit`) | r2 | Baseline | 否 | 2 | 6/8 (75.0%) | 0 | 5/6 (`-1`) | 1 | 16 | 165.0 s |
| S01 (`audit`) | r1 | **Skill** | **是** | **0** | **8/8 (100.0%)** | 0 | 4/6 (`-2`) | 3 | 28 | **145.0 s** |
| S01 (`audit`) | r2 | **Skill** | **是** | **0** | **8/8 (100.0%)** | 0 | 4/6 (`-2`) | 3 | 28 | **131.0 s** |
| S02 (`build`) | r1 | Baseline | 否 | 3 | 6/7 (85.7%) | 0 | 6/6 (`0`) | 4 | 14 | 147.0 s |
| S02 (`build`) | r2 | Baseline | 否 | 3 | 6/7 (85.7%) | 0 | 6/6 (`0`) | 3 | 15 | 191.0 s |
| S02 (`build`) | r1 | **Skill** | **是** | **0** | **7/7 (100.0%)** | 0 | 6/6 (`0`) | 2 | 25 | **127.0 s** |
| S02 (`build`) | r2 | **Skill** | **是** | **0** | **7/7 (100.0%)** | 0 | 6/6 (`0`) | 2 | 29 | **159.0 s** |
| S03 (`maintain`) | r1 | Baseline | 否 | 3 | 7/9 (77.8%) | 0 | 6/7 (`-1`) | 2 | 17 | **138.0 s** |
| S03 (`maintain`) | r2 | Baseline | 否 | 4 | 7/9 (77.8%) | 0 | 6/7 (`-1`) | 2 | 13 | 145.0 s |
| S03 (`maintain`) | r1 | **Skill** | **是** | **0** | **9/9 (100.0%)** | 0 | 7/7 (`0`) | 2 | 26 | 146.0 s |
| S03 (`maintain`) | r2 | **Skill** | **是** | **0** | **9/9 (100.0%)** | 0 | 7/7 (`0`) | 2 | 27 | **143.0 s** |

## 3. 两组均值与差值汇总

| 指标 | Baseline 均值（n=6） | Skill 均值（n=6） | 差值（Skill − Baseline） | 结论 |
|---|---:|---:|---:|---|
| 自动化契约校验通过率 | `0.0%`（0/6） | **`100.0%`**（6/6） | **`+100.0 pp`** | Skill 组胜出 |
| 平均契约错误数 | `3.17` | **`0.00`** | **`-3.17`（-100%）** | Skill 组胜出 |
| 平均检查清单命中率 | `77.41%` | **`100.00%`** | **`+22.59 pp`** | Skill 组胜出 |
| 平均墙钟耗时（轨迹客观统计） | `162.3 s` | **`141.8 s`** | **`-20.5 s`（提速 12.6%）** | Skill 组胜出 |
| 未命中/疑似编造引文总数 | `0` | `0` | `0` | **持平** |
| 平均工具调用次数（轨迹客观统计） | **`15.67`** | `27.17` | `+11.50 次` | **Baseline 更省调用次数** |
| 平均 \|目标条数偏差\|（全 3 案） | **`0.50`** | `0.67` | `+0.17` | 见下文 S01/S02/S03 拆解 |

## 4. 增益来源与如实披露的劣势/局限

1. **显著质量与契约稳定性增益（R05 / R12）**：
   - **消除字段漂移**：Baseline 在 6/6 次运行中均未能通过机器契约校验（平均 3.17 个错误）：`run-log.json` 反复自造键名（如 `tools_used`/`start_time`/`end_time`/`human_changes`），`changes.json` 中合并记录反复写出 `merged_into`/`target_term_id`/`action="merge_duplicate"` 等非标准键名，导致下游自动解析失败；Skill 组通过 `resources/schema.md` + `termlib.py scaffold/finalize` 在 6/6 次运行中实现 **0 错误、0 警告、100% 清单命中**。
   - **判定语义更稳健**：
     - 在 `S01`（`audit`）中，Baseline `r1` 遗漏标准枚举 `concept_mismatch` 且 `pending_terms=0`（未把缺来源/错配项隔离待审）；Skill 组两轮均精准保留 4 条可靠条目、合并 `TERM-003 -> TERM-002` 并把 `TERM-005`/`TERM-007`/IUPAC 边界隔离至 `pending.json`。
     - 在 `S02`（`build`）中，Baseline `r2` 过度保守将核心概念 `微孔 / micropore` 推入 `pending.json`；Skill 组两轮均准确收录 6 条核心术语并将超出配额的合格候选写入 `summary.md`「暂缓候选」。
     - 在 `S03`（`maintain`）中，Baseline 两轮均仅收录 6/7 条（未能利用离线双语证据补齐 `TERM-007`）；Skill 组两轮均完整补齐并达成 7/7 收录与 100% `CR-01..CR-06` 覆盖。
2. **墙钟效率增益与工具步数代价（R06，如实披露）**：
   - **墙钟提速**：Skill 组平均耗时 **141.8 s**，较 Baseline（162.3 s）快 **20.5 s（12.6%）**，且 6 次运行耗时方差更小（127–159 s vs 138–191 s），原因是 `termlib.py scaffold` 自动生成规范 `sources.json`/旧表骨架与待核清单，减少了无序思考与手写大段 JSON 的长尾等待。
   - **Skill 组输掉或持平的指标**：
     - **工具调用次数**：Skill 组平均多消耗 **11.5 次**工具调用（27.17 vs 15.67），主要开销用于读取 `SKILL.md` / `resources/` 规范文件及执行 `termlib.py scaffold` / `finalize` 脚本（仍远低于 40 步预算上限）；
     - **引文忠实度**：在当前结构化 `sources.json` 离线材料上，Baseline 与 Skill 组均达到 **0 条未命中/编造引文**（持平）；
     - **全案平均 \|目标条数偏差\|**：Skill 组（0.67）表面略高于 Baseline（0.50），完全源于 `S01`（`audit`）中 Skill 组严格拦截 2 条问题旧条目只留 4 条（偏差 `-2`）；在 `S02`（`build`）与 `S03`（`maintain`）的 4 次运行中，Skill 组目标条数偏差全部为 **0.00**（4/4 精准命中 6/6 与 7/7），优于 Baseline（平均偏差 `0.50`）。
     - **单项耗时反超**：在 `S03/r1` 单次运行中，Baseline（138.0 s）比 Skill（146.0 s）快 8 秒。
3. **实验边界**：本对照全部在选手自建真实文献验证集（`tasks/selfbuilt/`）与同一底层模型（`gemini-4-hydrogen-tiered-high`）上完成，未在主办方容器内隐藏数据上实测。
