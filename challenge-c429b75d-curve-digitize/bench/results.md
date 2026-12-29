# 合成基准评测实测结果（`bench/results.md`）

## 1. 汇总指标

| 指标 | 实测结果 | 验收目标 |
|---|---|---|
| 案例总数 | `26` | ≥ 24 |
| 崩溃数 | `0` | 0 |
| `check_outputs.py` 通过率 | `26/26` | 100% |
| 干净 PNG 折线 nRMSE 中位数 | `0.096%` | < 1.5% |
| 干净 PNG 折线 nRMSE 最差值 | `0.302%` | < 4.0% |
| JPEG 折线 nRMSE 中位数 | `0.155%` | < 2.5% |
| 柱/竖棒根数精确匹配率 | `11/11` | 100% |
| 柱/竖棒 y 相对误差中位数 | `0.1%` | < 2.0% |
| 坐标标定残差中位数 | `0.264 px` | < 1.0 px |
| 单案例最大耗时 | `3.031 s` | < 60 s |

## 2. 逐案明细

| 案例 ID | 格式 | Y 轴类型 | Meta 风格 | 校验 | 标定残差 (px) | 耗时 (s) | 系列误差摘要 |
|---|---|---|---|---|---:|---:|---|
| `example` | PNG | linear | `canonical` | PASS | 0.264 | 2.422 | `298 K` nRMSE 0.277% (cov 0.9832); `323 K` nRMSE 0.171% (cov 0.9915) |
| `c01_single_line_png` | PNG | linear | `canonical` | PASS | 0.283 | 1.907 | `Sample A` nRMSE 0.19% (cov 0.9893) |
| `c02_three_lines_crossing` | PNG | linear | `camel_axes` | PASS | 0.264 | 2.359 | `Catalyst A` nRMSE 0.063% (cov 0.9922); `Catalyst B` nRMSE 0.064% (cov 0.9922); `Catalyst C` nRMSE 0.046% (cov 0.9922) |
| `c03_four_lines_outside_legend` | PNG | linear | `flat_mpl` | PASS | 0.264 | 2.219 | `Batch 1` nRMSE 0.049% (cov 0.99); `Batch 2` nRMSE 0.044% (cov 0.99); `Batch 3` nRMSE 0.04% (cov 0.99); `Batch 4` nRMSE 0.047% (cov 0.99) |
| `c04_log_y_two_lines` | PNG | log | `canonical` | PASS | 0.245 | 2.828 | `Device A` nRMSE 0.061% (cov 0.9923); `Device B` nRMSE 0.045% (cov 0.9923) |
| `c05_log_y_open_frame` | PNG | log | `camel_axes` | PASS | 0.264 | 2.438 | `Fast Decay` nRMSE 0.107% (cov 0.9916); `Slow Decay` nRMSE 0.137% (cov 0.9916) |
| `c06_fraction_y_box_height` | PNG | fraction | `canonical` | PASS | 0.0 | 2.141 | `Spectrum 1` nRMSE 0.292% (cov 0.9919); `Spectrum 2` nRMSE 0.21% (cov 0.9919) |
| `c07_fraction_y_percent` | PNG | fraction | `flat_mpl` | PASS | 0.264 | 2.485 | `Film A` nRMSE 0.059% (cov 0.9926) |
| `c08_grouped_bar_two` | PNG | linear | `canonical` | PASS | 0.309 | 2.156 | `Control` 6/6 根, yErr 0.124%; `Treated` 6/6 根, yErr 0.067% |
| `c09_grouped_bar_three` | PNG | linear | `camel_axes` | PASS | 0.264 | 2.469 | `Baseline` 5/5 根, yErr 0.069%; `Method X` 5/5 根, yErr 0.116%; `Method Y` 5/5 根, yErr 0.091% |
| `c10_bar_signed_values` | PNG | linear | `canonical` | PASS | 0.264 | 2.015 | `Delta H` 6/6 根, yErr 0.421% |
| `c11_stem_with_markers` | PNG | linear | `canonical` | PASS | 0.309 | 2.031 | `Ion Peaks` 7/7 根, yErr 0.05% |
| `c12_vlines_two_series` | PNG | linear | `flat_mpl` | PASS | 0.239 | 2.391 | `Calc` 5/5 根, yErr 0.086%; `Exp` 5/5 根, yErr 0.199% |
| `c13_dashed_lines` | PNG | linear | `canonical` | PASS | 0.239 | 2.359 | `Theory A` nRMSE 0.106% (cov 0.9921); `Theory B` nRMSE 0.089% (cov 0.9921) |
| `c14_lines_with_markers` | PNG | linear | `camel_axes` | PASS | 0.264 | 2.203 | `MOF-1` nRMSE 0.213% (cov 0.991); `MOF-2` nRMSE 0.2% (cov 0.991) |
| `c15_no_top_right_spines` | PNG | linear | `canonical` | PASS | 0.245 | 2.187 | `Sigmoid` nRMSE 0.249% (cov 0.9916); `Cosine` nRMSE 0.201% (cov 0.9916) |
| `c16_low_dpi_72_thin` | PNG | linear | `canonical` | PASS | 0.264 | 2.109 | `Thin Blue` nRMSE 0.302% (cov 0.9863); `Thin Red` nRMSE 0.171% (cov 0.9863) |
| `c17_high_dpi_200_thick` | PNG | linear | `flat_mpl` | PASS | 0.245 | 3.031 | `Filter A` nRMSE 0.062% (cov 0.9942); `Filter B` nRMSE 0.056% (cov 0.9942) |
| `c18_similar_colors_blues` | PNG | linear | `canonical` | PASS | 0.264 | 2.5 | `Tab Blue` nRMSE 0.044% (cov 0.9922); `Navy` nRMSE 0.052% (cov 0.9922) |
| `c19_black_and_red_series` | PNG | linear | `canonical` | PASS | 0.309 | 2.078 | `Reference` nRMSE 0.081% (cov 0.9909); `Modified` nRMSE 0.102% (cov 0.9909) |
| `c20_jpg_q95_lines` | JPG | linear | `canonical` | PASS | 0.264 | 2.172 | `Species X` nRMSE 0.227% (cov 0.9918); `Species Y` nRMSE 0.103% (cov 0.9918) |
| `c21_jpg_q85_log` | JPG | log | `camel_axes` | PASS | 0.264 | 2.641 | `Train` nRMSE 0.127% (cov 0.9916); `Val` nRMSE 0.134% (cov 0.9916) |
| `c22_jpg_q60_compressed` | JPG | linear | `flat_mpl` | PASS | 0.245 | 2.297 | `Probe 1` nRMSE 0.187% (cov 0.9896); `Probe 2` nRMSE 0.176% (cov 0.9896) |
| `c23_jpg_q85_bars` | JPG | linear | `canonical` | PASS | 0.309 | 2.203 | `Old` 5/5 根, yErr 0.1%; `New` 5/5 根, yErr 0.123% |
| `c24_gapped_curve` | PNG | linear | `canonical` | PASS | 0.264 | 2.203 | `Channel 1` nRMSE 0.186% (cov 0.9918) |
| `c25_scatter_two` | PNG | linear | `canonical` | PASS | 0.282 | 2.109 | `Cluster A` 6/6 根, yErr 0.112%; `Cluster B` 6/6 根, yErr 0.37% |
