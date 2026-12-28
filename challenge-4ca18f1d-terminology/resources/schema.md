# 输出契约与字段定义 (`writing25-input@1.0`)

本文档依据官方 `output-requirements.md` 逐字段定义 7 个标准 UTF-8 输出文件，并说明校验脚本的引文比对规范。所有文件写至 `input.json` 指定的 `output_directory`，不覆盖原始材料。

## 1. `terms.json`

存放当前已收录（`status="collected"`）的术语条目。`collected` 表示整理者已完成当前材料内的核验并收录，不代表第三方评审最终状态。

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `library_version` | string | 是 | 术语库版本号，如 `"1.0.0"` |
| `terms` | array | 是 | 术语对象列表，每条包含下表 10 个字段 |
| `terms[].term_id` | string | 是 | 稳定唯一 ID（如 `"TERM-001"`）；维护时尽量保留旧 ID |
| `terms[].zh` | string | 是 | 规范中文术语 |
| `terms[].en` | string | 是 | 规范英文术语 |
| `terms[].subfield` | string | 是 | 所属子方向（对应 `input.json` 的 `scope`） |
| `terms[].definition` | string | 是 | 依据原文证据提炼的简要定义（不得超出材料证据） |
| `terms[].usage_boundary` | string | 是 | 使用条件、适用范围、模型前提或受限边界说明 |
| `terms[].aliases` | array[string] | 是 | 同义词、常见缩写或合并自旧表的重复词形 |
| `terms[].evidence_ids` | array[string] | 是 | 关联的 `evidence_id` 列表；`collected` 条目不得为空 |
| `terms[].status` | string | 是 | 固定为 `"collected"` |
| `terms[].status_reason` | string | 是 | 收录依据说明（可附评审状态字段 `review_status` 单独记录） |

示例：
```json
{
  "library_version": "1.0.0",
  "terms": [
    {
      "term_id": "TERM-004",
      "zh": "BET比表面积",
      "en": "BET surface area",
      "subfield": "孔容与表面积",
      "definition": "利用 Brunauer–Emmett–Teller (BET) 方程由气体物理吸附等温线估算的比表面积指标。",
      "usage_boundary": "对含微孔吸附剂仅应视为表观“BET area”，不直接等同于探针可及真实表面积。",
      "aliases": ["比表面积", "BET area"],
      "evidence_ids": ["EV-001", "EV-002"],
      "status": "collected",
      "status_reason": "具备英文机理综述与中文双语表题直接对照证据。"
    }
  ]
}
```

## 2. `pending.json`

存放证据不足、存在 `concept_mismatch` 或因 `access_failed` 暂无法定论的条目。即使没有待补证项也必须保留 `{"terms": []}`。

- 顶层字段：`{"terms": [...]}`
- 元素字段与 `terms.json` 完全相同，区别在于 `status` 固定为 `"pending"`，`evidence_ids` 可为空数组，`status_reason` 必须明确写清缺失证据类型（`missing` / `unread` / `access_failed` / `concept_mismatch`）与待补证方向。

## 3. `sources.json`

记录全部引用文献与原文短摘录（每条短引文建议 ≤ 200 字，不放全文）。

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `sources[].source_id` | string | 是 | 来源条目唯一 ID（如 `"SRC-EN-01"`） |
| `sources[].work_id` | string | 是 | 论文/著作级稳定 ID；同一论文的不同入口共享同一 `work_id`，防重复计数 |
| `sources[].language` | string | 是 | 语种代码（`"zh"` / `"en"`） |
| `sources[].link` | string | 是 | DOI 或开放获取回查链接 |
| `sources[].read_scope` | string | 是 | 实际阅读范围：`full_text` / `abstract_only` / `keywords_only` / `metadata_only` |
| `sources[].access_status` | string | 推荐 | 取值 `accessible` / `missing` / `unread` / `access_failed` |
| `sources[].excerpts` | array | 是 | 原文短引文列表，每项含 `excerpt_id`、`quote`、`locator` |

## 4. `evidence.json`

建立术语条目与来源摘录的多对多可核验映射。

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `evidence[].evidence_id` | string | 是 | 证据唯一 ID |
| `evidence[].term_id` | string | 是 | 关联术语 ID（须存在于 `terms.json`、`pending.json` 或 `changes.json` 合并记录中） |
| `evidence[].source_id` | string | 是 | 关联 `sources.json` 的 `source_id` |
| `evidence[].excerpt_id` | string | 是 | 关联对应来源的 `excerpt_id` |
| `evidence[].quote` | string | 是 | 逐字复制的原文短引文；**严禁放入编者转述** |
| `evidence[].locator` | string | 是 | 具体位置（页码、章节、图/表编号或摘要句序） |
| `evidence[].support_type` | string | 是 | 仅允许 `term_usage`、`definition`、`bilingual_mapping` |
| `evidence[].concept_note` | string | 是 | 说明该摘录如何支撑定义、用法、边界或中英对应 |

## 5. `changes.json`

记录新增、修订、合并、转待补证、同文去重或受限来源影响评估。建新表无变更时输出 `{"changes": []}`。

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `changes[].change_id` | string | 是 | 变更唯一 ID |
| `changes[].request_id` | string | 维护时推荐 | 对应的 `change-requests.json` 请求编号 |
| `changes[].action` | string | 是 | `add` / `update` / `merge` / `move_to_pending` / `deduplicate_source` / `assess_limitation` / `audit_flag` |
| `changes[].target_id` | string | 是 | 被操作的 `term_id` 或 `source_id` |
| `changes[].merge_into` | string | `merge` 时必填 | 合并去向的目标 `term_id` |
| `changes[].before` | object/null | 修改/合并/转待补证必填 | 变更前快照 |
| `changes[].after` | object/null | 修改/合并/转待补证必填 | 变更后快照 |
| `changes[].reason` | string | 是 | 变更理由与判断依据 |
| `changes[].evidence_ids` | array[string] | 推荐 | 支撑该变更的证据 ID 列表 |
| `changes[].actor` | string | 推荐 | `"agent"` 或 `"human"`（人工修订必须标 `actor="human"`） |

## 6. `run-log.json`

记录执行环境、过程与边界：
- 必填字段：`case_id`、`mode`、`model`、`tools`、`network_used`、`started_at`、`finished_at`、`human_revision`、`known_limitations`、`status`（`completed` / `partial` / `failed`）。
- 若存在人工修订：需将自动原始输出另存至 `<output_directory>/raw/`，并在 `human_revision` 中列出人工修改项且标明 `actor="human"`；若无人工修订，明确写明「原始输出即最终输出，无人工修订」。

## 7. `summary.md`

面向评审与用户的可读摘要，需包含：完成状态、收录条目数、待补证条目数、来源条目数与去重后独立文献（`work_id`）数、关键修订与合并清单、未完成部分或来源受限说明。

## 8. 逐字引文空白规范化校验规则

PDF 文本提取常在中英文间夹杂断行或多余空格。本 Skill 配套的 `scripts/validate_outputs.py` 在执行 `--materials` 和 `--sources-text` 核验时，统一采用**空白规范化逐字匹配**：
- 对 `quote` 与源文本均先移除全部空白字符（`re.sub(r"\s+", "", text)`），**不修改任何实词、标点或符号**，再验证 `quote` 是否为源文本的精确子串。
- 摘录制作时同样仅清除 PDF 提取产生的断行与多余空格，严禁改字、删词或用省略号拼接非连续句段。
