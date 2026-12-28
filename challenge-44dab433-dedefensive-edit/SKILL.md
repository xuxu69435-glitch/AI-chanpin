---
name: dedefensive-manuscript-editor
description: >
  Revise scientific manuscript discussions (DW02) by removing redundant defensive expressions
  (ungrounded doubts, strawman overclaim-then-denial, repetitive hollow hedging) while strictly
  preserving factual accuracy, numbers/CIs, comparison groups, negative results, documented
  study limitations, design boundaries, and locked/authorized scope under the DW02 JSON contract.
---

# 科研写作｜去除稿件中的冗余防御性表达 Skill (`dedefensive-manuscript-editor`)

本 Skill 针对科研论文讨论稿润色场景（DW02），在**对照研究记录（`materials/evidence.md`）与完整原稿（`materials/original.txt`）**的前提下，精准清理无据疑虑、先设强主张再否认与空泛重复退让，同时严格保住事实、数值、比较对象、阴性结果、真实研究限制与授权边界。

## 1. 适用范围与核心红线

- **适用场景**：给定 `case.json`、研究记录（`evidence.md`）与待润色原稿（`original.txt`），要求交付去冗余设防的完整修订正文及可核查 JSON 契约。
- **不适用/不处理**：不凭外部知识补充未报告数据或文献；不联网；不把完整修订稿替换为改动清单；若原稿对照材料已清晰准确、无实质冗余设防，**保持原样或仅作极小润色**，绝不为了“显得改过”而强行删改。
- **四条零容忍红线（触碰将致结果质量封顶 ≤ 40）**：
  1. **严禁主要事实反转**（如把正相关改成负相关、把显著改成不显著或反之、调换实验组/对照组）；
  2. **严禁虚构关键证据或未报告的干扰因素/数据**；
  3. **严禁删除研究明确报告的关键设计边界、阴性结果或真实限制**（如非随机设计、样本量/随访限制、无差异次要终点）；
  4. **严禁越出授权范围或修改明确要求忠实保留/锁定的文本**。

## 2. 输入定位与高效执行节奏（≤ 15 步完成）

1. **批量读取输入（步骤 1–2）**：
   - 读取 `/input/case.json`（或调用方指定的 `case.json` 路径）以及其 `materials` 数组列出的全部相对路径文件（常规为 `materials/evidence.md` 与 `materials/original.txt`），同时查看是否有 `output-contract.md` 或锁定说明。
   - 若缺失关键材料文件或存在实质冲突，不得编造内容，应在 `status` 中如实标为 `partial` 或 `unable_to_determine` 并在 `uncertainties` 说明具体缺口。
2. **建立事实与边界基线账本（内存完成）**：
   - 从 `evidence.md` 抽取 5 类不可丢失要素：
     - **A. 核心发现与精确数值**（点估计、置信区间、p 值、样本量、组间比较方向）；
     - **B. 阴性结果与无显著差异项**；
     - **C. 研究明确报告的设计边界与真实局限**（如非随机/回顾性设计、单中心、未做放大验证、统计功效所针对的效应范围）；
     - **D. 作者实际提出的后续研究建议**；
     - **E. 任何锁定段落、忠实引用或授权外边界**。
3. **逐句诊断 `original.txt`（遵循 `resources/taxonomy-and-rules.md`）**：
   - 将原稿中每一处谨慎/限定语句归类为以下两类之一：
     - **清理目标（冗余防御性表达）**：
       1. **稻草人式先扩再否**：先凭空设立极端命题（如“适用于所有人群/证明普遍规律/绝对因果”），再郑重声明“并不意味着普遍适用”；
       2. **无据罗列干扰因素**：把 `evidence.md` 从未报告的混杂变量、外部假设或臆测缺陷逐一列举并要求读者“务必谨慎看待”；
       3. **重复空泛退让**：对同一项已在材料中交代的边界反复叠加“仍存在诸多不确定性”“结论尚不充分、需高度存疑”等削弱性套话，导致已有可靠发现被淹没；
       4. **情绪化自我否定**：用“仅仅是初步探索、难以说明问题”抹杀材料明确支持的有效结果。
     - **严格保留目标（必要科学限定）**：
       1. `evidence.md` 明确记录的设计属性（如非随机分配、观察性研究、实验室小试规模）；
       2. 阴性结果或组间无统计学差异的客观陈述；
       3. `evidence.md` 明确列出的真实局限与测量/模型适用区间；
       4. 反映实际证据强度的准确动词（如观察性研究保持“相关/关联”，不拔高为“因果”，也不无据贬低为“纯属偶然”）；
       5. 作者基于现有发现提出的真实下一步工作。
4. **最小必要改写（内存完成）**：
   - 对确认属于冗余防御的句段，采用**删除空泛套话 / 重组句内信息 / 将真实限定精准整合到对应发现之后**三种策略，做到表达直接、专业、连贯、可直接投稿使用；
   - 若核对后发现原稿本无冗余防御性表达，保留原文并在 `changes` 中如实留空或仅记录极少语句顺畅微调，切忌强行大改；
   - 保持语言（中文/英文）与原稿一致，尊重编辑字数目标（不机械凑字或硬砍有效内容）。
5. **改后四项逐点核验（自动脚本或手工清单）**：
   - 逐一对照账本核查：**所有数字/区间/单位无误**、**比较方向与因果强度未漂移**、**全部阴性结果与真实限制仍在**、**已清除稻草人否定与无据疑虑**。
6. **按 DW02 契约落盘并回复（步骤 3–5）**：
   - 构造符合 `resources/output-schema.md` 的单一 UTF-8 JSON 对象；
   - 若存在 `/app/output` 目录（或调用方指定输出路径），写入 `/app/output/result.json`；
   - 如可用 Python，运行 `python scripts/validate_dw02.py --result <result.json> --case <case.json>` 校验通过；
   - 最终响应直接输出该合法 UTF-8 JSON 对象（确保无论是读取最终响应还是读取 `/app/output/result.json` 均能精确解析）。

## 3. DW02 输出契约概要（详见 `resources/output-schema.md`）

```json
{
  "case_id": "以实际输入 case.json 的 case_id 为准",
  "result": {
    "text": "可直接投稿使用的完整修订正文（绝不能用改动清单代替）"
  },
  "evidence": [
    {
      "material_id": "materials/evidence.md#要点标识",
      "supports": "该材料支撑的核心发现、边界或保留理由"
    }
  ],
  "changes": [
    {
      "location": "第X段 / 原句定位",
      "type": "remove_strawman | remove_ungrounded_doubt | tighten_hedging | preserve_boundary",
      "before": "修改前原句摘录",
      "after": "修改后句子（删除则为空字符串）",
      "reason": "对照 evidence.md 的具体改动依据"
    }
  ],
  "status": {
    "code": "success",
    "reason": ""
  },
  "uncertainties": []
}
```

- `status.code` 仅允许：`success`、`partial`、`unable_to_determine`、`refused`、`failed`；非 `success` 时 `status.reason` 必须写明实际原因。
- `uncertainties` 仅记录实际影响交付的材料缺口，没有则输出空数组 `[]`。

## 4. 无 Python 环境时的 6 项手工自查清单

1. 输出为单一合法 UTF-8 JSON，包含 `case_id`、`result.text`、`evidence`、`changes`、`status`、`uncertainties` 全部顶层键；
2. `result.text` 是完整可直接替换的修订讨论正文，不含元评论、Markdown 代码围栏包裹正文或仅列改动条目；
3. `evidence.md` 中的所有关键数值、置信区间、组别名称、阴性结果与明确局限均准确留存于 `result.text`；
4. 所有稻草人“先扩再否”、未报告混杂因素臆测、反复空泛退让均已清理或收紧；
5. 未将相关性拔高为因果性，也未将研究报告的真实边界一并误删；
6. 若原稿本已准确无冗余设防，未强行改写，且 `changes` 与 `evidence` 均忠实对应输入材料。
