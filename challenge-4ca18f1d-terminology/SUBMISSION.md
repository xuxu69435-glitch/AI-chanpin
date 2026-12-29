# SUBMISSION.md — 专业领域中英术语库建设 (`bilingual-term-library` v2.0)

## 好任务

- **面向的任务类型**：本 Skill 面向科研写作与文献整理中的**专业领域中英术语库建设、旧表审查与证据化维护**任务（完整覆盖 `writing25-input@1.0` 契约中的 `audit`、`build`、`maintain` 三种模式）。
- **适用对象与场景**：
  - 科研团队、研究生与学术编辑在撰写中英文论文、建立课题组术语规范、复核历史术语笔记或按审稿/维护请求迭代词表时使用；
  - 默认申报与验证领域为**材料科学 — 多孔材料的气体吸附与孔结构表征**（覆盖孔尺度与孔径分布、孔容与表面积、吸附表征曲线），全套脚本与规则与学科解耦，可直接迁移至任意其他科研子领域。
- **典型输入与期望产出**：
  - 输入：遵循 `writing25-input@1.0` 的 `input.json`、离线文献索引 `sources.json`（及可选 `source-cards/`、`provenance.json`、`brief.json`、`existing-library.json`、`existing-evidence.json`、`change-requests.json`、`templates/`）；
  - 产出：输出至独立目录的 7 个标准 UTF-8 文本文件（`terms.json`、`pending.json`、`sources.json`、`evidence.json`、`changes.json`、`run-log.json`、`summary.md`），并支持一键导出扁平 UTF-8 CSV，实现每条术语可回查至逐字短引文、具体位置与阅读范围。
- **明确不处理的情况**：
  - 不在 `offline_materials_only` 条件下发起外部联网检索，也不声称完成未执行的联网搜集；
  - 不为凑足目标条数凭模型记忆编造术语、数值阈值或文献引文，不将编者转述冒充原文 `quote`，不将 `access_failed` 来源宣称为 `full_text`；
  - 不产出 `.xlsx`/`.docx`/`.pdf` 等二进制格式。
- **为什么值得做**：科研中英写作高频出现概念错配（如“总孔容”误配 `micropore volume`）、同义词形分裂（如“介孔”与“中孔”并存）、来源多入口重复计数、无原文定位及维护时漏记变更等问题。将这些隐性规则工程化为「脚手架 + 判定准则 + 自动差异审计 + 全量契约校验」闭环，能大幅降低人工核对成本并消除下游机器消费时的结构漂移。

## 好作品

- **入口与模块分工**：
  - `SKILL.md`：Skill 入口（标准 YAML frontmatter `name: bilingual-term-library`），定义输入相对路径解析、官方容器布局兼容（`source-cards/` 不重复计数、`templates/` 字段对齐、`provenance.json` 核查）、基于 `termlib.py` 的 4 阶段快速路径（目标 ≤ 15 步）、三模式操作要点、异常状态判定与无 Python 降级 9 项手工核对清单。
  - `scripts/termlib.py`（V2 新增，纯 Python 3.8+ 标准库）：
    - `scaffold`：读取 `input.json`，归一化写出 `sources.json`，在 `audit`/`maintain` 模式下预填旧表并标记 `review_status="unreviewed"`，输出含异常线索与全部 `request_id` 的工作清单；遇缺失/损坏 `input.json` 自动写出 `status="failed"` 的 `run-log.json` 与 `summary.md` 且绝不伪造结果；
    - `finalize`：自动对比旧表与现表，对漏记的字段变更补写 `auto_detected: true` 且空 `reason` 的记录以阻断静默修改；自动回填 `finished_at`、重写 `summary.md` 统计块，并透传 `validate_outputs.py` 退出码；
    - `export-csv`：合并导出 `terms.json` 与 `pending.json` 为 UTF-8 CSV（`aliases`/`evidence_ids` 用 `|` 连接）；
    - `selftest`：在临时目录自动执行 7 项端到端与负例拦截测试。
  - `scripts/validate_outputs.py`（V2 升级，向后兼容）：零第三方依赖校验 7 文件齐全度、字段与类型（含 `review_status`、`issue_type`/`basis`、`aliases` 字符串数组）、`term → evidence → source/excerpt` 外键闭环、`changes[].reason` 非空、`merge_into` 强制存在、`maintain` 模式 `request_id` 100% 覆盖率、`access_failed` 与 `full_text` 矛盾拦截、超 `target_term_count` 软告警及空白规范化逐字引文匹配。
  - `resources/schema.md` 与 `resources/judgement-rules.md`：沉淀 7 文件 + CSV 逐字段定义与 8 条核心判定规则及真实文献正反例（含双状态分离 `status` vs `review_status` 及超量合格候选进入 `summary.md`「暂缓候选」机制）。
  - `tasks/official/C01..C03/input.json`、`tasks/selfbuilt/` 与 `runs/`：原样保存官方 3 份冻结 `input.json`，并在自建真实文献验证集上交付 `S01`–`S03` 及扩充后的 24 条累计术语库 `runs/L01/`。
- **调用与复用方式**：将本目录挂载至 Agent Skill 路径（如 `/skills/weekly-skill`），提供任意符合 `writing25-input@1.0` 的 `input.json` 即可触发；迁移至新学科只需替换冻结输入与文献材料包，无需改动 Skill 本体或脚本。

## 好效果

以下仅报告本包实际执行并有落盘记录的验证结果，不编造平台基准分数或未做过的检查：

1. **真实公开文献源逐字核验（`tasks/selfbuilt/materials/sources.json` v1.1.0）**：
   - 涵盖 2 篇英文开放获取全文（Cychosz & Thommes 2018 OSTI OA；*Global Challenges* 2026 Europe PMC `PMC13695153`）、3 篇中文开放获取全文（刘金辉等 2024；范文涛等 2025；曹涛涛等 2015）及 1 篇实测反爬受限英文标准源（Thommes et al. 2015，如实标为 `access_failed`/`abstract_only` 仅取 OpenAlex 摘要），共 7 条来源记录（按 `work_id` 去重为 6 篇独立文献）、**49 条短引文**（≤ 200 字）。
   - `validate_outputs.py --check-sources-file ... --sources-text ...` 实测：**49/49 条摘录 100% 逐字命中本地提取原文**，0 错误。
2. **工具链端到端与异常处理自测（`python scripts/termlib.py selftest`）**：
   - **7/7 项全部 PASS**（退出码 `0`）：覆盖 `(a)` 合法案例 `scaffold/finalize/export-csv` 全流程通过、`(b)` 缺失 `input.json` 落盘 `status="failed"` `run-log.json` 与 `summary.md`、`(c)` 悬空 `evidence_id` 报错、`(d)` `merge` 缺 `merge_into` 报错、`(e)` `access_failed` 来源宣称 `full_text` 报错、`(f)` `maintain` 漏答 `request_id` 报错、`(g)` `finalize` 自动检出未登记修改并以空 `reason` 阻断通过。
3. **四组公开任务运行与 24 条累计术语库验证（`runs/S01`、`S02`、`S03`、`L01`）**：
   - `S01`（`audit`）：4 收录 + 2 待补证（拦截 `TERM-005` `concept_mismatch` 与 `TERM-007` `missing_source`）+ 1 合并（`TERM-003 -> TERM-002`）+ 9 条结构化审计变更；
   - `S02`（`build`）：精准收录 6 条（匹配 `target_term_count=6`）+ 2 待补证 + 「暂缓候选」清单；
   - `S03`（`maintain`）：7 收录 + 1 待补证 + 10 条变更，`CR-01..CR-06` 请求覆盖率 `100.0%`；
   - `L01`（累计建表，延续 `runs/S03` 稳定 ID）：**24 条正式收录（`TERM-001..002`, `004..025`）+ 3 条待补证（`TERM-P01` IUPAC 数值边界、`TERM-P02` `pore blocking`、`TERM-P03` `cavitation`）+ 79 条逐字核验引文** + 暂缓候选清单。
   - 全部 4 组运行均通过 `validate_outputs.py --materials ... --sources-text ...`：**0 错误、0 警告、`evidence_link_rate = 1.0`、`material_quote_match_rate = 1.0`、`fulltext_quote_match_rate = 1.0`**。
4. **三案例 × 两轮公平 A/B 增益对照（`runs/ab-comparison.md`、`runs/ab-metrics.json`）**：
   - 在启动前冻结 24 项检查清单 `answer-key.json`（SHA-256 `a80ad19b953ad85aaf87f86adc21d4f05224ba401ac26a923030579b9b6ebfed`），以同一实际模型（`gemini-4-hydrogen-tiered-high`）在 `S01`/`S02`/`S03` 各跑 2 轮共 12 次独立运行（全部原始输出公开归档于仓库 `challenge-4ca18f1d-ab-raw/`），基于子代理原始轨迹客观统计结果：
     - **自动化契约通过率**：Skill 组 **`100.0%`（6/6）** vs Baseline **`0.0%`（0/6）**；平均契约错误 **`0.00`** vs `3.17`；
     - **冻结检查清单命中率**：Skill 组 **`100.00%`** vs Baseline `77.41%`（**+22.59 pp**）；
     - **平均墙钟耗时（轨迹统计）**：Skill 组 **`141.8 s`** vs Baseline `162.3 s`（**缩短 20.5 s / 提速 12.6%**）；
     - **如实披露的持平与代价项**：两组未命中/疑似编造引文均为 `0`（持平）；Skill 组因读取规范文档与执行 `termlib.py` 脚本平均多消耗 `11.50` 次工具调用（`27.17` vs `15.67`，仍远低于 40 步预算）；`S03/r1` 单次耗时 Baseline 略快 8 s。
5. **已知限制与失败边界**：
   - 平台公开数据集未分发主办方内部 `materials/`，故本地运行与 A/B 验证均基于选手自建真实开放获取文献套件，未直接接触主办方容器内材料；
   - 若外部 PDF 存在扫描 OCR 乱码或字形损坏，空白规范化逐字匹配无法自动纠偏，需人工复核并按 `raw/` + `actor="human"` 留痕；
   - 当前累计术语库（24 条）仍受 `SRC-EN-03` 非开放获取限制，涉及 IUPAC 2015 精确数值孔宽阈值与 BET 一致性准则细节的条目仍处于 `pending.json` 待后续合法取得原文后补证。
