---
name: bilingual-term-library
description: >
  Build, audit, and maintain evidence-backed Chinese-English scientific terminology libraries
  under the writing25-input@1.0 contract. Trigger when asked to construct a new bilingual
  terminology table from offline literature materials (mode=build), review/audit an existing
  legacy terminology table against sources (mode=audit), or execute structured terminology
  change requests with versioned audit trails (mode=maintain).
---

# 专业领域中英术语库建设 Skill (`bilingual-term-library`)

本 Skill 用于指导 Agent 在离线或受限文献环境下，按 `writing25-input@1.0` 契约完成专业领域中英术语库的**旧表审查（audit）**、**从零建表（build）**与**证据核查与维护（maintain）**，交付可核验、可回查、可复用的 7 文件标准化产物。

## 1. 适用范围与迁移说明

- **默认申报领域**：材料科学 — 多孔材料的气体吸附与孔结构表征（覆盖孔尺度与孔径分布、孔容与表面积、吸附表征曲线）。
- **跨领域迁移能力**：本 Skill 的 7 步核验流程、状态词表、关联契约与校验脚本均与具体学科解耦；迁移至新领域时，只需替换冻结的 `input.json` 及对应 `materials/` 文献材料包，保持 `writing25-input@1.0` 结构即可复跑。
- **明确不处理**：不凭记忆编造未在离线材料中出现的文献引文或标准数值；在 `network_policy=offline_materials_only` 时不发起外部联网检索，也不声称已完成联网搜集；不处理二进制输出格式（如 `.xlsx`/`.docx`/`.pdf`）。

## 2. 输入读取规范（与评测容器布局对齐）

执行时**第一步必须读取目标案例的 `input.json`**，并按以下规则定位全部材料（所有相对路径均**相对于 `input.json` 所在目录**解析）：

1. **核心配置字段**：读取 `case_id`、`mode`（`audit` / `build` / `maintain`）、`domain`、`subfield`、`scope`、`target_term_count`、`quantity_policy`、`network_policy`、`output_directory`。
2. **必查路径字段**：
   - `source_index`（通常为 `materials/sources.json`）
   - `existing_library`（`audit` / `maintain` 模式非空）
   - `evidence_file`（`audit` / `maintain` 模式非空）
   - `change_requests`（`maintain` 模式非空）
   - `instructions`（通常指向 `../../common/task-instruction.txt`）
   - `output_requirements`（通常指向 `../../common/output-requirements.md`）
3. **可选伴随目录/文件检查**：同级检查是否存在 `materials/source-cards/`、`materials/brief.json`、`materials/provenance.json` 以及 `templates/`（或其上级公共目录中的 `templates/`）。
   - 若存在 `templates/`，输出字段与顶层键必须严格兼容模板结构（并满足本 Skill 第 6 节字段要求）。
   - **禁止重复计数**：`materials/source-cards/` 与 `materials/sources.json` 是同一批来源的阅读版与结构化版，统计来源数量时必须去重，不得重复计数。
   - **同文去重**：同一论文的不同访问入口（如 OSTI PDF 与 DOI 落地页）共享同一 `work_id`，不得计作两篇独立研究。

## 3. 7 步标准执行流程（适配 40 步预算）

为在官方预算（每案例 ≤ 40 步、20 分钟）内一次稳定跑通，必须采用**批量读取 → 内存综合 → 一次落盘 → 自动校验**的高效节奏：

1. **读取任务与批量读入材料（步骤 1–4）**
   - 读取 `input.json`、公共说明文件、`sources.json`、`existing-library.json`、`existing-evidence.json`、`change-requests.json`（按需）及 `brief.json` / `source-cards/`（如有）。
   - 核查 `network_policy` 与 `output_directory`，确认输出目录不覆盖原始材料。
2. **整理候选术语与问题清单（内存完成）**
   - `audit`：逐条扫描 `existing_library`，识别重复词形、中英错配、缺学术证据、越界或过时定义。
   - `build`：围绕 `scope` 与 `brief.json`（如有）从来源原文提取候选术语，以 `target_term_count` 作为范围控制而非硬性凑数指标。
   - `maintain`：逐条解析 `change-requests.json` 的每项请求，建立 `request_id → 目标对象 → 处置策略` 映射表。
3. **读取证据并严格定位（内存完成）**
   - 逐字摘录原文短句作为 `quote`（严禁放编者转述或意译），记录精确 `locator`（页码/章节/图表号）与 `read_scope`（如 `full_text`、`abstract_only`、`metadata_only`）。
   - 区分三种 `support_type`：`definition`（明确定义或机理界定）、`bilingual_mapping`（双语标题/表题/图题/关键词直接对照）、`term_usage`（单语语境用法）。**仅出现关键词不等于定义已核实。**
4. **核对概念、归并词形与判定状态（遵循 `resources/judgement-rules.md`）**
   - **中英概念对齐**：检查中文与英文外延是否一致；若宽概念误配窄概念（例如将“总孔容”配为 `micropore volume`），必须标记 `concept_mismatch` 并按证据修正或转入 `pending.json`。
   - **重复词形归并**：确认两词形指向同一物理概念后方可执行合并（如“中孔”并入“介孔”的 `aliases`），必须保留主条目的稳定 `term_id` 并在 `changes.json` 中写明 `merge_into`、理由与合并去向，禁止静默删除。
   - **标准状态词表**：材料/证据缺陷统一使用固定词表：
     - `missing`：未提供对应内容或证据；
     - `unread`：材料存在但未实际读取；
     - `access_failed`：受付费墙、反爬或权限限制无法获取全文；
     - `concept_mismatch`：中英文概念外延确有不对应或冲突。
   - **待补证准入**：缺少可靠学术证据、关键定义/数值边界因 `access_failed` 无法核实、或存在未解决 `concept_mismatch` 的条目，必须进入 `pending.json`（`status="pending"`）并在 `status_reason` 明确说明缺失证据或冲突详情。**绝不为了凑足 `target_term_count` 编造术语或引文。**
5. **一次写出全部 7 个规范文件（步骤 5–11）**
   - 按 `output_directory` 写出 `terms.json`、`pending.json`、`sources.json`、`evidence.json`、`changes.json`、`run-log.json`、`summary.md`。
   - 即使无待补证或无变更，也必须保留空数组文件（`{"terms": []}`、`{"changes": []}`）。
6. **检查关联与引文逐字一致性（步骤 12）**
   - 运行校验脚本 `scripts/validate_outputs.py`（见第 7 节）；若报错，仅针对报错项定向修正并复检一次。
7. **保存运行记录与版本变化**
   - 在 `run-log.json` 如实记录模型、工具、模式、是否联网、起止时间、已知限制及人工修订状态。
   - 若存在人工修订：将自动原始输出另存至 `<output_directory>/raw/`，并在修订记录中注明 `actor="human"`；若无人工修订，不建 `raw/`，在 `run-log.json` 写明「原始输出即最终输出，无人工修订」。

## 4. 三种模式操作要点

| 模式 | 核心目标 | 关键动作 | 禁止事项 |
|---|---|---|---|
| `audit` (C01/S01) | 审查旧表可回查性与概念准确性 | 逐条核验 `existing_library` 与 `existing_evidence`；识别重复词形、`concept_mismatch`、缺来源条目；输出修订后 `terms.json`、`pending.json` 及逐项审计 `changes.json` | 不得直接把模拟旧表原封不动当成核验通过成果；不得静默删行 |
| `build` (C02/S02) | 从离线原始文献语境建新表 | 从 `sources.json` / `source-cards/` 提取并确定规范中英表达、定义、边界、别名与证据链；无法充分确认者入 `pending.json`；`changes.json` 可为空数组 | 不得声称完成联网检索；不得为凑数量编造条目或引文 |
| `maintain` (C03/S03) | 按变更请求更新并维护旧表 | 逐条响应 `change_requests`（核对对应、合并词形、同文去重、边界核查、尝试新增、评估受限来源影响）；尽量保留既有稳定 `term_id`；在 `changes.json` 记录 `before`、`after` 与 `merge_into` | 不得因来源 `access_failed` 编造引文，也不得因此静默删除既有有效条目 |

## 5. 输出契约概要（详见 `resources/schema.md`）

输出目录必须包含以下 7 个 UTF-8 文本文件：

1. `terms.json`：`{"library_version": "...", "terms": [...]}`；每条含 `term_id`、`zh`、`en`、`subfield`、`definition`、`usage_boundary`、`aliases`、`evidence_ids`、`status`（`"collected"`）、`status_reason`（注：`collected` 仅代表整理者收录，不代表第三方评审状态）。
2. `pending.json`：`{"terms": [...]}`；字段与 `terms.json` 一致，`status` 固定为 `"pending"`，`status_reason` 说明缺什么证据或存在什么冲突。
3. `sources.json`：`{"sources": [...]}`；每条含 `source_id`、`work_id`、`language`、`link`、`read_scope`、`excerpts`（每项含 `excerpt_id`、`quote`、`locator`），受限时附 `access_status`（如 `access_failed`）与说明。
4. `evidence.json`：`{"evidence": [...]}`；每条含 `evidence_id`、`term_id`、`source_id`、`excerpt_id`、`quote`、`locator`、`support_type`（`term_usage` / `definition` / `bilingual_mapping`）、`concept_note`。
5. `changes.json`：`{"changes": [...]}`；记录新增、修改、合并、转待补证、同文去重与受限评估，修改/合并/转待补证必须包含 `before` 与 `after`，合并必须包含 `merge_into`。
6. `run-log.json`：含 `case_id`、`mode`、`model`、`tools`、`network_used`、`started_at`、`finished_at`、`human_revision`、`known_limitations`、`status`（`completed` / `partial` / `failed`）。
7. `summary.md`：汇总完成情况、收录与待补证数量、独立文献（`work_id`）数、关键修订与未完成/受限说明。

## 6. 完成状态判定与异常处理

- **`completed`**：全部 7 个文件齐全、JSON 解析无误、所有 `evidence_ids`/`source_id`/`excerpt_id` 关联完整、引文逐字命中材料、全部 `change_requests`（如有）均已逐条响应。
- **`partial`**：因步骤/时间接近预算上限或部分输入材料 `missing`/`access_failed` 导致部分候选仅能入 `pending.json` 或未完成全部核查；必须如实落盘当前有效产物，并在 `run-log.json` 与 `summary.md` 写明未完成范围与原因。
- **`failed`**：`input.json` 或核心 `source_index` 缺失/损坏导致无法解析任务；必须写出 `run-log.json`（含错误原因）与 `summary.md` 报告失败，不伪造结果。

## 7. 校验脚本与无 Python 降级核对清单

### 7.1 自动校验命令（仅需 Python 3 标准库）

```bash
python scripts/validate_outputs.py \
  --case-dir <output_directory> \
  --materials <path/to/input.json>
```

若在本地拥有提取后的全文 `.txt` 目录，可追加 `--sources-text <fulltext_dir>` 进行去除空白后的逐字子串校验。退出码 `0` 且 `"passed": true` 表示通过。

### 7.2 无 Python 环境时的手工核对清单

若运行环境不可用 Python，在交付前按以下 8 项逐一自查：
1. 7 个文件齐全且 UTF-8 编码、JSON 语法合法，`summary.md` 非空；
2. `terms.json` 与 `pending.json` 中 `term_id` 全局唯一，且每条具备全部 10 个字段；
3. `terms.json` 每条 `status="collected"` 且 `evidence_ids` 非空；`pending.json` 每条 `status="pending"` 且 `status_reason` 明确；
4. 所有 `evidence_ids` 均能在 `evidence.json` 找到，每条 `evidence` 的 `source_id` + `excerpt_id` 均能在 `sources.json` 找到且 `quote` 一致；
5. `support_type` 仅取值 `term_usage`、`definition`、`bilingual_mapping`；
6. 所有 `quote` 均逐字取自输入材料，无编者转述、无记忆编造；
7. 同一论文多入口共享同一 `work_id` 且未重复计篇；`changes.json` 中所有修改/合并均含 `before`/`after`（合并另含 `merge_into`）；
8. `run-log.json` 与 `summary.md` 如实反映 `network_used=false`、`read_scope` 限制及未完成项。
