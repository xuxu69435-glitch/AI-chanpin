# SUBMISSION.md — 专业领域中英术语库建设 (`bilingual-term-library`)

## 好任务

- **面向的任务类型**：本 Skill 面向科研写作与文献整理中的**专业领域中英术语库建设、旧表审查与证据化维护**任务（对应 `writing25-input@1.0` 契约中的 `audit`、`build`、`maintain` 三种模式）。
- **适用对象与场景**：
  - 科研团队、研究生与学术编辑在撰写中英文论文、建立课题组术语规范、复核历史术语笔记或按审稿/修订意见更新词表时使用；
  - 默认申报与验证领域为**材料科学 — 多孔材料的气体吸附与孔结构表征**（覆盖孔尺度与孔径分布、孔容与表面积、吸附表征曲线），流程与校验工具可直接迁移至其他科研子领域。
- **典型输入与期望产出**：
  - 输入：遵循 `writing25-input@1.0` 的 `input.json`、离线文献索引 `sources.json`（及可选 `source-cards/`、`existing-library.json`、`existing-evidence.json`、`change-requests.json`、`templates/`）；
  - 产出：输出至独立目录的 7 个标准 UTF-8 文本文件（`terms.json`、`pending.json`、`sources.json`、`evidence.json`、`changes.json`、`run-log.json`、`summary.md`），实现每条术语可追溯至逐字短引文、具体位置与阅读范围。
- **明确不处理的情况**：
  - 不在 `offline_materials_only` 条件下发起外部联网检索，也不声称完成未执行的联网收集；
  - 不为凑足目标条数凭模型记忆编造术语、数值标准或文献引文，不将编者转述冒充原文 `quote`；
  - 不产出二进制格式（如 `.xlsx`/`.docx`/`.pdf`）。
- **为什么值得做**：科研中英写作高频出现概念错配（例如将“总孔容”误译为 `micropore volume`）、同义词形分裂（如“介孔”与“中孔”并存）、来源重复计数及缺乏原文定位等问题；将其固化为可执行的 Skill 与自动校验闭环，能显著降低人工逐篇核查成本并保证术语库长期可维护。

## 好作品

- **整体架构与文件分工**：
  - `SKILL.md`：Skill 入口（标准 YAML frontmatter `name: bilingual-term-library`），定义输入路径解析（相对 `input.json`）、7 步标准流程（适配 ≤ 40 步预算的“批量读取 → 内存综合 → 一次落盘 → 自动校验”策略）、`audit`/`build`/`maintain` 三模式操作要点、异常与完成状态判定，以及无 Python 环境时的 8 项手工核对清单。
  - `resources/schema.md`：逐字段规范 7 个输出文件的 JSON 结构、类型约束、人工修订 `raw/` + `actor="human"` 规则，以及空白规范化逐字引文校验说明。
  - `resources/judgement-rules.md`：沉淀 6 条核心判断规则与真实文献正反例，覆盖 `concept_mismatch` 拦截、`support_type`（`term_usage`/`definition`/`bilingual_mapping`）区分、重复词形归并（禁止静默删除）、同一论文多入口 `work_id` 去重，以及 `missing`/`unread`/`access_failed`/`concept_mismatch` 标准词表与 `pending.json` 准入。
  - `scripts/validate_outputs.py`：零第三方依赖（仅 Python 3 标准库）自动校验脚本，检查 7 文件齐全度、字段完整性、ID 唯一性、`term → evidence → source/excerpt` 外键闭环、`changes.json` 的 `before`/`after` 与 `merge_into`，并支持 `--materials` 与 `--sources-text` 空白规范化逐字引文匹配。
  - `tasks/official/C01..C03/input.json`：原样保存平台公开数据集中的 3 份官方 `input.json` 冻结配置。
  - `tasks/selfbuilt/` 与 `runs/S01..S03/`：基于真实公开开放获取文献自建的同构验证套件与实际运行积累的术语库（其中 `runs/S03/` 为最新维护完成的 7 条已收录术语 + 1 条待补证项，明确标明自建验证集身份，不冒充主办方材料）。
- **调用与复用方式**：将本目录挂载至 Agent Skill 路径（如 `/skills/weekly-skill`），向 Agent 给出任意符合 `writing25-input@1.0` 的 `input.json` 即可自动触发；迁移至新领域只需替换冻结任务与文献材料，无需修改 Skill 本体或脚本。

## 好效果

以下仅报告本包实际执行并有落盘记录的验证结果，不编造任何平台基准分数或未执行的检查：

1. **真实公开文献源逐字核验（`tasks/selfbuilt/materials/sources.json`）**：
   - 采用 2 篇英文开放获取全文（Cychosz & Thommes 2018 OSTI OA；*Global Challenges* 2026 Europe PMC `PMC13695153`）、3 篇中文开放获取全文（刘金辉等 2024；范文涛等 2025；曹涛涛等 2015）以及 1 篇实测受反爬限制的英文标准源（Thommes et al. 2015，如实标为 `access_failed`/`abstract_only` 仅取 OpenAlex 摘要），共 7 条来源条目（按 `work_id` 去重为 6 篇独立文献）、28 条短引文。
   - 运行 `validate_outputs.py --check-sources-file ... --sources-text ...`：**28/28 条摘录 100% 逐字命中本地提取原文**，0 错误。
2. **三模式端到端运行校验（`runs/S01`、`runs/S02`、`runs/S03`）**：
   - `S01`（`audit`）：从 7 行模拟旧表中核验保留 4 条、归并重复词形 1 条（`TERM-003` 中孔 → `TERM-002` 介孔）、精准拦截 2 条问题项转入 `pending.json`（`TERM-005` `concept_mismatch` 与 `TERM-007` 缺学术证据）；校验 `passed=true`，`evidence_link_rate=1.0`，`material_quote_match_rate=1.0`，`fulltext_quote_match_rate=1.0`。
   - `S02`（`build`）：从零建表产出 6 条正式术语与 1 条待补证项（`大孔 / macropore`）；校验 `passed=true`，全项匹配率 `1.0`。
   - `S03`（`maintain`）：逐条响应 6 项维护请求（修正孔容错配、合并中孔、同文去重、孔宽边界核查、新增 `TERM-008` 回滞环、评估 `SRC-EN-03` 未取全文影响）并补齐 `TERM-007` 证据，产出 7 条收录 + 1 条待补证（`TERM-P01`）+ 7 条完整变更记录；校验 `passed=true`，全项匹配率 `1.0`。
3. **同模型同输入 A/B 增益对照（`runs/ab-comparison.md`）**：
   - 在 `S02` 上以相同 `flash` 模型并行运行基础组与 Skill 组：基础组虽产出 7 个文件且引文命中率 `1.0`，但未通过自动化契约校验（12 项错误：`aliases` 误写成嵌套对象、`run-log.json` 键名漂移），且过度保守将证据充分的“微孔”推入 `pending.json`；
   - Skill 组以接近的耗时（175 秒 vs 166 秒）实现 **0 错误通过全套校验**，准确分离有效术语与受限待补证项，并在 `changes.json` 补齐同文去重与受限评估。
4. **已知限制与失败边界**：
   - 平台公开数据集未分发主办方 `materials/`，故本地验证全部基于自建真实文献套件，尚未在主办方容器内实测最终得分；
   - 若外部 PDF 存在扫描 OCR 乱码或编码损坏，空白规范化校验无法自动纠偏，需人工复核并按 `actor="human"` 留痕；
   - A/B 对照中 Skill 组在 `target_term_count=6` 时收录了 7 条有效术语，后续可进一步强化数量范围约束提示。
