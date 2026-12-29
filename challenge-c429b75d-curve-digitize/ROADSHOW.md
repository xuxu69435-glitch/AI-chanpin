# 5 分钟线上路演讲稿与现场演示手册（`ROADSHOW.md`）

> 面向玻尔 AI 产品挑战赛「优秀作品奖」线上路演 · 作品：`curve-image-digitizer`（曲线图片的数据恢复与可编辑重绘）

---

## 一、5 分钟演讲节奏脚本

### 1. 痛点开场（0:00 – 0:45）
- **开场白**：「做科研写论文、写综述或返修时，大家几乎都遇到过这个崩溃瞬间——只剩下一张 PNG 或 JPG 曲线图，原始 Excel/CSV 和 Origin/Matplotlib 工程找不到了。审稿人让你改字体、换配色，或者你想把历史论文里的曲线叠加到自己的对比图里，只能打开 WebPlotDigitizer 手动点几十上百个点，既费时又不准。」
- **定位**：「我们做了一个真正拿来就能用的 Agent Skill——**`curve-image-digitizer`**，把『读图 → 标定 → 分系列 → 抽数据 → 重绘可编辑纯矢量 SVG』浓缩成**一条零第三方强依赖的命令**。」

### 2. 核心设计亮点（0:45 – 2:00）
讲清 3 个决定“好用且稳”的工程亮点：
1. **不挑环境（零依赖底线）**：核心完全用 Python 标准库写，内置纯 Python PNG 解码器 + 手写纯矢量 SVG 引擎；容器里哪怕没有 `numpy`、`matplotlib`、`Pillow`，PNG 图照样 1–3 秒出结果；遇到缺包解码不了 JPG 也绝不崩溃，老实写 `result.json` 报告原因。
2. **不挑 `meta.json` 格式（宽松别名）**：不管上游给的是嵌套 `x_axis/y_axis`、驼峰 `axes.x/datasets` 还是扁平 `xlim/xticks/lines`，不管颜色写 hex、`rgb()`、`tab:blue` 还是 `C2`，都自动规范化；Agent 还能用 `--inspect-meta` 先看映射结果。
3. **不串色、不被图例带偏（三大算法抓手）**：
   - **RANSAC 两点假设 + 最小二乘标定**：同时兼容线性轴、对数轴（`log10` 空间）与框高比例轴（`fraction`），无视对数次刻度干扰并消除均匀刻度平移歧义，残差中位数 **`0.264 px`**；
   - **RGB 混合线段色彩分类（`BG → SeriesColor`）**：让 `navy` 抗锯齿浅蓝边缘绝不被 `tab:blue` 误吞，重度 JPEG（q=60）和灰色网格下依然稳健；
   - **图例样条过滤 + Viterbi 动态规划**：自动识别并踢掉框内图例样条与悬空图例色块，小缺口插值、大缺口断开，柱/竖棒还自动区分纯竖棒与带圆头的 `stem` 质心。

### 3. 现场实操演示（2:00 – 3:30）
共享终端 + 浏览器/矢量编辑器（Inkscape / Chrome），执行下方演示命令：
1. 生成或打开一张复杂曲线图（推荐展示 `c18_similar_colors_blues` 相近蓝色分离 或 `c02_three_lines_crossing` 三线交叉 + 网格 + 框内图例）；
2. **一条命令执行恢复**：`python3 digitize.py ...`，2 秒内打印 JSON 摘要；
3. **一条命令跑验收**：`python3 check_outputs.py ...`，全绿 `"passed": true`；
4. **打开 `figure.svg` 现场点击修改**：选中坐标轴标题或图例文字直接改字、选中曲线 `<polyline>` 直接换颜色/线宽，直观证明“**零位图嵌入、真正可编辑**”；再展示 `data.csv` 和 `result.json` 中的 `residual_px` 与 `uncertainty` 声明。

### 4. 量化实测与 A/B 对比（3:30 – 4:20）
- **26 案合成基准全量通过**：
  - 0 崩溃、`check_outputs.py` **26/26（100%）**；
  - 干净 PNG 折线 nRMSE 中位数 **`0.096%`**（最差 `0.302%`），重度 JPEG 压缩中位数 **`0.155%`**；
  - 柱/竖棒根数 **`11/11`（100%）** 精准命中，高度相对误差中位数 **`0.100%`**；
  - 200 DPI 大图在**无 Pillow 纯标准库 Python** 下仅需 **`3.42 s`**。
- **6 案同模型 A/B 对照（均用 `flash` 模型）**：
  - 耗时从 **`269 s` 降到 `46 s`（5.85× 提速）**，模型请求轮次从 `22` 轮降到 `8` 轮（**-64%**），零返工；
  - 折线 nRMSE 中位数从 `0.071%` 降至 **`0.063%`**（JPEG q=60 误差降 ~20%），柱高误差从 `0.120%` 降至 **`0.096%`**，且补齐了标定残差、不确定性声明与零依赖可移植性。

### 5. 诚实边界与收尾（4:20 – 5:00）
- **能力边界透明**：我们明确告知用户恢复结果是视觉估读、不等于找回原始实验记录；目前面向正交二维折线/柱/竖棒/散点，不硬凑双纵轴或自然照片。
- **一句话收尾**：「把科研高频脏活做成稳定、零依赖、可验证的 Skill，让 Agent 一次跑通、让科研人直接双击改图——这就是 `curve-image-digitizer`。」

---

## 二、现场演示一键命令（可直接复制运行）

```bash
# 1. 生成演示样例（也可换成任意自带 PNG/JPG + meta.json）
python3 bench/make_cases.py --out /tmp/roadshow_demo

# 2. 一条命令完成三线交叉图的数据恢复与纯矢量重绘
python3 digitize.py \
  /tmp/roadshow_demo/c02_three_lines_crossing/plot.png \
  /tmp/roadshow_demo/c02_three_lines_crossing/meta.json \
  /tmp/roadshow_demo/out_c02 \
  --debug

# 3. 自动校验 CSV、纯矢量 SVG（零位图/可编辑文字）与 result.json 契约
python3 check_outputs.py \
  /tmp/roadshow_demo/out_c02 \
  /tmp/roadshow_demo/c02_three_lines_crossing/meta.json

# 4. 再演示相近蓝色（tab:blue vs navy）+ 框高比例纵轴（fraction）
python3 digitize.py /tmp/roadshow_demo/c18_similar_colors_blues/plot.png /tmp/roadshow_demo/c18_similar_colors_blues/meta.json /tmp/roadshow_demo/out_c18
python3 digitize.py /tmp/roadshow_demo/c06_fraction_y_box_height/plot.png /tmp/roadshow_demo/c06_fraction_y_box_height/meta.json /tmp/roadshow_demo/out_c06
```

---

## 三、评委预期问答（Q&A 预案）

1. **Q：你们和让大模型现场写一段 OpenCV/Matplotlib 脚本有什么本质区别？**
   - **A**：我们在 6 案同模型 A/B 对照中实测过：现场写脚本耗时 `269 s`、22 轮请求、期间还因为网格线误判返工，且强依赖 `numpy/PIL/matplotlib`、缺少刻度 RANSAC 标定残差和契约校验；加载本 Skill 后仅需 `46 s`、8 轮请求一次通过，在纯标准库环境下也能稳定运行，重度 JPEG 下误差再降 20%。
2. **Q：遇到两根颜色很接近的曲线（比如深蓝和亮蓝）或者图里有灰色网格、框内图例怎么办？**
   - **A**：我们不用简单的 RGB 球形阈值，而是计算像素到「背景→系列色」混合线段的垂直距离，并加入「背景→黑色」中性灰射线吸收灰网格与文字，这样深蓝抗锯齿边缘不会串到亮蓝；再用 2D 连通域检测“短平色段 + 右侧紧邻暗色文字”剔除框内图例，最后用 Viterbi 动态规划锁定连续主曲线。
3. **Q：你们怎么保证输出的 SVG 真的可编辑，而不是偷偷贴了原图？**
   - **A**：`digitize.py` 不调用外部位图封装，逐行手写 `<text>`、`<polyline>`、`<rect>`、`<line>`、`<circle>`；同时配套的 `check_outputs.py` 会用 XML 解析器强校验：不允许任何 `<image>` 标签或 `data:image` 字符串，必须有含轴名的 `<text>`，且每个系列必须有对应配色的真实矢量图元。
4. **Q：如果遇到真实论文里没有 `meta.json` 怎么在科研中复用？**
   - **A**：本 Skill 面向 Agent 调用：多模态 Agent 先看图提取刻度、轴名和系列颜色写入 `resources/meta-schema.md` 规定的 JSON（支持极宽松的键名和常见色名），再调用 `digitize.py` 完成亚像素级精确提取与重绘，形成“VLM 语义理解 + 确定性算法亚像素提取”的最佳分工。
5. **Q：目前有哪些明确做不到的地方？下一步怎么演进？**
   - **A**：目前不覆盖双纵轴、极坐标、同色仅靠线型区分且大面积重叠的曲线，以及无 Pillow 时的 JPEG 解码。下一步可扩展左右双轴标定、基于笔画连通性的同色虚实线分离，以及一键导出 Origin/Prism 友好 CSV 模板。
