# 玻尔 AI 产品挑战赛（12月赛：学术效率）参赛作品集

本仓库收录 **玻尔 AI 产品挑战赛（2026 年 12 月赛：学术效率）** 参赛作品。每道赛题均对应独立分支与独立子目录，`main` 分支汇总全部已答题目及评测状态。

## 参赛题目索引

| 赛题名称 | Challenge ID | 作品目录 | 独立分支 | 提交状态 | 平台得分 |
|---|---|---|---|---|---|
| 科研写作｜专业领域中英术语库建设 | `challenge-4ca18f1d` | [`challenge-4ca18f1d-terminology/`](./challenge-4ca18f1d-terminology/) | `task/challenge-4ca18f1d-terminology` | 已提交（Attempt `#185864`） | **82.00 / 100** |
| 科研写作｜去除稿件中的冗余防御性表达 | `challenge-44dab433` | [`challenge-44dab433-dedefensive-edit/`](./challenge-44dab433-dedefensive-edit/) | `task/challenge-44dab433-dedefensive-edit` | 已提交（Attempt `#185867`） | **78.60 / 100** |
| 科研写作｜讨论起草中的冗余防御性表达预防 | `challenge-b54a152b` | [`challenge-b54a152b-dedefensive-draft/`](./challenge-b54a152b-dedefensive-draft/) | `task/challenge-b54a152b-dedefensive-draft` | 已提交（Attempt `#185868`） | **68.67 / 100** |
| 科研绘图｜曲线图片的数据恢复与可编辑重绘 | `challenge-c429b75d` | [`challenge-c429b75d-curve-digitize/`](./challenge-c429b75d-curve-digitize/) | `task/challenge-c429b75d-curve-digitize` | 已提交（Attempt `#197916`） | **16.70 / 100** |
| 文献阅读｜论文数值方法的运行与验算 | `challenge-da62e8d4` | [`challenge-da62e8d4-numerical-repro/`](./challenge-da62e8d4-numerical-repro/) | `task/challenge-da62e8d4-numerical-repro` | 已提交（Attempt 待填） | 评测中 |

## 仓库规范

- 每个赛题在独立分支 `task/<challenge-id>-<slug>` 上开发并合并至 `main`；
- 提交包严格遵循平台纯文本约束（≤ 50 个 UTF-8 文本文件、单文件 ≤ 500 KB、总计 ≤ 2 MB、不含任何凭证或二进制文档）；
- 本地临时文件、下载的原始全文 PDF/TXT 及运行缓存统一置于 `.gitignore` 忽略的 `work/` 目录下，不进入 Git 仓库。
