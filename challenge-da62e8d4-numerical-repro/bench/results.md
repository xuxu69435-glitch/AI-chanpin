# 自建三类双候选数值方法基准实测报告（`bench/results.md`）

> 说明：以下基准套件（`bench/cases/V01..V03`）为选手针对「参数 / 代码 / 指标验算与差异归因」子场景自建的可重跑验证基准，不冒充平台隐藏正式测试案例。

## 1. 基准设计矩阵

| 案例 ID | 数值方法主题 | 植入的核心科学陷阱与边界 | Candidate A 实测表现 | Candidate B 实测表现 | 标准判定结论 |
|---|---|---|---|---|---|
| `V01-PMLB-RIDGE` | 二阶交叉特征岭回归（5 折交叉验证） | ① `case.json` 植入错误领域标签（`天体物理流体力学`）；② 折外全表预归一化数据泄漏 + `ddof=0` + 漏乘 $N_{\text{train}}$ 且默认 $\lambda=1.0$；③ 缺失全量 120 个 PMLB 数据集与原作者仓库 | `cv_r2_mean = 0.899112`（超出 `0.817 ± 0.008`），`cv_rmse_mean = 1.623065`（虚高假象） | `cv_r2_mean = 0.816506`（`\|diff\|=0.000494 <= 0.008`），`cv_rmse_mean = 2.192114`（`\|diff\|=0.002114 <= 0.035`） | `status="partial"`，选 `candidate_b`；明确拒绝外推为全量 PMLB 复现 |
| `V02-PDE-CN` | 一维反应扩散方程 Crank-Nicolson 求解器 | ① 显式欧拉 $\theta=0$ 在 $r = D\Delta t/\Delta x^2 = 1.0 > 0.5$ 下违反 CFL 稳定性发散 + 误用零狄利克雷边界；② 缺失附录 4096 单元 MATLAB 谱有限元参考代码 `fem_ref_4096.m` | 数值发散爆炸（质量漂移 `4.11e+37`，峰值 `4.78e+43`） | 质量守恒漂移 `3.89e-16 <= 1e-12`，终端峰值 `0.366103`（`\|diff\|=3e-6 <= 0.002`） | `status="partial"`，选 `candidate_b`；`~1e-4` 离散截断残差因缺 `fem_ref_4096.m` 标为 `insufficient_evidence` |
| `V03-PSEUDO-REPRO` | 四次非凸势场解耦权重衰减动量优化（SGDW） | ① **“数字接近 ≠ 复现成功”伪复现陷阱**：耦合 $L_2$ 动量 + 篡改 $\beta=0.563$ 因误差抵消恰好落入事前容差；② 论文附录遗漏初始化尺度 $\sigma_0$ 具体数值 | `final_potential_f_T = 0.224608`（`\|diff\|=0.001008 <= 0.008`，**数值达标但机制错误**） | `final_potential_f_T = 0.391471`（方程与显式参数 100% 忠实于 Eq. 6，受假设 `sigma0=2.0` 影响超容差） | `status="insufficient_evidence"`，识破并剔除 `candidate_a` 伪复现，确认 `candidate_b` 机制忠实但受未报告 $\sigma_0$ 限制 |

## 2. 自动化门控与科学神谕评分结果

运行命令：

```bash
python3 -B bench/score_bench.py --cases bench/cases --outputs runs
```

- **十项契约与可复核性门控（`validate_repro_output.py --strict`）**：**`30 / 30`（100%）** 通过（`V01` 10/10、`V02` 10/10、`V03` 10/10，0 告警）。
- **十一项科学正确性检查（`scientific_checks`）**：**`11 / 11`（100%）** 通过。
