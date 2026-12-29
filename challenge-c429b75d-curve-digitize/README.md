# 科研绘图 · 曲线图片的数据恢复与可编辑重绘 (`curve-image-digitizer`)

> 玻尔 AI 产品挑战赛（12 月赛：学术效率）参赛作品 · 赛题 `challenge-c429b75d`

将仅存 PNG / JPG 的二维科学曲线图、分组柱状图或竖棒图，结合 `meta.json` 坐标说明，**一条命令**恢复为结构化数据表 `data.csv`（`series,x,y`）、真正可编辑的纯矢量 `figure.svg`（零位图嵌入、全 `<text>` 文字与真实矢量图元）以及含标定残差与不确定性声明的 `result.json`。

## 目录结构

| 路径 | 职责 |
|---|---|
| `SKILL.md` | Agent Skill 入口（`name: curve-image-digitizer`），定义 5 步快速路径与异常处理 |
| `digitize.py` | 核心数据恢复与纯矢量 SVG 重绘脚本（核心零第三方依赖，可选 Pillow 解码 JPG） |
| `check_outputs.py` | 纯标准库输出契约与 SVG 可编辑性自动核验脚本 |
| `resources/meta-schema.md` | `meta.json` 规范契约及全部支持的宽松别名清单 |
| `resources/method.md` | 坐标框检测、RANSAC 刻度标定、混合线段色彩分离、Viterbi 跟踪与置信度规则 |
| `examples/` | 最小调用示例（`example_meta.json`、实跑示意产物及复现命令） |
| `bench/` | 26 案合成基准生成器 `make_cases.py`、打分器 `score.py`、实测结果 `results.md` 与 A/B 对照 `ab-results.md` |
| `SUBMISSION.md` | 赛题标准提交说明（好任务 / 好作品 / 好效果） |
| `ROADSHOW.md` | 5 分钟线上路演讲稿、现场演示命令与预期问答 |
| `GITHUB_URL.txt` | 公开 GitHub 作品目录链接 |

## 快速开始

### 1. 运行核心脚本（零第三方依赖即可处理 PNG；有 Pillow 同时支持 JPG）

```bash
python3 digitize.py <image> <meta.json> <outdir> [--case /input/case.json] [--tol 70] [--debug]
```

检查 `meta.json` 规范化映射结果：

```bash
python3 digitize.py --inspect-meta <meta.json>
```

### 2. 自动验收输出契约与 SVG 可编辑性

```bash
python3 check_outputs.py <outdir> <meta.json> [--case /input/case.json]
```

### 3. 复现本地 26 案合成基准（需要 `numpy`、`pillow`、`matplotlib`）

```bash
python3 bench/make_cases.py --out /tmp/bench_cases
python3 bench/score.py --cases /tmp/bench_cases --out /tmp/bench_out
```

## 依赖与维护说明

- **核心运行时（`digitize.py`、`check_outputs.py`）**：仅需 Python 3.9+ 标准库即可处理 8 位非隔行 PNG（含 RGB/RGBA/灰度/调色板）并手写矢量 SVG；若环境安装了 `Pillow`，自动启用 Pillow 以同时解码 JPEG 等格式；若安装了 `matplotlib`，额外输出 `preview.png` 供视觉检视（缺失不影响主流程）。
- **本地基准测试（`bench/make_cases.py`）**：依赖 `numpy`、`pillow`、`matplotlib` 用于合成带真值 `truth.csv` 的测试图，不随 Skill 运行时强制引入。
- **许可证**：MIT License（见 `LICENSE`）。
