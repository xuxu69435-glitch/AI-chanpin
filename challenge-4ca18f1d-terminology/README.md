# 专业领域中英术语库建设 Skill (`bilingual-term-library`)

本目录是参加 **玻尔 AI 产品挑战赛 · 12月赛（赛题 ID：`challenge-4ca18f1d`）** 的完整 Skill 交付包，面向「多孔材料的气体吸附与孔结构表征」领域（流程可迁移至其他科研领域），支持 `writing25-input@1.0` 契约下的 `audit`（旧表审查）、`build`（文献建表）与 `maintain`（变更维护）三种模式。

## 目录结构与分工

| 路径 | 作用 |
|---|---|
| `SKILL.md` | Agent Skill 入口（含标准 YAML frontmatter、7 步流程、3 模式操作要点与降级核对清单） |
| `SUBMISSION.md` | 按赛题要求撰写的「好任务 / 好作品 / 好效果」说明 |
| `GITHUB_URL.txt` | 本作品公开 GitHub 仓库位置与入口文件声明 |
| `LICENSE` | MIT 开源协议 |
| `resources/schema.md` | 7 个输出文件的逐字段定义、示例与空白规范化逐字引文校验说明 |
| `resources/judgement-rules.md` | 中英概念核对、词形合并、同文去重、`pending` 准入与 `access_failed` 处置规则及正反例 |
| `scripts/validate_outputs.py` | 零第三方依赖（仅 Python 3 标准库）的输出契约、关联完整性与逐字引文校验脚本 |
| `tasks/official/C01..C03/input.json` | 平台公开下载的官方 3 个案例 `input.json` 原样副本（见下方 SHA-256） |
| `tasks/selfbuilt/` | 选手基于真实开放获取文献自建的同构验证套件（`S01`/`S02`/`S03` 及共用 `materials/`） |
| `runs/S01..S03/` | 使用本 Skill 在自建验证集上实际运行并通过校验的 3 组 7 文件产物；其中 `runs/S03/` 即为当前积累完成的最新中英术语库 |
| `runs/ab-comparison.md` | 在 `S02`（build 模式）上开展的同模型、同输入基础 Agent vs Skill Agent 对照实验报告 |

## 官方公开任务配置（SHA-256 冻结记录）

以下 3 个文件原样复制自平台 Wenyon 公开数据集 `paper2arm-task-challenge-4ca18f1d-03d28a89@1`（该公开数据集不含 `materials/` 文献材料，后者仅在评测容器内挂载）：

- `tasks/official/C01/input.json` — SHA-256: `e9890664b4cee350723237aded0e21d6fbc60ae23609d34fc6a7f723138fcd5a`
- `tasks/official/C02/input.json` — SHA-256: `1f0edc8eb90c68ed8f4c8d203fd4f67b8603975606e77035d7264f2b2004818d`
- `tasks/official/C03/input.json` — SHA-256: `bf4bcdb224265cfe36817faae45e5f751d77c808696c9157937941e882cc27a1`

## 已积累术语表与来源声明

由于平台公开数据集未分发主办方内部文献材料，本包在 `tasks/selfbuilt/` 下构建了**完全基于真实公开可获取文献**的同构验证集（领域同为「多孔材料的气体吸附与孔结构表征」，不冒充主办方材料）：

- **英文开放获取全文**：Cychosz & Thommes (2018, *Engineering*, doi:`10.1016/j.eng.2018.06.001`, OSTI OA)；*Global Challenges* (2026, doi:`10.1002/gch2.70171`, Europe PMC `PMC13695153`)。
- **英文受限来源**：Thommes et al. (2015, *Pure Appl. Chem.*, doi:`10.1515/pac-2014-1117`) 因出版商反爬拦截且无 OA 全文，如实标记为 `read_scope="abstract_only"` / `access_status="access_failed"`，仅摘录 OpenAlex 公开摘要。
- **中文开放获取全文**：刘金辉等 (2024, *离子交换与吸附*, doi:`10.16026/j.cnki.iea.2024020147`)；范文涛等 (2025, *黄金科学技术*, doi:`10.11872/j.issn.1005-2518.2025.01.231`)；曹涛涛等 (2015, *中国科学: 地球科学*, doi:`10.1360/zd-2015-45-2-139`)。

**当前最新积累的术语库**位于 `runs/S03/`（`terms.json`、`pending.json`、`evidence.json`、`sources.json`、`changes.json`），其中条目演进关系如下：
- **已有并保留（稳定 ID）**：`TERM-001`（微孔 / micropore）、`TERM-002`（介孔 / mesopore，已合并 `TERM-003` 中孔作为别名）、`TERM-004`（BET比表面积 / BET surface area）、`TERM-006`（孔径分布 / pore size distribution）；
- **修订/补证**：`TERM-005`（由旧表错配的“总孔容 / micropore volume”修正为“孔容 / pore volume”并明确 `Vt`/`Vmicro`/`Vmeso` 边界）、`TERM-007`（吸附等温线 / adsorption isotherm，由旧表无学术证据补齐为双语文献证据）；
- **新增收录**：`TERM-008`（回滞环 / hysteresis loop，含别名“滞后环 / 迟滞回路”）；
- **待补证（`pending.json`）**：`TERM-P01`（IUPAC 孔宽数值分类界限 `< 2 nm` / `2–50 nm` / `> 50 nm` 与 BET 一致性准则，因 `SRC-EN-03` 全文 `access_failed` 未凭记忆补写）。

## 安装、加载与最小调用示例

1. **在支持 Agent Skill 的环境中加载**：将本目录挂载至 Skill 目录（如 Harbor 评测中的 `/skills/weekly-skill`），Agent 读取根目录 `SKILL.md` 即可按需触发。
2. **依赖要求**：核心 Skill 纯文本零依赖；自动校验脚本 `scripts/validate_outputs.py` 仅需 Python 3.10+ 标准库（无 Python 时按 `SKILL.md` 第 7.2 节手工清单自检）。
3. **最小调用示例**：
   - 输入：向 Agent 提供任务指令与 `tasks/selfbuilt/S02/input.json` 路径；
   - 执行：Agent 读取 `SKILL.md` → 批量读取 `input.json` 及 `../materials/sources.json` → 写出 7 个输出文件；
   - 校验：
     ```bash
     python scripts/validate_outputs.py \
       --case-dir runs/S02 \
       --materials tasks/selfbuilt/S02/input.json
     ```
   - 示意输出：校验脚本返回 `{"passed": true, "metrics": {"required_files_present": "7/7", "evidence_link_rate": 1.0, "material_quote_match_rate": 1.0, ...}}`（示例基于本包实际运行结构，真实结果见 `runs/S02/`）。

## 复用到其他科研领域

1. 复制 `tasks/selfbuilt/S01..S03/input.json` 结构，更新 `domain`、`subfield`、`scope` 与 `target_term_count`；
2. 准备该领域的 `materials/sources.json`（及可选 `source-cards/`、`existing-library.json`、`change-requests.json`），确保 `quote` 均逐字取自真实文献；
3. 调用 `bilingual-term-library` Skill 并用 `scripts/validate_outputs.py` 验收即可，无需修改 `SKILL.md` 或校验脚本。

## 限制与失败处理

- **离线边界**：`network_policy=offline_materials_only` 时无法验证材料包外的新文献，缺失项只能进入 `pending.json`。
- **PDF 提取空白差异**：跨行断词与多余空格通过“去除全部空白后子串比对”处理，但若源 PDF 存在 OCR 乱码或字形映射错误，则需人工核查并在 `run-log.json` 中以 `actor="human"` 记录。
- **预算超限保护**：接近 40 步或 20 分钟预算时应立即落盘已完成部分并将 `run-log.json` 标为 `partial`，切忌空手超时。
