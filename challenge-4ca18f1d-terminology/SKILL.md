---
name: bilingual-term-library
description: >
  Build, audit, and maintain evidence-backed Chinese-English scientific terminology libraries
  under the writing25-input@1.0 contract. Trigger when asked to construct a new bilingual
  terminology table from offline literature materials (mode=build), review/audit an existing
  legacy terminology table against sources (mode=audit), or execute structured terminology
  change requests with versioned audit trails (mode=maintain).
---

# 专业领域中英术语库建设 Skill (`bilingual-term-library` v2.0)

本 Skill 用于指导 Agent 在离线或受限文献环境下，按 `writing25-input@1.0` 契约完成专业领域中英术语库的**旧表审查（audit）**、**从零建表（build）**与**证据核查与维护（maintain）**，交付可核验、可回查、可复用的 7 文件标准化产物（并可一键导出 CSV）。

## 1. 适用范围与迁移说明

- **默认申报领域**：材料科学 — 多孔材料的气体吸附与孔结构表征（覆盖孔尺度与孔径分布、孔容与表面积、吸附表征曲线）。
- **跨领域迁移能力**：本 Skill 的脚手架工具、核验流程、状态词表、关联契约与校验脚本均与具体学科解耦；迁移至新领域时，只需替换冻结的 `input.json` 及对应 `materials/` 文献材料包，保持 `writing25-input@1.0` 结构即可复跑。
- **明确不处理**：不凭记忆编造未在离线材料中出现的文献引文或标准数值；在 `network_policy=offline_materials_only` 时不发起外部联网检索，也不声称已完成联网搜集；不处理二进制输出格式（如 `.xlsx`/`.docx`/`.pdf`）。

## 2. 输入读取规范（完整兼容官方容器布局）

执行时**第一步必须读取目标案例的 `input.json`**，所有相对路径均**相对于 `input.json` 所在目录**解析：

1. **核心配置字段**：读取 `case_id`、`mode`（`audit` / `build` / `maintain`）、`domain`、`subfield`、`scope`、`target_term_count`、`quantity_policy`、`network_policy`、`output_directory`。
2. **必查路径字段**：
   - `source_index`（通常为 `materials/sources.json`）
   - `existing_library`（`audit` / `maintain` 模式非空）
   - `evidence_file`（`audit` / `maintain` 模式非空）
   - `change_requests`（`maintain` 模式非空）
   - `instructions`（通常指向 `../../common/task-instruction.txt`）
   - `output_requirements`（通常指向 `../../common/output-requirements.md`）
3. **官方容器伴随目录/文件兼容规则**：
   - `materials/source-cards/`：与 `materials/sources.json` 是同一批来源的阅读版与结构化版，**严禁重复计数**；可结合来源卡核对语境，但统计来源条数与独立文献（`work_id`）数时须去重。
   - `materials/provenance.json`、`materials/brief.json`、`LICENSES.md`、`manifest.sha256`：存在时一并核查来源性质、版权范围与任务主题。
   - `templates/`（位于案例目录或上级公共目录）：**存在时输出顶层键与字段名必须优先对齐模板结构**，并同时满足本 Skill 的完整契约字段。
   - **同文去重**：同一论文的不同访问入口（如 OSTI PDF 与 DOI 落地页）共享同一 `work_id`，不得计作两篇独立研究。

## 3. 推荐快速路径（目标 ≤ 15 步，远低于 40 步预算）

本 Skill 配套零第三方依赖的 `scripts/termlib.py`（仅需 Python 3.8+ 标准库），推荐按以下 **4 阶段快速路径** 执行，显著减少样板读写步数并杜绝漏记变更与格式漂移：

1. **阶段 A：读入任务与一键脚手架（步骤 1–3）**
   - 读取目标案例的 `input.json` 及 `materials/sources.json`（按需读 `existing-library.json`、`existing-evidence.json`、`change-requests.json`、`brief.json`、`source-cards/`）。
   - 执行脚手架命令（自动归一化写出 `sources.json`、预填旧表/证据并打标 `review_status="unreviewed"`、生成 `run-log.json` 与 `summary.md` 骨架，并在 stdout 打印待核清单与变更请求清单）：
     ```bash
     python scripts/termlib.py scaffold --input <path/to/input.json> --out <output_directory> --model "<model_name>"
     ```
2. **阶段 B：内存综合核验（0 工具调用）**
   - 按 `resources/judgement-rules.md` 完成全部概念核对、重复词形归并、同文去重、`support_type` 区分、`pending.json` 准入以及 `audit`/`maintain` 变更理由撰写。
   - **数量范围控制**：将 `target_term_count` 作为范围控制上限，**正式收录数（`terms.json`）默认不超过 `target_term_count`**；若离线材料中还有额外证据充分的合格候选，将其列入 `summary.md` 的「**暂缓候选**」小节并说明暂缓理由（绝不为了凑数编造，也不无节制超量）。
   - **双状态分离**：每条术语明确区分收录状态 `status`（`collected` / `pending`）与整理者自检状态 `review_status`（初态 `unreviewed`，完成逐条核对后改为 `self_checked`）；`collected` 与 `self_checked` 均不代表第三方评审最终状态。
   - **审计问题结构化**：`audit` 模式下，旧表发现的每项问题均写入 `changes.json`，并附 `issue_type`（如 `duplicate` / `concept_mismatch` / `missing_source` / `boundary` / `access_limitation`）与 `basis`（判断依据摘要）。
3. **阶段 C：一次批量落盘（步骤 4–8）**
   - 一次写出核验定稿的 `terms.json`、`pending.json`、`evidence.json`、`changes.json`、`summary.md`（若 `sources.json` 已有脚本归一化生成，无需重复手写）。
   - 即使无待补证或无变更，也必须保留空数组文件（`{"terms": []}`、`{"changes": []}`）。
4. **阶段 D：自动差异审计、统计同步与全量校验（步骤 9–10）**
   - 运行收尾与校验命令（自动比对旧表与新表、对未登记修改自动补出 `auto_detected: true` 且空 `reason` 的变更项以阻断漏记、回填 `finished_at`、重写 `summary.md` 内 `<!-- stats:begin -->`…`<!-- stats:end -->` 统计块，并调用 `validate_outputs.py` 返回机器可读报告）：
     ```bash
     python scripts/termlib.py finalize --input <path/to/input.json> --out <output_directory> --model "<model_name>"
     ```
   - 若校验报错，仅针对报错项定向修正并复跑一次 `finalize` 直到退出码为 `0` 且 `"passed": true`。
   - 如需交付表格格式，可另运行 `python scripts/termlib.py export-csv --case-dir <output_directory> --out <path/to/terminology.csv>`。

> 若存在人工修订：将自动原始输出另存至 `<output_directory>/raw/`，并在修订记录中注明 `actor="human"`；若无人工修订，不建 `raw/`，在 `run-log.json` 写明「原始输出即最终输出，无人工修订」。

## 4. 三种模式操作要点

| 模式 | 核心目标 | 关键动作 | 禁止事项 |
|---|---|---|---|
| `audit` (C01/S01) | 审查旧表可回查性与概念准确性 | 运行 `scaffold` 载入旧表；逐条核验并改标 `review_status="self_checked"`；识别重复词形、`concept_mismatch`、缺来源条目与边界问题；在 `changes.json` 用 `issue_type` + `basis` 记录逐项审计问题与修订依据 | 不得将模拟旧表原封不动当成核验通过成果；不得静默删行；不得遗漏 `before`/`after` |
| `build` (C02/S02/L01) | 从离线原始文献语境建新表 | 从 `sources.json` / `source-cards/` 提取并确定规范中英表达、定义、边界、别名与证据链；控制正式收录数 ≤ `target_term_count`，超出合格候选写入 `summary.md`「暂缓候选」；证据不足者入 `pending.json` | 不得声称完成联网检索；不得为凑数量编造条目或引文 |
| `maintain` (C03/S03) | 按变更请求更新并维护旧表 | 逐条响应 `change_requests` 的全部 `request_id`（核对对应、合并词形、同文去重、边界核查、尝试新增、评估受限来源影响）；保留既有稳定 `term_id`；在 `changes.json` 记录 `request_id`、`before`、`after` 与 `merge_into` | 不得漏答任何 `request_id`；不得因来源 `access_failed` 编造引文或静默删除既有有效条目 |

## 5. 输出契约概要（详见 `resources/schema.md`）

输出目录必须包含以下 7 个 UTF-8 文本文件：

1. `terms.json`：`{"library_version": "...", "terms": [...]}`；每条含 `term_id`、`zh`、`en`、`subfield`、`definition`、`usage_boundary`、`aliases`（字符串数组）、`evidence_ids`（非空）、`status`（`"collected"`）、`status_reason`，推荐附 `review_status`（`"self_checked"`）。
2. `pending.json`：`{"terms": [...]}`；字段与 `terms.json` 一致，`status` 固定为 `"pending"`，`status_reason` 须显式指明 `missing`/`unread`/`access_failed`/`concept_mismatch` 原因。
3. `sources.json`：`{"sources": [...]}`；每条含 `source_id`、`work_id`、`language`、`link`、`read_scope`、`access_status`、`excerpts`（每项含 `excerpt_id`、`quote`、`locator`）。禁止 `access_status="access_failed"` 却声明 `read_scope="full_text"`。
4. `evidence.json`：`{"evidence": [...]}`；每条含 `evidence_id`、`term_id`、`source_id`、`excerpt_id`、`quote`（原文逐字短引文）、`locator`、`support_type`（`term_usage` / `definition` / `bilingual_mapping`）、`concept_note`。
5. `changes.json`：`{"changes": [...]}`；含 `change_id`、`action`、`target_id`、`reason`（非空）、可选 `request_id`/`issue_type`/`basis`/`auto_detected`/`actor`；修改/合并/转待补证必填 `before` 与 `after`，合并必填 `merge_into`。
6. `run-log.json`：含 `case_id`、`mode`、`model`、`tools`、`network_used`、`started_at`、`finished_at`、`human_revision`、`known_limitations`、`status`（`completed` / `partial` / `failed`）。
7. `summary.md`：含 `<!-- stats:begin -->`…`<!-- stats:end -->` 自动统计块、关键修订/审计清单、暂缓候选（如有）及未完成/受限说明。

## 6. 完成状态判定与异常处理

- **`completed`**：全部 7 个文件齐全、JSON 解析无误、外键关联闭环、引文逐字命中材料、所有 `change_requests` 覆盖率 100%、无未说明的 `auto_detected` 变更。
- **`partial`**：因步骤/时间接近预算上限或部分输入材料 `missing`/`access_failed` 导致部分候选仅能入 `pending.json` 或未完成全部核查；必须如实落盘当前有效产物，并在 `run-log.json` 与 `summary.md` 写明未完成范围与原因。
- **`failed`**：`input.json` 或核心 `source_index` 缺失/损坏导致无法解析任务；`termlib.py scaffold` 会自动写出 `status="failed"` 的 `run-log.json` 与 `summary.md` 并返回非零退出码，绝不伪造结果。

## 7. 工具链自检与无 Python 降级核对清单

### 7.1 常用脚本命令（仅需 Python 3.8+ 标准库）

```bash
# 1. 初始化脚手架并打印待核清单
python scripts/termlib.py scaffold --input <path/to/input.json> --out <output_directory>

# 2. 自动差异审计、更新统计块并运行全量校验（可选 --sources-text 核对本地全文）
python scripts/termlib.py finalize --input <path/to/input.json> --out <output_directory>

# 3. 单独运行输出校验
python scripts/validate_outputs.py --case-dir <output_directory> --materials <path/to/input.json>

# 4. 导出扁平 UTF-8 CSV（aliases 与 evidence_ids 用 | 连接）
python scripts/termlib.py export-csv --case-dir <output_directory> --out <output_directory>/terminology.csv

# 5. 运行内置正反例自测（验证合法流程与 6 类异常拦截）
python scripts/termlib.py selftest
```

### 7.2 无 Python 环境时的手工核对清单

若运行环境不可用 Python，跳过脚本调用并在交付前按以下 9 项逐一自查：
1. 7 个文件齐全且 UTF-8 编码、JSON 语法合法，`summary.md` 非空；
2. `terms.json` 与 `pending.json` 中 `term_id` 全局唯一，每条具备全部 10 个核心字段及 `review_status="self_checked"`，`aliases` 为字符串数组；
3. `terms.json` 每条 `status="collected"` 且 `evidence_ids` 非空，条目总数未无故超出 `target_term_count`（超出合格候选已记入 `summary.md`「暂缓候选」）；`pending.json` 每条 `status="pending"` 且 `status_reason` 明确；
4. 所有 `evidence_ids` 均能在 `evidence.json` 找到，每条 `evidence` 的 `source_id` + `excerpt_id` 均能在 `sources.json` 找到且 `quote` 逐字一致；
5. `support_type` 仅取值 `term_usage`、`definition`、`bilingual_mapping`；
6. 所有 `quote` 均逐字取自输入材料，无编者转述、无记忆编造，且不存在 `access_status="access_failed"` 却宣称 `read_scope="full_text"`；
7. 同一论文多入口共享同一 `work_id` 且未重复计篇，`source-cards/` 与 `sources.json` 未重复计篇；
8. `changes.json` 中每条 `reason` 非空，所有修改/合并/转待补证均含 `before`/`after`（合并另含 `merge_into`），`audit` 标明 `issue_type` 与 `basis`，`maintain` 覆盖全部 `request_id`；
9. `run-log.json` 与 `summary.md` 如实反映 `network_used=false`、`read_scope` 限制及未完成项。
