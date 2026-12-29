---
name: curve-image-digitizer
description: >
  Digitize scientific 2D curve, bar, stem, or scatter plot images (PNG/JPG) using a companion
  meta.json specification into structured data.csv (series,x,y), a genuinely editable pure-vector
  figure.svg (editable <text> labels and real SVG vector primitives, zero embedded rasters),
  and a contract-compliant result.json. Trigger whenever asked to recover numerical data from
  a scientific plot image or redraw a curve/bar image as an editable SVG.
---

# 曲线图片数据恢复与可编辑重绘 Skill (`curve-image-digitizer`)

本 Skill 提供纯 Python 标准库核心脚本 `digitize.py` 与自动核验脚本 `check_outputs.py`，用于在离线容器环境下稳定完成二维科学曲线图、竖棒图与柱状图的**坐标标定 → 系列分离 → 数据恢复 → 可编辑纯矢量重绘**。

## 1. 适用范围与能力边界

- **支持范围**：二维折线图（实线/虚线/带标记）、分组或单组竖棒图/柱状图（含正负值）、离散茎叶/竖线图（`stem`/`vlines`）、散点图；横轴线性；纵轴支持线性（`linear`）、对数（`log`）及按坐标框高度比例（`fraction`）；支持 PNG/JPG 输入。
- **核心约束**：
  1. 恢复数据是对图片视觉内容的估读，不等于找回已丢失的原始实验记录；必须在 `result.json` 中诚实声明不确定性与标定残差。
  2. **严禁将原 PNG/JPG 位图以 `<image>` 或 `data:image/...` Base64 形式嵌入 `figure.svg`**；所有文字必须为可编辑 `<text>`，数据必须为 `<polyline>` / `<rect>` / `<line>` / `<circle>` 矢量图元且颜色与 `meta.json` 一致。
  3. 不扩展至自然照片、概念插画或复杂工程图纸矢量化。

## 2. 快速执行路径（适配 64 次请求 / 900 秒预算）

按以下 5 步执行，常规案例 3–5 次工具调用即可完成闭环：

### 第 1 步：探查输入材料
运行 `ls -R /input`，读取 `/input/case.json`（如存在）与 `task.md`，确定：
- 输入图片路径 `<image>`（PNG/JPG，相对 `case.json` 所在目录解析）；
- 配套元数据路径 `<meta.json>`；
- 输出目录 `<outdir>`（以 `case.json` 或 `output_contract` 为准，默认 `/app/output`）。

### 第 2 步：定位 Skill 目录并运行核心脚本
默认 Skill 安装路径为 `/skills/weekly-skill`（若不在该路径，则定位当前 `SKILL.md` 所在目录作为 `<skill>`）：

```bash
python3 <skill>/digitize.py <image> <meta.json> <outdir> --case /input/case.json
```

脚本按题目约定接受 `<image> <meta.json> <outdir>` 三个位置参数，自动完成：
- `meta.json` 多风格别名宽松解析与颜色规范化；
- 坐标框、外侧/内侧刻度与网格线联合检测，RANSAC 两点假设 + 最小二乘轴标定；
- 基于「背景→系列色」混合线段距离的像素分类（避免相近色抗锯齿串色与灰网格干扰）；
- 折线 Viterbi 动态规划跟踪（自动过滤框内图例样条，小缺口插值、大缺口保留断开）及柱/竖棒中位极值提取；
- 输出 `<outdir>/data.csv`（表头 `series,x,y`）、`<outdir>/figure.svg`（纯矢量 720×540）、`<outdir>/result.json`（并按需生成 `preview.png`）。

### 第 3 步：运行自动化契约与矢量可编辑性自检

```bash
python3 <skill>/check_outputs.py <outdir> <meta.json> --case /input/case.json
```

退出码 `0` 且 `"passed": true` 表示 `data.csv` 表头/系列/数值范围、`figure.svg` XML 合法性/无位图嵌入/可编辑轴标签/矢量图元及精确配色、`result.json` 契约字段全部通过。

### 第 4 步：异常排查与定向重跑（仅当第 2/3 步出现告警或低置信度时）
- **若 `meta.json` 出现解析告警或系列名/轴类型未识别**：
  1. 运行 `python3 <skill>/digitize.py --inspect-meta <meta.json>` 检查规范化映射结果；
  2. 对照 `resources/meta-schema.md`，将人工核对后的标准格式写入 `/app/work/meta.normalized.json`；
  3. 用规范化 meta 重跑 `digitize.py` 与 `check_outputs.py`。
- **若某系列提取点数为 0 或 `confidence == "low"`**：
  - 加 `--tol 95`（或 `110`）并附 `--debug` 重跑一次，放宽色彩容差；若仍失败，如实保持 `status="partial"` 并说明原因，严禁伪造数据。

### 第 5 步：补填扩展契约字段并汇报
- 检查 `digitize.py` 标准输出或 `<outdir>/result.json` 中的 `unfilled_contract_fields`；若有未自动填充的契约字段，仅依据实际运行事实补填，绝不编造缺失状态或科学数据。
- 最终回复中简明列出 `status`、各系列恢复点数与置信度、标定残差，以及 `data.csv`、`figure.svg`、`result.json` 的实际路径。

## 3. 异常处理规范

| 异常情形 | 预期处置 |
|---|---|
| 运行环境缺少 Pillow 且输入为 PNG | 自动切换内置纯 Python PNG 解码器（支持 8 位非隔行 RGB/RGBA/灰度/调色板），正常完成 |
| 运行环境缺少 Pillow 且输入为 JPG | 捕获异常不崩溃，写出 `result.json`（`status="failed"` 并写明缺少 Pillow 无法解码 JPEG） |
| 未检测到完整坐标框（缺上框/右框） | 利用左轴上端与下轴右端推断边界并写入 `warnings`；完全无轴线时返回 `status="failed"` |
| 刻度与 `meta.ticks` 内点不足 2 个 | 回退至坐标框边缘映射 `[min, max]` 并在 `warnings` 与 `calibration.method` 中如实标明 |
| 系列缺失颜色或颜色不可解析 | 自动聚类坐标框内主色兜底并记录 `warnings` |

## 4. 配套资源索引

- `digitize.py`：零第三方强依赖核心恢复与矢量重绘脚本。
- `check_outputs.py`：纯标准库输出契约与 SVG 可编辑性核验脚本。
- `resources/meta-schema.md`：规范 `meta.json` 契约与全部支持别名清单。
- `resources/method.md`：坐标标定、混合线段色分离、Viterbi 跟踪、置信度分级规则详解。
- `examples/`：最小调用示例（`example_meta.json` 与实跑示意输出）。
- `bench/`：26 案合成基准生成器、打分脚本与实测报告。
