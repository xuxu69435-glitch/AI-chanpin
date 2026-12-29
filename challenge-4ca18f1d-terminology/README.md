# 专业领域中英术语库建设 Skill (`bilingual-term-library` v3.0)

本目录是参加 **玻尔 AI 产品挑战赛 · 12月赛（赛题 ID：`challenge-4ca18f1d`）** 的完整 Skill 交付包（V3 容器原生极速闭环版），面向申报领域「材料科学 — 多孔材料的气体吸附与孔结构表征」，同时通过学科解耦架构支持零代码改动跨领域迁移（内置 `selftest` 已验证电化学储能锂电池 SEI 等跨领域迁移），完整覆盖 `writing25-input@1.0` 契约下的 `audit`（旧表审查）、`build`（文献建表）与 `maintain`（变更维护）三种模式。

## V3 核心升级亮点

1. **容器原生脚本定位与 4 步极速闭环（`SKILL.md` + `scripts/termlib.py` v3.0）**：
   - 自动兼容 `/skills/weekly-skill` 与 `/app/submission` 挂载路径及 `python3`/`python` 解释器，彻底杜绝工作目录分离时的相对路径失败；
   - 新增 `termlib.py apply` 单文件决策批处理引擎：`scaffold` 一步输出全景材料摘要（含防终端截断的临时 `_digest.md`），Agent 仅需写出 1 个精简 `_decisions.json`（按 `(source_id, excerpt_id)` 自动回填逐字 `quote`/`locator`、按 `"AUTO"` 自动生成旧表 `before`/`after` 差异快照），`apply` 一步生成全部 7 个规范文件、自动清理临时文件并执行全量校验，将平均工具调用降至 **13.50 次**、平均耗时压缩至 **103.5 s**。
2. **官方评测容器同构目录自适应**：
   - 自动探测并对齐 `templates/`（如 `../../common/templates/`）顶层模板字段；
   - 原生消化 `materials/source-cards/*`（支持从来源卡提取新原句自动注册入输出 `sources.json`，且与 `sources.json` 同源绝不重复计篇）、`provenance.json`（识别模拟旧表声明不冒充真实既有成果）与 `brief.json`（建表主题指引）。
3. **真实人工复核留痕闭环（`runs/L01/raw/` + `actor="human"`）**：
   - 新增 `termlib.py save-raw` 命令；在 24 条累计术语库 `runs/L01/` 中保存自动原始快照 `runs/L01/raw/terms.json`，并完整记录针对中文文献 BJH 作者拼写变体（`Johner` vs `Joyner`）的人工专家复核变更（`CHG-L01-003`, `actor="human"`, `review_status="human_reviewed"`）。
4. **包内离线可一键复验的 A/B 增益证据包（`runs/ab-evidence.json` + `termlib.py verify-ab`）**：
   - 无需联网访问外部仓库，在离线环境直接执行 `python3 scripts/termlib.py verify-ab` 即可校验冻结 `answer-key` SHA-256，并在临时目录解包重跑 `r1` 轮 `S01`/`S02`/`S03` 基础组与 Skill 组全部 6 份未删改原始 7 文件输出，100% 复现质量与效率双增益。

## 目录结构与分工（精确 50 个 UTF-8 文本文件，零二进制）

| 路径 | 作用 |
|---|---|
| `SKILL.md` | Agent Skill 入口（容器原生 `SKILL_DIR` 定位、4 步极速闭环、8 条核验准则、异常分级与无 Python 降级清单） |
| `SUBMISSION.md` | 按赛题要求撰写的「好任务 / 好作品 / 好效果」说明文档 |
| `GITHUB_URL.txt` | 本作品公开 GitHub 仓库位置与入口文件声明 |
| `LICENSE` | MIT 开源协议 |
| `resources/schema.md` | 7 个输出文件 + `_decisions.json` + `raw/` 留痕 + CSV 导出的契约定义与模板自适应规则 |
| `resources/judgement-rules.md` | 8 条核心术语判定准则与真实文献正反例（`concept_mismatch`、`support_type`、合并追溯、`work_id` 去重等） |
| `scripts/termlib.py` | 纯 Python 3.8+ 标准库 CLI：`scaffold`、`apply`、`finalize`、`save-raw`、`export-csv`、`verify-ab`、`selftest` |
| `scripts/validate_outputs.py` | 纯标准库校验器：7 文件结构、模板兼容、外键闭环、`request_id` 覆盖率、人工留痕一致性与逐字引文校验 |
| `tasks/selfbuilt/` | 基于真实开放获取文献自建的同构验证套件（`S01`/`S02`/`S03`/`L01/input.json` 及共用 `materials/`：含 `sources.json`、`source-cards/cards.md`、`brief.json`、带 `provenance` 的旧表与变更请求） |
| `runs/S01..S03/` | 使用 V3 Skill 在 `audit` / `build` / `maintain` 三模式实际运行并通过校验的 3 组 7 文件标准产物 |
| `runs/L01/` | **24 条累计中英术语库**（24 收录 + 3 待补证 + 79 证据 + `raw/terms.json` 自动快照 + `actor="human"` 复核记录） |
| `runs/ab-comparison.md` | 三案例 × 两轮（12 次运行）容器同构独立挂载 A/B 增益对照实验报告 |
| `runs/ab-evidence.json` | 12 次运行客观轨迹指标、冻结 `answer-key` 及 `r1` 轮 6 份完整原始 7 文件输出离线复验包 |

> **官方公开任务配置参考（Wenyon `paper2arm-task-challenge-4ca18f1d-03d28a89@1`）**：官方公开 `C01`（`audit`, SHA-256 `e9890664...`）、`C02`（`build`, SHA-256 `1f0edc8e...`）、`C03`（`maintain`, SHA-256 `bf4bcdb2...`）的契约结构已 1:1 映射至 `tasks/selfbuilt/S01..S03/input.json`，且 `termlib.py` 直接兼容容器内 `environment/cases/C01..C03/input.json`。

## 已积累术语表（`runs/L01/`）与真实文献来源声明

本包 `tasks/selfbuilt/` 基于 6 篇真实公开学术文献构建（7 条来源入口，含同文双入口去重测试与受限文献负例，不冒充主办方内部材料）：
- **英文开放获取全文（2 篇，3 入口）**：Cychosz & Thommes (2018, *Engineering*, doi:`10.1016/j.eng.2018.06.001`, OSTI 全文 `SRC-EN-01` 与 DOI 元数据页 `SRC-EN-01-DUP` 共享 `W-THOMMES-2018`)；*Global Challenges* (2026, doi:`10.1002/gch2.70171`, Europe PMC `PMC13695153`)。
- **英文受限标准源（1 篇）**：Thommes et al. (2015, *Pure Appl. Chem.*, doi:`10.1515/pac-2014-1117`) 出版商反爬受限，如实标记 `access_status="access_failed"` / `read_scope="abstract_only"`，仅引用 OpenAlex 公开摘要，绝不凭记忆编造 `< 2 nm` / `2–50 nm` 等未见正文原文。
- **中文开放获取全文（3 篇）**：刘金辉等 (2024, *离子交换与吸附*)；范文涛等 (2025, *黄金科学技术*)；曹涛涛等 (2015, *中国科学: 地球科学*)。

**最新累计术语库 `runs/L01/`**（延续 `runs/S03` 稳定 ID，共 **24 条正式收录 + 3 条待补证 + 79 条逐字核验引文**）：
- **延续 `S03` 稳定 ID（7 条）**：`TERM-001` 微孔、`TERM-002` 介孔（合并 `TERM-003` 中孔）、`TERM-004` BET比表面积、`TERM-005` 孔容（修正概念错配）、`TERM-006` 孔径分布、`TERM-007` 吸附等温线、`TERM-008` 回滞环；
- **扩充收录（17 条，`TERM-009`–`TERM-025`）**：大孔、比表面积、微孔孔容、介孔孔容、毛细凝聚、单层吸附、多层吸附、相对压力、物理吸附、脱附、BJH法（经 `actor="human"` 复核拼写变体）、密度泛函理论法、I型等温线、IV型等温线、H2型回滞环、77 K氮气吸附、吸附剂；
- **待补证（3 条，`pending.json`）**：`TERM-P01` IUPAC孔宽数值分类界限（`access_failed`）、`TERM-P02` `pore blocking`（中文 `missing`）、`TERM-P03` `cavitation`（中文 `missing`）。

## 安装、调用与离线复验命令

```bash
# 定位脚本目录与 Python 解释器（兼容容器 /skills/weekly-skill、/app/submission 或本地目录）
SKILL_DIR="/skills/weekly-skill"; [ -f "$SKILL_DIR/scripts/termlib.py" ] || SKILL_DIR="."
PY_BIN="$(command -v python3 || command -v python)"

# 1. 一键脚手架与全景材料摘要（自动适配 templates/、source-cards/、brief.json、provenance.json）
"$PY_BIN" -B "$SKILL_DIR/scripts/termlib.py" scaffold --input tasks/selfbuilt/S03/input.json --out /tmp/out_S03 --model "agent"

# 2. 一键根据精简 _decisions.json 生成 7 文件、自动清理临时文件并完成全量校验
"$PY_BIN" -B "$SKILL_DIR/scripts/termlib.py" apply --input tasks/selfbuilt/S03/input.json --decisions /tmp/out_S03/_decisions.json --out /tmp/out_S03

# 3. 人工修订前保存 raw/ 自动快照 & 导出扁平 UTF-8 CSV
"$PY_BIN" -B "$SKILL_DIR/scripts/termlib.py" save-raw --case-dir /tmp/out_S03
"$PY_BIN" -B "$SKILL_DIR/scripts/termlib.py" export-csv --case-dir runs/L01 --out /tmp/terminology_L01.csv

# 4. 离线一键解包复验 A/B 对照原始快照 + 运行 9 项内置端到端/容器同构/跨学科迁移自测
"$PY_BIN" -B "$SKILL_DIR/scripts/termlib.py" verify-ab
"$PY_BIN" -B "$SKILL_DIR/scripts/termlib.py" selftest
```

### `termlib.py selftest` 实测结果（9/9 PASS）

```text
=== TERMLIB v3.0 SELFTEST REPORT ===
STATUS | CASE                                                       | DETAIL
--------------------------------------------------------------------------------------------------
PASS   | (a) 极速闭环 scaffold/apply/export-csv 通过且自动清理临时文件             | rc=(0,0,0)
PASS   | (b) 缺失 input.json 写出 status=failed run-log 与 summary       | rc=1, status=failed
PASS   | (c) 悬空 evidence_id 触发校验报错                                  | errors=1
PASS   | (d) merge 缺少 merge_into 触发校验报错                             | errors=1
PASS   | (e) access_failed 来源声称 full_text 触发校验报错                    | errors=1
PASS   | (f) maintain 模式漏答 request_id 触发校验报错                        | coverage=0.5
PASS   | (g) finalize 自动检出未登记变更并以空 reason 阻断通过                      | rc=1, auto_changes=1
PASS   | (h) 官方容器模拟（templates 自适应 + source-cards 引文注册）              | rc=0
PASS   | (i) 跨领域迁移（电化学 SEI）+ raw/ 快照与 actor=human 闭环                | passed=True, warn=0
--------------------------------------------------------------------------------------------------
SUMMARY: 9/9 passed
```

## 开源协议与版权声明

- 本 Skill 文档、脚本、配置与结构化术语成果采用 **MIT License**（见 `LICENSE`）。
- 所引论文版权归原出版商与作者所有；本包不包含任何原始论文 PDF 或整篇全文文本，仅保留符合学术引用规范的有限原文短引文（≤ 200 字）及公开 DOI/OA 回查链接。
