# 最小调用示例（`examples/`）

> **重要说明**：本目录中的 `example_output/` 为**最小调用示例产物**，由合成示例图实际运行 `digitize.py`（纯标准库 `builtin-png` 解码路径）生成，仅用于说明输入输出契约与完整调用流程，不冒充平台正式测试案例结果。
> 因比赛提交包仅接收纯文本文件，示例 PNG 图片未随包放入，可通过下方命令一键原样复现。

## 1. 一键复现示例图片

需要安装 `numpy`、`pillow`、`matplotlib`（仅用于生成本地合成图）：

```bash
python3 bench/make_cases.py --only example --out /tmp/curve_example
```

生成文件：
- `/tmp/curve_example/example/plot.png`
- `/tmp/curve_example/example/meta.json`（与本目录 `example_meta.json` 内容一致）
- `/tmp/curve_example/example/truth.csv`（用于计算恢复精度）

## 2. 运行数据恢复与可编辑矢量重绘（零第三方依赖）

```bash
python3 digitize.py /tmp/curve_example/example/plot.png examples/example_meta.json /tmp/curve_example/out
python3 check_outputs.py /tmp/curve_example/out examples/example_meta.json
```

## 3. 随包示意产物清单

- `example_meta.json`：双曲线吸附动力学标准输入元数据（线性纵轴、2 个系列）。
- `example_output/data.csv`：实际恢复的 `series,x,y` 数据表（共 1200 行，每系列 600 点）。
- `example_output/figure.svg`：实际重绘的 720×540 纯矢量 SVG（17 个可编辑 `<text>` 节点、2 条彩色 `<polyline>`，零 `<image>` / Base64）。
- `example_output/result.json`：含标定残差（`0.264 px`）、系列置信度（均为 `high`）、图例样条过滤告警与不确定性声明的完整契约记录。
