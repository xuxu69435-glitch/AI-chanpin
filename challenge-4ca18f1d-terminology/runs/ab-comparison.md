# S02（build 模式）A/B 增益对照实验报告

## 1. 实验设计（公平同条件对照）

- **测试任务**：自建真实文献验证集 `tasks/selfbuilt/S02/input.json`（`mode=build`，`network_policy=offline_materials_only`，领域：材料科学 / 多孔材料的气体吸附与孔结构表征）。
- **实验变量**：唯一变量为是否加载本 Skill（`SKILL.md`、`resources/schema.md`、`resources/judgement-rules.md`、`scripts/validate_outputs.py`）。
- **控制条件**：
  - 两组均使用同一独立子代理类型（`self`）与同一模型档位（`flash`）；
  - 两组均严格禁止联网，且均不提供任何参考答案（禁止读取 `runs/`、`work/runs/` 或对方输出目录）；
  - 两组使用完全相同的 `task.md`、`task-instruction.txt`、`output-requirements.md`、`S02/input.json` 与 `materials/sources.json`。
- **统一验收工具**：两组落盘后均使用同一命令验收：
  ```bash
  python scripts/validate_outputs.py \
    --case-dir <group_output_dir> \
    --materials tasks/selfbuilt/S02/input.json \
    --sources-text work/selfbuilt/fulltext
  ```

## 2. 实测指标对比

| 维度 / 指标 | 基础组（Baseline Agent） | Skill 组（Skill Agent） | 对比分析 |
|---|---|---|---|
| 模型档位 | `flash`（独立会话） | `flash`（独立会话） | 相同模型条件 |
| 工具调用次数 | 15 次 | 23 次（含 3 次 Windows 盘符大小写重试，有效 20 次） | Skill 组多读取 3 份规范文件并执行 1 次脚本自检 |
| 实测起止时间（UTC） | `07:50:03Z` – `07:52:49Z`（166 秒） | `07:50:03Z` – `07:52:58Z`（175 秒） | 耗时基本持平（+9 秒），均远低于 20 分钟预算 |
| 必需文件齐全度 | `7/7` | `7/7` | 两组均完整落盘 7 个文件 |
| 自动化契约校验（`validate_outputs.py`） | **未通过（12 项错误）** | **通过（0 项错误）** | Skill 组消除字段类型与键名漂移 |
| 证据外键关联率（`evidence_link_rate`） | `1.0000`（43 条证据） | `1.0000`（38 条证据） | 两组外键均完整 |
| 材料引文逐字命中率（`--materials`） | `1.0000` | `1.0000` | 两组均未编造引文 |
| 原始全文逐字命中率（`--sources-text`） | `1.0000` | `1.0000` | 空白规范化后 100% 命中本地下载原文 |
| 正式收录 / 待补证条数 | 6 收录 / 3 待补证 | 7 收录 / 2 待补证 | 见下文概念与待补证分析 |
| 重复词形归并（中孔→介孔；迟滞回路→回滞环） | `aliases` 写成嵌套对象 `{zh, en}`（不符列表契约） | 规范字符串数组 `aliases`，清晰归并同义词形 | Skill 组结构可直接被下游脚本消费 |
| 同文去重与受限审计记录（`changes.json`） | `0` 条（空数组） | `2` 条（显式记录 `W-THOMMES-2018` 去重与 `SRC-EN-03` 受限影响） | Skill 组审计链路更完整 |

## 3. 核心差异分析

1. **契约一致性增益（消除下游解析失败）**：
   - 官方 `output-requirements.md` 以自然语言列出字段名但未规定 `aliases` 的 JSON 类型与 `run-log.json` 精确键名。基础组自行发明了嵌套结构 `aliases: {"zh": [...], "en": [...]}`（触发 9 项类型错误）以及非标准键名 `tools_used` / `start_time` / `end_time`（触发 3 项缺字段错误）。
   - Skill 组依据 `resources/schema.md` 与 `scripts/validate_outputs.py` 一次产出 0 错误的标准结构，确保跨案例、跨轮次机器可读与自动复核。
2. **概念边界与待补证划分增益**：
   - 基础组因 `SRC-EN-03`（IUPAC 2015）未取得全文，直接将拥有英文机制定义与中文实证的 **`微孔 / micropore`** 整条推入 `pending.json`（过度保守）。
   - Skill 组遵循 `resources/judgement-rules.md` 规则 5（“不得因单篇标准源受限而否定其他全文充分支撑的核心条目”），正确收录 `微孔 / micropore` 并在 `usage_boundary` 声明数值分界未核实，同时将真正依赖未获取原文的「IUPAC 孔宽数值分类界限」与缺中文用例的「大孔 / macropore」精准归入 `pending.json`。
3. **如实记录的局限与代价**：
   - Skill 组多消耗约 5 次有效工具调用与 9 秒时间用于读取规范文档与跑校验脚本；
   - Skill 组在 `target_term_count=6` 的建表任务中收录了 7 条（均具备充分双语证据，略高于参考目标 6 条），说明在 `SKILL.md` 中对 `target_term_count` 作为“上限参考”仍可在后续版本进一步细化；
   - 本对照基于选手自建真实文献验证集（`S02`）开展，单次配对运行不能替代主办方容器内隐藏/官方材料上的多次复跑评分。
