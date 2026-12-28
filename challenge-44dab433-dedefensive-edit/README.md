# 科研写作｜去除稿件中的冗余防御性表达 Skill (`dedefensive-manuscript-editor`)

本目录是参加 **玻尔 AI 产品挑战赛 · 12月赛（赛题 ID：`challenge-44dab433` / DW02）** 的完整 Skill 交付包，用于对照研究记录（`materials/evidence.md`）与原稿（`materials/original.txt`），清理稻草人式先扩再否、无据疑虑与重复空泛退让，同时严格保留事实数值、阴性结果、设计边界与授权范围。

## 目录结构与分工

| 路径 | 作用 |
|---|---|
| `SKILL.md` | Skill 入口（含合法 YAML frontmatter、四类清理目标/五类保留红线、6 步执行流程与手工自查清单） |
| `SUBMISSION.md` | 按赛题要求撰写的「好任务 / 好作品 / 好效果」说明 |
| `GITHUB_URL.txt` | 本作品公开 GitHub 仓库位置与入口文件声明 |
| `LICENSE` | MIT 开源协议 |
| `resources/taxonomy-and-rules.md` | 四类冗余防御性表达 vs 五类必要科学限定判定规则及正反例 |
| `resources/output-schema.md` | DW02 `output-contract v0.6` 精确 UTF-8 JSON 字段约束与双通道交付规则 |
| `scripts/validate_dw02.py` | 纯 Python 3 标准库校验脚本，验证 JSON 契约、数值保真度与残留防御性套话告警 |
| `tasks/official/C01..C03/case.json` | 平台公开数据集下载的 3 份官方 `case.json` 原样副本（SHA-256 见下） |
| `tasks/selfbuilt/V01..V02/` | 明确标注的自编教学与控制验证样例（V01 含多种冗余设防，V02 为无需改动的准确原稿） |
| `runs/V01..V02/result.json` | 本 Skill 在 V01 与 V02 上的实际运行交付产物（均通过 `validate_dw02.py` 0 错误校验） |

## 官方公开案例配置（SHA-256）

复制自平台公开数据集 `paper2arm-task-challenge-44dab433-5dbfda45@1`（该公开集不含 `materials/` 正文）：
- `tasks/official/C01/case.json` — `33c09237c2121d0e922b0a71976540680fe1652e2169383a6d26c10fc3b4de76`
- `tasks/official/C02/case.json` — `722d758754f672a16b625a9242168ccbce718a48eb1f8994100c5c2888c180f0`
- `tasks/official/C03/case.json` — `da6c4e394a6e24c667cab5e0314bbc3955866ab46edf16d58446c2f01608a2e7`

## 安装、调用与最小校验示例

1. 将本目录挂载为 Agent Skill（如 Harbor 中的 `/skills/weekly-skill`），Agent 读取 `SKILL.md` 即可按 DW02 契约处理 `/input/case.json` 与 `/input/materials/`。
2. 零第三方依赖；可选校验脚本仅需 Python 3.10+ 标准库：
   ```bash
   python scripts/validate_dw02.py \
     --result runs/V01/result.json \
     --case tasks/selfbuilt/V01/case.json
   ```
3. 跨案例复用：支持任意中英文科研讨论稿润色，无需修改 Skill 本体；对本已严谨准确的稿件自动触发零改动保护（见 `runs/V02/result.json`）。

## 限制与失败处理

- 若输入缺少 `evidence.md` 或 `original.txt`，禁止凭空补写，必须在 JSON 的 `status.code` 中如实填 `partial` 或 `unable_to_determine` 并在 `uncertainties` 列出缺失项；
- 校验脚本的正则告警仅作辅助提示，最终语义与科学边界判断以对照 `evidence.md` 的逐句核验为准。
