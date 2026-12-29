# `meta.json` 规范契约与宽松别名说明 (`resources/meta-schema.md`)

`digitize.py` 先将任意合理变体的输入 `meta.json` 规范化为以下内部结构，再执行标定与提取。当运行 `--inspect-meta` 发现未识别键名或字段缺失时，Agent 可直接按本规范写出 `/app/work/meta.normalized.json` 重跑。

## 1. 标准内部格式

```json
{
  "case_id": "optional-case-id",
  "title": "Optional Chart Title",
  "x_axis": {
    "label": "Time (min)",
    "type": "linear",
    "min": 0.0,
    "max": 10.0,
    "ticks": [0, 2, 4, 6, 8, 10],
    "tick_labels": ["0", "2", "4", "6", "8", "10"]
  },
  "y_axis": {
    "label": "Uptake (mmol/g)",
    "type": "linear",
    "min": 0.0,
    "max": 5.0,
    "ticks": [0, 1, 2, 3, 4, 5],
    "tick_labels": ["0", "1", "2", "3", "4", "5"]
  },
  "series": [
    {
      "name": "298 K",
      "color": "#1f77b4",
      "type": "line"
    }
  ]
}
```

## 2. 支持的宽松别名映射

| 目标字段 | 支持的输入键名别名 | 值规范化规则 |
|---|---|---|
| `x_axis` / `y_axis` | `x_axis`, `xaxis`, `x`, `xAxis`, `axes.x`（以及顶层扁平键 `xlabel`/`xlim`/`xticks`/`xscale` 等；y 轴同理） | 缺失字段自动降级推断 |
| `axis.label` | `label`, `name`, `title`, `text`, `caption` | 转为字符串 |
| `axis.type` | `type`, `scale`, `mode`, `axis_type`, `scale_type` | `log`/`log10`/`logarithmic`/`对数` → `log`；`fraction`/`relative`/`normalized`/`ratio`/`axes_fraction`/`proportion`/`percent_of_height`/`高度比例` → `fraction`；其余 → `linear` |
| `axis.min` / `max` | `min`/`max`, `start`/`end`, `low`/`high`, `range`/`limits`/`lim`/`xlim`/`ylim`/`bounds`/`domain`（数组或 `{min, max}`） | 支持科学计数法、`10^n`、`10^{n}`、百分数字符串 |
| `axis.ticks` | `ticks`, `tick_values`, `tickValues`, `major_ticks`, `majorTicks`, `values` | 支持数字数组、字符串数组或 `{"value": ..., "label": ...}` 对象数组 |
| `axis.tick_labels` | `tick_labels`, `tickLabels`, `labels`, `major_tick_labels` | 缺失时由 `ticks` 自动格式化 |
| `series` | `series`, `datasets`, `lines`, `data_series`, `curves`, `traces`, `bars`, `groups` | 支持对象数组、字符串数组或 `{name: color}` 字典 |
| `series[].name` | `name`, `label`, `id`, `title` | 缺失时回退 `Series 1`, `Series 2`... |
| `series[].color` | `color`, `colour`, `rgb`, `hex`, `stroke`, `fill`, `line_color`, `bar_color` | 支持 `#rgb`/`#rrggbb`、`rgb()`、`[r,g,b]`（0–1 或 0–255）、CSS 色名、matplotlib `C0`–`C9` 与 `tab:*`、基础中文色名；统一转为小写 `#rrggbb` |
| `series[].type` | `type`, `kind`, `chart_type`, `style`, `plot_type`, `geometry` | 含 `bar`/`column`/`hist`/`竖棒`/`柱` → `bar`；含 `stem`/`stick`/`vline`/`竖线` → `stem`；含 `scatter`/`point`/`散点` → `scatter`；其余 → `line` |

> 未识别的键不会引发报错，而是统一记录在 `result.json` 的 `warnings` 中，供 Agent 复核。
