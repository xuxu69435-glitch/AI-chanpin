# SUBMISSION.md — 曲线图片的数据恢复与可编辑重绘 (`curve-image-digitizer`)

## 好任务

- **面向的任务类型**：本 Skill 面向科研资料整理与论文返修中高频出现的**二维曲线/竖棒图片数据恢复与可编辑矢量重绘**任务——当历史研究或已发表论文只剩 PNG/JPG 静态图片、丢失原始数据表与工程文件时，结合配套坐标说明 `meta.json`，自动提取视觉可辨认的数据点并重建可编辑 SVG 矢量图。
- **适用对象与场景**：
  - 科研人员复现历史文献曲线、统一多篇实验图的配色与字体、为审稿意见微调坐标轴与图例标签；
  - 自动化科研 Agent 流水线中需要批量完成“图→表→可编辑矢量图”转换的场景。
- **典型输入与期望产出**：
  - 输入：二维折线图、分组柱状图、竖棒/茎叶图或散点图的 PNG/JPG 图片，以及配套 `meta.json`（含横纵坐标刻度/类型/轴名与系列名称、颜色、图表类型）；
  - 产出：`data.csv`（固定表头 `series,x,y`）、`figure.svg`（文字为真实 `<text>`、数据为 `<polyline>`/`<rect>`/`<line>`/`<circle>` 矢量图元、零位图嵌入）以及 `result.json`（含 `case_id`、`status`、标定残差、系列置信度、告警与估读不确定性声明）。
- **明确不处理的情况**：
  - 不宣称恢复已丢失的原始实验测量记录（始终声明为视觉估读）；
  - 严禁将原 PNG/JPG 位图通过 `<image>` 或 Base64 嵌入 SVG 冒充矢量图；
  - 不扩展至自然照片、三维渲染图、概念插画或复杂工程 CAD 图纸。
- **为什么值得做**：传统人工用 WebPlotDigitizer 逐点取样耗时长且极易出错，而通用大模型临时写脚本常在 `meta.json` 键名差异、相近色抗锯齿串色、框内图例干扰、对数/比例纵轴标定与容器缺包等环节失败或反复返工。将其沉淀为标准库零强依赖的复用 Skill，可把单图处理压缩到数秒级并确保输出 100% 契约可控。

## 好作品

- **入口与模块分工**：
  - `SKILL.md`：Skill 入口（`name: curve-image-digitizer`），针对 64 次请求预算设计 5 步快速路径（探查输入 → 运行 `digitize.py` → 运行 `check_outputs.py` → 仅在告警时用 `--inspect-meta`/`--tol` 定向重跑 → 补填 `unfilled_contract_fields`）。
  - `digitize.py`：单文件纯 Python 核心脚本，严格遵循题目约定的 `digitize.py <图片> <meta.json> <输出目录>` 调用方式（另支持 `--case`、`--inspect-meta`、`--tol`、`--debug`）。
  - `check_outputs.py`：纯标准库自动核验脚本，逐项检查 CSV 表头/系列/数值范围、SVG XML 合法性/零位图/可编辑轴标签/矢量配色以及 `result.json` 契约完整性。
  - `resources/meta-schema.md` 与 `resources/method.md`：文档化全部支持的 `meta.json` 别名、核心算法细节与置信度判定规则。
  - `examples/` 与 `bench/`：提供最小调用示例（可由 `bench/make_cases.py --only example` 一键复现示例 PNG）以及 26 案合成基准套件与实测报告。
- **核心技术与判断规则**：
  1. **零第三方强依赖与优雅降级**：核心算法不依赖 `numpy`；有 `Pillow` 时优先解码 PNG/JPG，无 `Pillow` 时自动启用内置纯 Python PNG 解码器（支持 `zlib` 与全部 5 种行滤波、8 位 RGB/RGBA/灰度/调色板）；无 `Pillow` 遇 JPG 时不崩溃，如实落盘 `status="failed"` 的 `result.json`。
  2. **多风格 `meta.json` 宽松解析**：兼容嵌套 `x_axis/y_axis`、驼峰 `axes.x/datasets` 与扁平 `xlabel/xlim/lines` 等多种格式，解析 `#rgb/#rrggbb`、`rgb()`、数组、CSS 色名、`C0–C9` 与 `tab:*`；未知键仅记 `warnings` 不报错。
  3. **稳健坐标标定**：检测暗低饱和主轴线（缺上/右框时由左/下轴端点推断），结合外/内侧刻度与网格线，通过 RANSAC 两点假设 + 对称边距/范围消歧 + OLS 精修实现亚像素级标定；支持线性、对数（`log10` 空间）与框高比例（`fraction`）纵轴。
  4. **混合线段色彩分类与图元提取**：基于 RGB 空间 `BG → SeriesColor` 射线垂直距离归类像素，有效防止如 `navy` 抗锯齿边缘被 `tab:blue` 误吞以及浅灰网格干扰；折线采用图例样条过滤 + Viterbi 动态规划跟踪（小缺口插值、大缺口在 SVG 中断开）；柱/竖棒剔除悬空图例色块并区分纯竖棒与带圆头标记的 `stem` 质心。
  5. **手写纯矢量 SVG**：不依赖 `matplotlib` 即可输出结构清晰的 720×540 可编辑 SVG，每个系列独立 `<g id="series-i" data-name="...">` 分组且精确使用 `meta.json` 配色。
- **调用与复用**：将本目录挂载为 Agent Skill 后，对任意符合任务范围的新图表直接执行 `python3 <skill>/digitize.py <image> <meta.json> <outdir> --case /input/case.json` 即可复用，无需改写代码。

## 好效果

以下仅报告本包实际执行并落盘记录的本地验证结果，不编造任何平台评测分数：

1. **26 案合成基准全量实测（`bench/results.md`，覆盖 1–4 条线、线性/对数/比例纵轴、分组柱、带标记/无标记竖棒、虚线、带标记曲线、框内/框外图例、有/无网格、有/无上右框、72–200 DPI、PNG 与 JPG q=60/85/95、线宽 1.2–3.0、相近蓝色、黑色系列、大缺口曲线、散点及 3 种 meta 风格）**：
   - 崩溃数：**`0 / 26`**；`check_outputs.py` 通过率：**`26 / 26`（100%）**；
   - 干净 PNG 折线 nRMSE 中位数：**`0.096%`**，最差值：**`0.302%`**（其中 `tab:blue` vs `navy` 为 `0.044% / 0.052%`，对数轴为 `0.045%–0.137%`，框高比例轴为 `0.059%–0.292%`）；
   - JPEG 折线 nRMSE 中位数：**`0.155%`**，最差值（含 q=60 重度压缩）：**`0.227%`**；
   - 柱/竖棒根数精确匹配率：**`11 / 11`（100%）**，y 相对误差中位数：**`0.100%`**；
   - 坐标标定残差中位数：**`0.264 px`**；单案例最大运行耗时：**`3.094 s`**。
2. **无 Pillow 纯标准库回退实测（系统 Python 3.12，无 `numpy`/`Pillow`/`matplotlib`）**：
   - `example` PNG：`decoder=builtin-png`，耗时 **`1.219 s`**，`check_outputs.py` 全部通过；
   - `c17_high_dpi_200_thick`（200 DPI 大图）：`decoder=builtin-png`，耗时 **`3.422 s`**；
   - `c20_jpg_q95_lines`（JPG 输入）：不崩溃，耗时 `0.016 s` 写出合法 `result.json`（`status="failed"`，明确提示缺少 Pillow）；
   - `--case` `output_contract` 契约测试：自动补全已知字段并在 `unfilled_contract_fields` 与 stdout 中提示待 Agent 补填项。
3. **6 案同模型 A/B 对照实测（`bench/ab-results.md`，同 `flash` 模型隔离运行）**：
   - Skill 组耗时 **`46 s`**（`8` 轮请求、`17` 次工具调用，0 返工），Baseline 组耗时 **`269 s`**（`22` 轮请求、`36` 次工具调用），端到端提速 **`5.85×`**；
   - 数值精度：Skill 组折线 nRMSE 中位数 **`0.063%`** vs Baseline **`0.071%`**（重度 JPEG `c22` 误差由 `0.229%/0.222%` 降至 `0.187%/0.176%`），分组柱 y 相对误差中位数 **`0.096%`** vs Baseline **`0.120%`**；
   - 契约与可移植性：Skill 组 `6/6` 通过 `check_outputs.py` 且不依赖第三方科学计算库，Baseline 组临时脚本强依赖 `numpy/Pillow/matplotlib` 且缺少刻度标定残差与不确定性声明。
4. **已知限制与失败边界**：
   - 未安装 Pillow 时无法解码 JPEG 或 16 位/隔行扫描 PNG（会诚实返回 `status="failed"`）；
   - 当前标定假设横轴为线性轴，且图框为标准正交矩形，未覆盖极坐标、双纵轴（左右不同刻度）或严重倾斜拍照扫描图；
   - 若两条同色曲线（仅靠虚实线区分）完全交叉或大面积重合，仅凭颜色无法分离，需借助 `meta.json` 配色或人工复核。
