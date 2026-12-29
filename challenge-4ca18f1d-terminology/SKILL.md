---
name: bilingual-term-library
description: >
  Build, audit, and maintain evidence-backed Chinese-English scientific terminology libraries
  under the writing25-input@1.0 contract. Trigger when asked to construct a new bilingual
  terminology table from offline literature materials (mode=build), review/audit an existing
  legacy terminology table against sources (mode=audit), or execute structured terminology
  change requests with versioned audit trails (mode=maintain).
---

# 专业领域中英术语库建设 Skill (`bilingual-term-library` v3.0)

本 Skill 指导 Agent 在离线或受限文献环境下，按 `writing25-input@1.0` 契约完成专业领域中英术语库的**旧表审查（`audit`）**、**从零建表（`build`）**与**证据核查与维护（`maintain`）**，通过容器原生的 `termlib.py` 工具链在 **4–6 个工具步数内** 交付零契约错误、100% 原文可回查的 7 文件标准化产物。

## 1. 适用范围、跨领域迁移与禁止边界

- **默认申报领域**：材料科学 — 多孔材料的气体吸附与孔结构表征（孔尺度与孔径分布、孔容与表面积、吸附表征曲线）。
- **跨领域零改动迁移**：`termlib.py` 与 `validate_outputs.py` 与学科完全解耦（内置 `selftest` 已验证电化学储能锂电池 SEI 等跨学科迁移）；切换领域只需提供冻结的 `input.json` 与对应 `materials/`。
- **严格红线**：
  - `network_policy=offline_materials_only` 时严禁联网检索，亦严禁在报告中声称已完成外部联网搜集；
  - 严禁为凑足 `target_term_count` 凭记忆编造术语、数值标准（如未见原文的 IUPAC `< 2 nm` / `2–50 nm` / `> 50 nm`）或引文；严禁将编者转述放入 `quote`；
  - 严禁将模拟旧表（见 `provenance.json`）冒充为整理者真实既有积累成果；
  - 严禁对 `access_status="access_failed"` 的来源宣称 `read_scope="full_text"`，亦严禁因某篇文献访问受限而静默删除由其他全文充分支撑的有效条目。

## 2. 容器原生脚本定位与路径规则（必读，杜绝 `FileNotFoundError`）

1. **脚本绝对路径定位**：`scripts/termlib.py` 与 `scripts/validate_outputs.py` 位于 **本 `SKILL.md` 所在目录**（Harbor 评测容器中通常挂载在 `/skills/weekly-skill` 或 `/app/submission`，而当前工作目录 `cwd` 常为 `/app` 或 `/app/work`）。**严禁在未确认 `cwd` 时直接裸跑 `python scripts/termlib.py`！**
   - **Linux / 容器 Shell 标准调用方式**：
     ```bash
     SKILL_DIR="/skills/weekly-skill"; [ -f "$SKILL_DIR/scripts/termlib.py" ] || SKILL_DIR="/app/submission"
     PY_BIN="$(command -v python3 || command -v python)"
     "$PY_BIN" -B "$SKILL_DIR/scripts/termlib.py" <subcommand> ...
     ```
   - **本地自定义目录 / Windows PowerShell**：直接使用你刚读取的 `SKILL.md` 所在父目录 `<SKILL_DIR>/scripts/termlib.py`，以 `python -B "<SKILL_DIR>/scripts/termlib.py" ...` 调用。
2. **输入与输出路径解析**：
   - **输入路径**（`source_index`、`existing_library`、`evidence_file`、`change_requests`、`instructions`、`output_requirements`）：一律**相对于 `input.json` 所在目录**解析（`termlib.py` 已自动完成）。
   - **输出目录（`--out`）**：若宿主/评测提示词明确指定了输出目录，必须原样作为 `--out <DIR>` 传入；若未额外指定，对容器内 `environment/cases/C0X/input.json`（`output_directory: "outputs/C0X"`），传入 `--out /app/outputs/C0X`（或当前工作目录下的 `outputs/C0X`），**绝不覆盖原始 `materials/`**。

## 3. 4 步极速执行闭环（推荐路径：总计 4–6 次工具调用，远低于 40 步预算）

**重要提效铁律（严格遵守，严禁浪费工具步数）**：
1. **直接跑 `scaffold`，勿预读 `materials/*`**：`termlib.py scaffold` 会一次性将 `input.json`、全部去重文献与 `excerpts`（已自动合并 `source-cards/*`）、`provenance.json`、`brief.json`、旧表条目及变更请求同时输出至 stdout 与 `<target_output_dir>/_digest.md`（若终端对 stdout 做了中间截断，只需 `read_file` 读取一次 `<target_output_dir>/_digest.md` 即可获得 100% 完整信息，`apply` 会自动清理该临时文件），**不要**逐个 `read_file` 读取 `materials/` 下任何文件；
2. **勿读脚本源码与 `schema.md`**：本节已完整定义 `_decisions.json` 规范，`termlib.py` 与 `validate_outputs.py` 已内置全部字段补全与契约校验，**不要**耗费步数读取 `scripts/termlib.py`、`scripts/validate_outputs.py` 或 `resources/schema.md`；
3. **一次 `apply` 通过即直接汇报**：步骤 4 运行 `termlib.py apply` 返回 `"passed": true`（退出码 `0`）即代表 7 个规范文件已完整落盘、`_decisions.json` 已自动清理且 100% 通过校验，**不要**再运行目录罗列（`ls`/`Get-ChildItem`）或回读 `run-log.json`/`summary.md`！

### 步骤 1：一键脚手架与全景材料摘要（1 次命令调用）

```bash
"$PY_BIN" -B "$SKILL_DIR/scripts/termlib.py" scaffold \
  --input <path/to/input.json> \
  --out <target_output_dir> \
  --model "<actual_model_name>"
```

该命令自动完成：
- 自动探测 `templates/`（如 `../../common/templates/`）并对齐全部 JSON 顶层模板键；
- 归一化写出 `sources.json`（自动合并 JSON 来源卡摘录，标注重复 `work_id` 与 `access_failed` 来源，**`source-cards/` 与 `sources.json` 同源绝不重复计篇**）；
- 预填旧表（标 `review_status="unreviewed"`）并写入离线搜集范围与 `provenance` 声明；
- 在 stdout 完整打印所有来源与摘录、来源卡全文、旧表异常标记（缺证据/重复词形/概念错配嫌疑）、`brief.json` 主题或 `change-requests.json` 全部 `request_id`。

### 步骤 2：内存综合核验（0 次工具调用，遵循 8 条核心准则）

1. **概念等值对齐（`concept_mismatch`）**：严禁宽词配窄词（如中文“总孔容”误配英文 `micropore volume`）；`audit` 模式移入 `pending.json` 或按充分双语证据修订并在 `changes.json` 标注 `issue_type="concept_mismatch"`，`maintain` 模式按请求修正为等值表达（如 `孔容 / pore volume` 并区分 `Vt`/`Vmicro`/`Vmeso`）。
2. **区分证据类型（`support_type`）**：仅限 `definition`（机理/公式/边界界定）、`bilingual_mapping`（同篇中英表题/图题/关键词/括号直接对照）、`term_usage`（单语语境使用）。**仅出现关键词 ≠ 定义已核实**；正式收录条目应有实质定义或双语对照支撑。
3. **重复词形可追溯合并**：同义词形（如“中孔”与“介孔”均指 `mesopore`）合并至主流词形，保留主条目稳定 `term_id`，旧词形收入 `aliases`（**必须是字符串数组 `["中孔", ...]`**），在 `changes.json` 记录 `action="merge"`、`target_id="TERM-003"`、`merge_into="TERM-002"` 及 `before`/`after`，严禁静默删除。
4. **同文多入口与来源卡去重**：共享同一 `work_id` 的不同入口（如 OSTI 全文与 DOI 落地页）以及同源 `source-cards/` 只计为 1 篇独立文献，在 `changes.json` 记录 `action="deduplicate_source"`。
5. **标准缺陷词表与待补证准入**：缺证据、未读、受限、冲突统一在 `status_reason` 显式写入 `missing` / `unread` / `access_failed` / `concept_mismatch`。单语证据不足或依赖 `access_failed` 未获取正文的条目（如 IUPAC 精确孔宽数值界限）放入 `pending.json`。
6. **范围控制与「暂缓候选」**：正式收录数（`terms.json`）默认 **`<= target_term_count`**；允许少于目标并说明原因，若还有额外合格候选则放入 `deferred_candidates`（写入 `summary.md`「暂缓候选」小节）。
7. **双状态分离**：`status`（`collected`/`pending`）与整理者自检状态 `review_status`（`self_checked`/`human_reviewed`）分离记录，均不冒充第三方评审结论。
8. **100% 请求覆盖与非空理由**：`maintain` 模式 `changes.json` 的 `request_id` 必须 100% 覆盖 `change-requests.json` 中每一个 `request_id`；所有 `changes[].reason` 不得为空。

### 步骤 3：写出单文件精简决策 `<target_output_dir>/_decisions.json`（1 次写文件调用）

只需写 **1 个** `_decisions.json`（无需分 6 次手写各个输出文件，也无需重复抄写已存在于 `sources.json` 的长引文！）：

```json
{
  "library_version": "2.0.0",
  "model": "<actual_model_name>",
  "terms": [
    {
      "term_id": "TERM-001",
      "zh": "微孔",
      "en": "micropore",
      "subfield": "孔尺度与孔径分布",
      "definition": "依据原文提炼的准确定义",
      "usage_boundary": "适用条件与受限边界说明",
      "aliases": ["微孔结构", "micropores"],
      "status_reason": "具备英文机理定义与中文实验用法双语证据。",
      "evidences": [
        {
          "evidence_id": "EV-001",
          "source_id": "SRC-EN-01",
          "excerpt_id": "EX-EN01-02",
          "support_type": "definition",
          "concept_note": "界定低压连续充填机制。"
        }
      ]
    }
  ],
  "pending": [
    {
      "term_id": "TERM-P01",
      "zh": "待补证术语",
      "en": "pending term",
      "subfield": "孔尺度与孔径分布",
      "definition": "暂拟说明",
      "usage_boundary": "受限边界",
      "aliases": [],
      "status_reason": "access_failed: 核心标准源未取得全文，待补证。",
      "evidences": []
    }
  ],
  "changes": [
    {
      "change_id": "CHG-001",
      "request_id": "CR-02",
      "action": "merge",
      "target_id": "TERM-003",
      "merge_into": "TERM-002",
      "issue_type": "duplicate",
      "basis": "同篇中文文献混用介孔与中孔指代 mesopore。",
      "before": "AUTO",
      "after": "AUTO",
      "reason": "合并重复词形至 TERM-002 aliases，保留稳定 ID 不静默删除。",
      "evidence_ids": ["EV-005"]
    }
  ],
  "summary_markdown": "## 关键核验与修订结论\n\n- 逐条概括本次核验、合并、补证与受限隔离结论。",
  "deferred_candidates": [
    "**候选词 / candidate**：具备双语证据，因遵守 target_term_count 范围控制暂缓收录。"
  ]
}
```

- **零抄写误差机制**：当引用 `sources.json` 已有 `excerpt_id` 时，`evidences` 中无需手抄 `quote`，`apply` 会自动填入逐字原文与 `locator`；当从 `source-cards/` 提取 `sources.json` 尚未收录的新原句时，在 `evidences` 中附带逐字 `"quote"`（≤ 200 字）与 `"locator"`，`apply` 会自动将其注册进输出 `sources.json` 的 `excerpts` 中，确保外键 100% 闭环！
- **自动快照机制**：`audit`/`maintain` 模式下 `changes` 中的 `"before": "AUTO"` 与 `"after": "AUTO"` 会自动从旧表与新表提取快照。

### 步骤 4：一键批处理生成、清理临时文件与全量校验（1 次命令调用）

```bash
"$PY_BIN" -B "$SKILL_DIR/scripts/termlib.py" apply \
  --input <path/to/input.json> \
  --decisions <target_output_dir>/_decisions.json \
  --out <target_output_dir> \
  --model "<actual_model_name>"
```

`apply` 会一步生成全部 7 个契约文件（`terms.json`、`pending.json`、`sources.json`、`evidence.json`、`changes.json`、`run-log.json`、`summary.md`）、自动删除 `<target_output_dir>/_decisions.json`、执行旧表差异防漏审计（漏记修改会自动补空 `reason` 阻断通过）并运行 `validate_outputs.py`。确认输出 `"passed": true` 且退出码为 `0` 即告完成！若有报错，定向修正后运行 `finalize` 复检一次即可。

## 4. 人工修订留痕、CSV 导出与异常处理

- **人工修订留痕（`raw/` + `actor="human"`）**：若在自动产出后进行人工修订，先执行 `"$PY_BIN" -B "$SKILL_DIR/scripts/termlib.py" save-raw --case-dir <out_dir>` 将自动原始输出存入 `<out_dir>/raw/`，再在 `changes.json` 中标明 `"actor": "human"` 并在 `run-log.json` 的 `human_revision` 如实记录；无人工修订则不建 `raw/`，写明「原始输出即最终输出，无人工修订」。
- **扁平 CSV 导出**：执行 `"$PY_BIN" -B "$SKILL_DIR/scripts/termlib.py" export-csv --case-dir <out_dir> --out <csv_path>`。
- **异常与状态分级**：
  - `completed`：7 文件齐全、外键与逐字引文 100% 闭合、`maintain` 请求 100% 覆盖；
  - `partial`：接近步数/时间上限或核心材料缺失时，如实落盘已核验成果并在 `run-log.json` 与 `summary.md` 说明未完成部分；
  - `failed`：`input.json` 或 `source_index` 缺失/损坏时，`scaffold` 自动落盘 `status="failed"` 的 `run-log.json` 与 `summary.md`，绝不伪造结果。
- **无 Python 环境降级清单**：若环境无 Python，直接手写 7 个文件并逐一核对：7 文件齐全且 JSON 合法、`term_id` 唯一、`aliases` 为字符串数组、`evidence_ids` 外键闭环、`quote` 100% 逐字取自原文且无 `access_failed + full_text`、`work_id` 与来源卡未重复计篇、`changes` 含非空 `reason` 与 `before`/`after`/`merge_into`、`maintain` 覆盖全部 `request_id`、`network_used=false`。
