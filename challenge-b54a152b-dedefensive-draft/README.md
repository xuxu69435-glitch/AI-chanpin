# 科研写作｜讨论起草中的冗余防御性表达预防 Skill (`dedefensive-discussion-drafter`)

本目录是参加 **玻尔 AI 产品挑战赛 · 12月赛（赛题 ID：`challenge-b54a152b` / DW01）** 的完整 Skill 交付包，用于依据研究记录（`evidence.json`、`evidence.md`）和来源状态明确的讨论提纲（`outline.md`），在起草阶段预防冗余防御性表达，交付符合 `natural_text v0.10` 契约的纯净论文讨论正文。

## 目录结构与分工

| 路径 | 作用 |
|---|---|
| `SKILL.md` | Skill 入口（含合法 YAML frontmatter、DW01 纯正文铁律、四桶审计与 5 步起草流程） |
| `SUBMISSION.md` | 按赛题要求撰写的「好任务 / 好作品 / 好效果」说明 |
| `GITHUB_URL.txt` | 本作品公开 GitHub 仓库位置与入口文件声明 |
| `LICENSE` | MIT 开源协议 |
| `resources/four-bucket-rules.md` | 提纲与证据四桶分类矩阵（已证实发现 / 真实边界 / 待核实疑问 / 后续计划）及自编正反例 |
| `resources/prose-contract.md` | DW01 `natural_text v0.10` 纯正文交付规范（零 JSON、零自评/改动/来源表、零终端字数计数） |
| `scripts/validate_dw01.py` | 仅用于本地开发回归的纯 Python 3 标准库脚本，核验纯正文格式、数字保真度与待核实项零泄漏 |
| `tasks/official/C01..C03/input.json` | 平台公开数据集下载的 3 份官方 `input.json` 原样副本（SHA-256 见下） |
| `tasks/selfbuilt/D01/` | 明确标注的自编教学验证样例（含已证实数值/CI、阴性结果、真实放大边界及待核实合作者提问） |
| `runs/D01/discussion.txt` | 本 Skill 在 D01 上起草的纯正文样本（已通过 `validate_dw01.py` 0 错误校验） |

## 官方公开案例配置（SHA-256）

复制自平台公开数据集 `paper2arm-task-challenge-b54a152b-e480bc7a@1`（该公开集不含 `materials/` 正文）：
- `tasks/official/C01/input.json` — `1dd9c0e806c02a8153ace70921617e7fd86c314f9bff6255962b4c5fe7952ea8`
- `tasks/official/C02/input.json` — `e036a823cf2401b65d9baa1e3e368c4888f58da3afec4e21426ce0a1c72c397c`
- `tasks/official/C03/input.json` — `9b685698d20f58bf55025f3d77602dceb34c9aeabaa9ad0a4cfe87968b1b0d1e`

## 安装、调用与本地自检

1. 将本目录挂载为 Agent Skill（如 Harbor 中的 `/skills/weekly-skill`），Agent 读取 `SKILL.md` 后根据 `input.json` 与相对路径 `materials/` 起草并直接输出纯净讨论正文。
2. 零第三方依赖；开发阶段可选用 Python 3.10+ 运行本地校验脚本：
   ```bash
   python scripts/validate_dw01.py \
     --text runs/D01/discussion.txt \
     --input tasks/selfbuilt/D01/input.json
   ```
3. 正式评测时请勿输出脚本报告或 JSON 包装，只输出纯净讨论正文。

## 限制与失败处理

- 若缺少关键材料或存在实质冲突，按 `resources/prose-contract.md` 以自然语句如实披露缺口与可完成范围，不编造事实或执行记录；
- 本地验证基于自编教学样例，真实跨学科效果仍需以平台固定三案运行为准。
