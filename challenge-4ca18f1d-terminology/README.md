# 专业领域中英术语库建设 Skill (`bilingual-term-library` v2.0)

本目录是参加 **玻尔 AI 产品挑战赛 · 12月赛（赛题 ID：`challenge-4ca18f1d`）** 的完整 Skill 交付包（V2 升级版），面向「多孔材料的气体吸附与孔结构表征」领域（流程与脚本可零代码改动迁移至其他科研领域），支持 `writing25-input@1.0` 契约下的 `audit`（旧表审查）、`build`（文献建表）与 `maintain`（变更维护）三种模式。

## V2 变更日志（相对 V1 82.00 分版本）

1. **新增一体化 CLI 工具链 `scripts/termlib.py`**（纯 Python 3.8+ 标准库，零外部依赖）：提供 `scaffold`（脚手架初始化 + 待核/变更清单输出）、`finalize`（自动差异审计拦截漏记变更 + 回写 `summary.md` 统计块 + 全量校验）、`export-csv`（扁平 UTF-8 CSV 导出）与 `selftest`（7 项端到端与异常负例自测）。
2. **升级 `scripts/validate_outputs.py`**（向后兼容 V1 产物）：新增 `review_status`（`unreviewed`/`self_checked`）、`changes[].request_id`/`issue_type`/`basis`/`auto_detected` 字段校验、强制 `changes[].reason` 非空、`maintain` 模式 100% `request_id` 覆盖率校验、`access_failed + full_text` 矛盾拦截以及超 `target_term_count` 软告警。
3. **扩充累计术语库至 24 条（`runs/L01/`）**：向 `tasks/selfbuilt/materials/sources.json`（升级至 `material_version: "1.1.0"`）仅追加 21 条真实开放获取全文摘录（总计 49 条摘录 100% 逐字命中本地原文，未改任何既有 ID），构建冻结建表任务 `tasks/selfbuilt/L01/input.json` 并产出 **24 条正式收录 + 3 条待补证 + 79 条逐字核验引文**（延续 `runs/S03` 的 `TERM-001..008` 稳定 ID，顺延新增 `TERM-009..025`）。
4. **按新版 Skill 升级并重跑 `runs/S01–S03`**：补齐 `review_status`、审计 `issue_type`/`basis`、`<!-- stats:begin -->` 自动统计块与 `S02`「暂缓候选」机制，全部 0 错误 0 警告通过校验。
5. **升级三案例 × 两轮公平 A/B 对照（`runs/ab-comparison.md` & `runs/ab-metrics.json`）**：先冻结检查清单（SHA-256 可验），开展 `3 × 2 × 2 = 12` 次同模型（`gemini-4-hydrogen-tiered-high`）运行并基于子代理原始轨迹客观统计工具调用数与墙钟耗时；原始 12 份输出完整归档于仓库根目录 [`challenge-4ca18f1d-ab-raw/`](https://github.com/xuxu69435-glitch/AI-chanpin/tree/main/challenge-4ca18f1d-ab-raw)。

## 目录结构与分工（总计 50 个 UTF-8 文本文件）

| 路径 | 作用 |
|---|---|
| `SKILL.md` | Agent Skill 入口（YAML frontmatter、官方容器布局兼容、`termlib.py` 快速路径、3 模式要点与 9 项无 Python 降级清单） |
| `SUBMISSION.md` | 按赛题要求撰写的「好任务 / 好作品 / 好效果」说明 |
| `GITHUB_URL.txt` | 本作品公开 GitHub 仓库位置与入口文件声明 |
| `LICENSE` | MIT 开源协议 |
| `resources/schema.md` | 7 个输出文件 + CSV 导出的逐字段定义、双状态分离规范与空白规范化逐字引文校验说明 |
| `resources/judgement-rules.md` | 8 条判定准则与正反例（含 `concept_mismatch`、`support_type`、合并追溯、`work_id` 去重、`access_failed`、「暂缓候选」与双状态分离） |
| `scripts/termlib.py` | 零第三方依赖一体化 CLI：`scaffold`、`finalize`、`export-csv`、`selftest` |
| `scripts/validate_outputs.py` | 零第三方依赖契约、外键闭环、`request_id` 覆盖率与逐字引文自动校验脚本 |
| `tasks/official/C01..C03/input.json` | 平台公开下载的官方 3 个案例 `input.json` 原样副本（见下方 SHA-256） |
| `tasks/selfbuilt/` | 基于真实开放获取文献自建的同构验证套件（`S01`/`S02`/`S03`、`L01` 累计建表任务及共用 `materials/` v1.1.0） |
| `runs/S01..S03/` | 使用 V2 Skill 在 `audit`/`build`/`maintain` 三模式上实际运行并通过校验的 3 组 7 文件产物 |
| `runs/L01/` | 当前最新扩充完成的 **24 条累计中英术语库**（24 收录 + 3 待补证 + 79 证据 + 暂缓候选清单） |
| `runs/ab-comparison.md` | 三案例 × 两轮（12 次运行）公平 A/B 增益对照实验报告 |
| `runs/ab-metrics.json` | 12 次 A/B 运行的机器可读全量指标与 `answer-key.json` SHA-256 记录 |

## 官方公开任务配置（SHA-256 冻结记录）

以下 3 个文件原样复制自平台 Wenyon 公开数据集 `paper2arm-task-challenge-4ca18f1d-03d28a89@1`（该公开数据集不含 `materials/` 文献材料，后者仅在评测容器内挂载）：

- `tasks/official/C01/input.json` — SHA-256: `e9890664b4cee350723237aded0e21d6fbc60ae23609d34fc6a7f723138fcd5a`
- `tasks/official/C02/input.json` — SHA-256: `1f0edc8eb90c68ed8f4c8d203fd4f67b8603975606e77035d7264f2b2004818d`
- `tasks/official/C03/input.json` — SHA-256: `bf4bcdb224265cfe36817faae45e5f751d77c808696c9157937941e882cc27a1`

## 已积累术语表与来源声明

由于平台公开数据集未分发主办方内部文献材料，本包在 `tasks/selfbuilt/` 下构建了**完全基于真实公开可获取文献**的同构验证集（领域同为「多孔材料的气体吸附与孔结构表征」，不冒充主办方材料；`materials/sources.json` v1.1.0 仅向既有 6 篇文献追加短摘录，未修改任何 v1.0.0 既有 ID）：

- **英文开放获取全文**：Cychosz & Thommes (2018, *Engineering*, doi:`10.1016/j.eng.2018.06.001`, OSTI OA)；*Global Challenges* (2026, doi:`10.1002/gch2.70171`, Europe PMC `PMC13695153`)。
- **英文受限来源**：Thommes et al. (2015, *Pure Appl. Chem.*, doi:`10.1515/pac-2014-1117`) 因出版商反爬拦截且无 OA 全文，如实标记为 `read_scope="abstract_only"` / `access_status="access_failed"`，仅摘录 OpenAlex 公开摘要。
- **中文开放获取全文**：刘金辉等 (2024, *离子交换与吸附*, doi:`10.16026/j.cnki.iea.2024020147`)；范文涛等 (2025, *黄金科学技术*, doi:`10.11872/j.issn.1005-2518.2025.01.231`)；曹涛涛等 (2015, *中国科学: 地球科学*, doi:`10.1360/zd-2015-45-2-139`)。

**当前最新累计术语库**位于 `runs/L01/`（延续 `runs/S03/` 的稳定 ID）：
- **延续 `runs/S03` 稳定 ID（7 条）**：`TERM-001` 微孔、`TERM-002` 介孔（已合并 `TERM-003` 中孔）、`TERM-004` BET比表面积、`TERM-005` 孔容（修正概念错配）、`TERM-006` 孔径分布、`TERM-007` 吸附等温线（补证完成）、`TERM-008` 回滞环；
- **新增扩充条目（17 条，`TERM-009`–`TERM-025`）**：大孔、比表面积、微孔孔容、介孔孔容、毛细凝聚、单层吸附、多层吸附、相对压力、物理吸附、脱附、BJH法、密度泛函理论法、I型等温线、IV型等温线、H2型回滞环、77 K氮气吸附、吸附剂；
- **待补证项（3 条，`pending.json`）**：`TERM-P01` IUPAC孔宽数值分类界限（`SRC-EN-03` `access_failed`）、`TERM-P02` `pore blocking` 与 `TERM-P03` `cavitation`（离线中文文献 `missing` 对应规范表达）。

## 安装、调用与 `termlib.py` 用法

1. **挂载使用**：将本目录挂载至 Agent Skill 路径（如 `/skills/weekly-skill`），Agent 读取 `SKILL.md` 即可按需触发。
2. **依赖要求**：核心 Skill 纯文本零依赖；脚本仅依赖 Python 3.8+ 标准库。
3. **常用命令**：

```bash
# 1. 一键初始化 7 文件骨架、归一化 sources.json 并打印待核清单
python scripts/termlib.py scaffold --input tasks/selfbuilt/S03/input.json --out runs/S03

# 2. 自动差异审计、更新 summary.md 统计块并运行全量校验
python scripts/termlib.py finalize --input tasks/selfbuilt/S03/input.json --out runs/S03

# 3. 单独校验任意输出目录（可选 --sources-text 核对本地全文）
python scripts/validate_outputs.py --case-dir runs/L01 --materials tasks/selfbuilt/L01/input.json

# 4. 导出扁平 UTF-8 CSV（aliases 与 evidence_ids 以 | 连接）
python scripts/termlib.py export-csv --case-dir runs/L01 --out /tmp/terminology_L01.csv

# 5. 运行内置 7 项端到端与异常负例自测
python scripts/termlib.py selftest
```

### `termlib.py selftest` 实测输出摘要

```text
=== TERMLIB SELFTEST REPORT ===
STATUS | CASE                                                 | DETAIL
--------------------------------------------------------------------------------------------
PASS   | (a) 合法小案例 scaffold/finalize/export-csv 通过            | rc=(0,0,0)
PASS   | (b) 缺失 input.json 写出 status=failed run-log 与 summary | rc=1, status=failed
PASS   | (c) 悬空 evidence_id 触发校验报错                            | errors=1
PASS   | (d) merge 缺少 merge_into 触发校验报错                       | errors=1
PASS   | (e) access_failed 来源声称 full_text 触发校验报错              | errors=1
PASS   | (f) maintain 模式漏答 request_id 触发校验报错                  | coverage=0.5
PASS   | (g) finalize 自动检出未登记变更并以空 reason 阻断通过                | rc=1, auto_changes=1
--------------------------------------------------------------------------------------------
SUMMARY: 7/7 passed
```

## 开源协议与版权声明

- 本 Skill 的文档、脚本、配置与结构化整理成果采用 **MIT License**（见 `LICENSE`）。
- 所引论文版权归原出版商与作者所有；本仓库与提交包不包含任何原始论文 PDF 或整篇全文文本，仅保留符合学术引用规范的有限原文短引文（单条 ≤ 200 字）及公开 DOI/OA 回查链接。
