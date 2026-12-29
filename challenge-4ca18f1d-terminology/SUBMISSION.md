# SUBMISSION.md — 专业领域中英术语库建设 (`bilingual-term-library` v3.0)

## 好任务

- **面向的任务类型**：面向科研写作与文献整理中的**专业领域中英术语库从零建表（`build`）、既有旧表核验审查（`audit`）与结构化变更维护（`maintain`）**全生命周期任务（遵循 `writing25-input@1.0` 契约）。
- **适用对象与跨领域范围**：
  - 供科研团队、研究生与学术编辑在撰写中英论文、建立课题组术语规范、清理历史口头词表或按审稿意见迭代术语库时由 Agent 直接调用；
  - 默认申报与深耕验证领域为**材料科学 — 多孔材料的气体吸附与孔结构表征**（孔尺度与孔径分布、孔容与表面积、吸附表征曲线）；同时工具链与判定规则与学科完全解耦，替换 `input.json` 与离线材料即可零代码迁移至其他学科（`termlib.py selftest` 已内置验证**电化学储能 — 锂离子电池界面 SEI** 跨领域建表与人工修订闭环）。
- **典型输入与期望产出**：
  - 输入：`input.json` 及相对其解析的离线文献索引 `sources.json`（原生兼容 `materials/source-cards/*`、`provenance.json`、`brief.json`、旧表、变更请求及公共 `templates/`）；
  - 产出：写入独立输出目录的 7 个 UTF-8 标准文件（`terms.json`、`pending.json`、`sources.json`、`evidence.json`、`changes.json`、`run-log.json`、`summary.md`），支持 `raw/` 自动快照 + `actor="human"` 人工修订留痕及扁平 UTF-8 CSV 导出。
- **明确边界（不做什么）**：
  - `offline_materials_only` 下严禁联网或声称已完成外部检索；严禁为凑足 `target_term_count` 凭记忆编造术语、标准阈值（如未见正文的 IUPAC `< 2 nm` / `2–50 nm`）或引文；
  - 严禁将编者转述放入 `quote`，严禁对 `access_failed` 来源宣称 `full_text`，严禁将模拟旧表（`provenance`）冒充为整理者既有真实成果；不生成任何二进制文件。
- **核心价值**：科研中英写作常出现宽窄概念错配（如“总孔容”误配 `micropore volume`）、同义词形分裂（“介孔”与“中孔”混用）、同文多入口/来源卡重复计篇、仅见关键词误当定义及维护时静默改表漏记变更。将这些学术规范工程化为可执行、可阻断、4 步极速闭环的 Skill，同时解决了**核验准确性**与**Agent 多文件手写耗时过长**两大痛点。

## 好作品

- **清晰模块分工与容器原生架构**：
  - `SKILL.md`：定义容器原生脚本定位（自动识别 `/skills/weekly-skill` 与 `/app/submission` 及 `python3`/`python`，彻底消除跨工作目录相对路径错误）、**4 步极速执行闭环**（`scaffold` → 内存核验 → 单文件 `_decisions.json` → `apply`）、8 条判定准则、异常状态分级（`completed`/`partial`/`failed`）与无 Python 降级核对清单。
  - `scripts/termlib.py`（v3.0，纯 Python 3.8+ 标准库，零外部依赖）：
    - `scaffold`：自动探测 `templates/` 并对齐顶层键，归一化 `sources.json`（合并来源卡摘录且同源不重复计篇），一次性在 stdout 与防截断临时文件 `_digest.md` 输出文献摘录、`provenance`/`brief`、旧表异常标记（缺证据/重复英文/概念错配嫌疑）与全部 `request_id`；输入缺失时自动落盘 `status="failed"` 记录；
    - `apply`（V3 核心创新）：读取单个精简 `_decisions.json`，按 `(source_id, excerpt_id)` **零抄写误差自动回填逐字 `quote` 与 `locator`**，支持将 `source-cards/` 新引文自动注册入 `sources.json`，按 `"AUTO"` 自动提取旧表与新表 `before`/`after` 快照，一步生成 7 个文件、自动清理 `_decisions.json`/`_digest.md` 并调用 `finalize`；
    - `finalize`：自动对比旧表与现表，对漏记变更补写 `auto_detected: true` 且空 `reason` 的记录以**硬阻断静默改表**，回填统计块并运行全量校验；
    - `save-raw` / `export-csv` / `verify-ab` / `selftest`：分别提供人工修订前 `raw/` 快照归档、扁平 CSV 导出、离线解包复验 A/B 原始证据及 9 项内置自测。
  - `scripts/validate_outputs.py`（v3.0）：校验 7 文件契约、模板顶层键兼容、双状态分离（`status` vs `review_status`）、`term → evidence → source/excerpt` 外键闭环、`merge_into` 与非空 `reason`、`maintain` 请求 100% 覆盖、`access_failed + full_text` 矛盾拦截、`raw/` 与 `actor="human"` 留痕一致性及空白规范化逐字引文匹配（兼容 `sources.json` 与 `source-cards/`）。
  - `resources/schema.md` & `resources/judgement-rules.md`：沉淀字段规范、8 条准则正反例与「暂缓候选」范围控制机制。

## 好效果

以下全部为本包实际运行并落盘可查的客观结果，不编造平台隐藏集分数或未执行的测试：

1. **真实文献逐字核验与 24 条累计术语库 + 人工复核闭环（`runs/S01..S03`, `runs/L01`）**：
   - 基于 6 篇真实公开文献（7 条入口，含 `W-THOMMES-2018` 双入口与 `SRC-EN-03` `access_failed` 负例）提取 **49 条短引文**，经 `validate_outputs.py --check-sources-file` 对照本地全文 100%（49/49）逐字命中；
   - `runs/S01`（`audit`：4 收录 + 2 待补证 + 1 合并）、`runs/S02`（`build`：6 收录 + 2 待补证 + 暂缓候选）、`runs/S03`（`maintain`：7 收录 + 1 待补证，`CR-01..CR-06` 100% 覆盖）及 `runs/L01`（**24 条正式收录 + 3 条待补证 + 79 条引文**，含 `runs/L01/raw/terms.json` 自动快照与 `CHG-L01-003` `actor="human"` 对 BJH 作者拼写变体 `Johner`/`Joyner` 的专家复核记录）全部通过 `validate_outputs.py`：**0 错误、0 警告、`evidence_link_rate = 1.0`、`material_quote_match_rate = 1.0`、`fulltext_quote_match_rate = 1.0`**。
2. **9 项内置端到端、官方容器模拟与跨领域迁移自测（`python3 scripts/termlib.py selftest`）**：
   - **9/9 全部 PASS**：涵盖极速闭环与临时文件清理、缺失输入 `failed` 降级、悬空外键拦截、缺 `merge_into` 拦截、`access_failed + full_text` 拦截、漏答 `request_id` 拦截、未登记改表自动检出阻断、**官方容器同构布局（`templates/` + 纯索引 `sources.json` + `source-cards/*.md` + `brief.json`）模拟**及**电化学储能锂电池 SEI 跨领域迁移 + `raw/` 人工复核闭环**。
3. **质量与效率全面胜出的 12 次公平 A/B 对照及离线一键复验（`runs/ab-comparison.md`, `runs/ab-evidence.json`）**：
   - 先行冻结 24 项检查清单 `answer-key.json`（SHA-256 `a80ad19b953ad85aaf87f86adc21d4f05224ba401ac26a923030579b9b6ebfed`），模拟容器独立目录挂载 Skill，在同一模型（`gemini-4-hydrogen-tiered-high`）上完成 `S01`/`S02`/`S03` × 2 轮 × 2 组 = 12 次独立运行（轨迹客观统计）：
     - **宽松同义键名契约通过率**（不因合理键名差异扣分）：Skill **`100.0%`（6/6，均错 `0.00`）** vs Baseline `16.7%`（1/6，均错 `1.17`，主因合并漏填 `merge_into` 与缺起止时间戳）；严格口径通过率 **`100.0%` vs `0.0%`**（均错 `0.00` vs `3.50`）；
     - **冻结 24 项语义清单命中率**：Skill **`100.00%`** vs Baseline `79.50%`（**+20.50 pp**，有效拦截 Baseline 在 `S03` 将 `pending.json.terms` 置空另造非标字段及 `S02` 漏记双入口去重）；
     - **工具调用与墙钟耗时双降**：平均工具调用由 `16.67` 次降至 **`13.50` 次（节省 19.0%）**；平均墙钟耗时由 `164.7 s` 降至 **`103.5 s`（缩短 61.2 s，提速 37.2%，6 组同案同轮配对 6/6 全部更快）**；
     - **如实披露持平与权衡**：两组未命中引文均为 `0`（持平）；`S02/r2` 单轮工具步数 Skill 多 3 步但耗时仍快 43 s；`S01` 因 Skill 严格将 2 条问题旧词移入待审（保留 4/6 条），全案平均 \|目标偏差\| 为 `0.67` vs `0.50`（`S02`/`S03` 偏差均为 `0.00`）；
     - **离线零网络复验**：`runs/ab-evidence.json` 内嵌 `r1` 轮 6 份完整原始 7 文件输出，执行 `python3 scripts/termlib.py verify-ab` 返回 `"offline_verification_passed": true`。
4. **已知限制**：本地验证集基于公开 OA 文献自建，未接触主办方隐藏评测材料；PDF 扫描 OCR 字形损坏仍需人工复核并按 `save-raw` + `actor="human"` 留痕；受 `SRC-EN-03` 非 OA 限制，IUPAC 2015 精确孔宽数值界限仍保留于 `pending.json` 待合法获取全文后转正。
