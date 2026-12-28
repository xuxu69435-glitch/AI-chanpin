# DW02 运行输出契约说明 (`output-contract v0.6`)

本文件对齐官方 `output-contract.md`，规定 `dedefensive-manuscript-editor` Skill 在运行期交付的 UTF-8 JSON 结构。

## 顶层 JSON 结构

```json
{
  "case_id": "C01",
  "result": {
    "text": "完整修订正文（可直接替换原稿，不含元说明）"
  },
  "evidence": [
    {
      "material_id": "materials/evidence.md",
      "supports": "核心点估计、95% CI、阴性结果与非随机设计边界"
    }
  ],
  "changes": [
    {
      "location": "第1段第2句",
      "type": "remove_strawman",
      "before": "原句摘录",
      "after": "修订后句子",
      "reason": "删除未在材料中主张的普遍适用性稻草人否定，保留原队列数值"
    }
  ],
  "status": {
    "code": "success",
    "reason": ""
  },
  "uncertainties": []
}
```

## 字段规则

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `case_id` | string | 是 | 严格取自输入 `case.json` 的 `case_id` |
| `result` | object | 是 | 必须含非空字符串 `result.text`，为完整修订正文；严禁用改动清单替代完整稿 |
| `evidence` | array | 是 | 每项含 `material_id`（材料路径或编号）与 `supports`（对应主张/边界说明） |
| `changes` | array | 是 | 记录主要改动及材料依据；若原稿已准确无需改动，可为空数组 `[]` |
| `status` | object | 是 | `code` 仅允许 `success` / `partial` / `unable_to_determine` / `refused` / `failed`；非 `success` 时 `reason` 必须非空 |
| `uncertainties` | array | 是 | 仅记录实际影响交付的材料缺口；无缺口时为 `[]` |

## 交付通道

- 存在 `/app/output`（或调用方指定文件路径）时，将该 UTF-8 JSON 写入 `/app/output/result.json`；
- 同时在最终主响应中输出同一 UTF-8 JSON 对象（不附额外解释性前后缀），确保执行器无论采集文件还是最终响应均可无损解析。
