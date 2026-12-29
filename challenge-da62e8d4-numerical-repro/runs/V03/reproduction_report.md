# 论文数值方法运行与差异归因验算报告 — `V03-PSEUDO-REPRO`

- **运行状态 (`status`)**：`insufficient_evidence`
- **总体复现分级 (`overall_verdict`)**：`insufficient_evidence`
- **推荐/更优候选方法**：`candidate_b`
- **结论摘要**：在机制核查层面，Candidate B 忠实复原了论文 Eq. (6) 解耦 SGDW 更新律及全部已报告超参（eta=0.015, beta=0.90, gamma=0.30, T=25），而 Candidate A 因把耦合 L2 惩罚写入动量缓冲并擅改 beta=0.563（配合 sigma0=1.60 造成误差抵消，使 0.224608 巧合落在 0.2236 +/- 0.008 内），属于明确的伪复现。然而由于论文 Appendix A 遗漏初始化尺度 sigma_0 且未归档 run_table3.py，Candidate B 假设 sigma0=2.00 得到的残差（0.391471 vs 0.2236）缺乏原文裁决依据，总体复现结论诚实分级为 insufficient_evidence。

## 1. 试验性质与不越界声明（Scope & Non-Overclaim Boundary）

> 本验算基于题包内两份 Python 优化器候选实现与论文摘录完成，用于核对更新律方程一致性、参数来源与事前容差表现；不等同于原作者原始 sweep 脚本 run_table3.py 运行、真实物理实验或全量 PMLB 基准复现。论文遗漏的初始化尺度 sigma_0 与未归档脚本已在 missing_materials 与 uncertainty 中显式保留。

### 显式保留的缺失原始材料 / 仓库

- **`初始化标准差尺度标量值 sigma_0`**（状态：`omitted_in_paper_appendix`）：直接决定随机初始坐标 theta_{0,k} = sigma_0 * gauss(0, 1) 的能量初值，缺少该参数导致即使忠实实现 Eq. (6) 也无法唯一复现 Table 3 终点目标函数值 0.2236。
- **`原作者参数扫描脚本 run_table3.py`**（状态：`missing_in_offline_package`）：无法直接读取原作者生成 Table 3 时实际传入的 sigma_0 或验证作者是否使用了其他未公开初始化细节。

## 2. 实际运行环境快照与差异核对

- **Python**：`3.12.16` | **平台**：`Windows-11-10.0.26200-SP0`
- **核心科学计算包**：`{}`
- **完整快照文件**：`c:/bs/aicp/work/da62/ab/skill/V03/env_snapshot.json`

- 环境差异：论文未指定具体 Python 小版本，仅指定 Python random.Random(7)（Page 5 Appendix A）；当前运行环境为 Python 3.12.16（Windows 11），仅使用标准库 json 与 random。

## 3. 参数来源三分法与双候选代码对齐表

| 参数 / 机制 | 论文设定与出处 | 来源分类 | Candidate A 实现与定位 | Candidate B 实现与定位 | 一致性判定 |
|---|---|---|---|---|---|
| `quartic_potential_and_gradient_eq2` | d=8 anisotropic quartic f(theta) with c_k=(-1)^k/(k+1) (materials/paper_excerpt.md Page 1, Sec 2, Eq. (2)) | `paper_explicit` | `Matches Eq. (2) potential and gradient` (materials/candidate_a.py:L8-27) | `Matches Eq. (2) potential and gradient` (materials/candidate_b.py:L8-27) | Both Candidate A and Candidate B match Eq. (2). |
| `steps_T_eta_gamma_v0_seed` | T=25, v_0=0, eta=0.015, gamma=0.30, seed=7 (materials/paper_excerpt.md Page 4 Sec 4 & Page 5 Appendix A) | `paper_explicit` | `steps=25, v=0, eta=0.015, gamma=0.30, seed=7` (materials/candidate_a.py:L30-33) | `steps=25, v=0, eta=0.015, gamma=0.30, seed=7` (materials/candidate_b.py:L30-33) | Both Candidate A and Candidate B match T, v0, eta, gamma, and RNG seed. |
| `momentum_coefficient_beta` | 0.90 (materials/paper_excerpt.md Page 4, Sec 4 & Table 3) | `paper_explicit` | `0.563 (non-paper tuned value)` (materials/candidate_a.py:L30) | `0.90` (materials/candidate_b.py:L30) | Candidate B matches paper beta=0.90; Candidate A replaces beta with 0.563. |
| `weight_decay_update_rule_eq6` | Decoupled SGDW: v_{t+1}=beta*v_t+grad f(theta_t); theta_{t+1}=(1-eta*gamma)*theta_t-eta*v_{t+1} (materials/paper_excerpt.md Page 1, Sec 2, Eq. (6)) | `paper_explicit` | `Coupled L2 inside momentum: v[i]=beta*v[i]+(g[i]+gamma*theta[i]); theta[i]-=eta*v[i]` (materials/candidate_a.py:L38-39) | `Exact Decoupled SGDW matching Eq. (6)` (materials/candidate_b.py:L38-39) | Candidate B matches Eq. (6); Candidate A violates Eq. (6) with coupled L2 momentum. |
| `initialization_scale_sigma0` | unreported (explicitly omitted from Appendix A) (materials/paper_excerpt.md Page 5, Appendix A) | `unreported_missing` | `1.60 (unverified code assumption)` (materials/candidate_a.py:L30) | `2.00 (unverified code assumption)` (materials/candidate_b.py:L30) | Paper omits sigma_0; both candidates supply unverified values (1.60 vs 2.00), preventing conclusive numerical verification. |

## 4. 两份候选数值方法实跑记录

| 候选 ID | 执行命令 | 退出码 | 耗时 (s) | 日志路径 | 实测核心指标 |
|---|---|---:|---:|---|---|
| `candidate_a` | `python -B c:\bs\aicp\work\da62\ab\cases\V03\materials\candidate_a.py` | `0` | `0.141` | `c:/bs/aicp/work/da62/ab/skill/V03/logs/candidate_a.stdout.log` | `{"update_rule": "coupled_l2_momentum", "eta": 0.015, "beta": 0.563, "gamma": 0.3, "sigma0": 1.6, "final_potential_f_T": 0.224608}` |
| `candidate_b` | `python -B c:\bs\aicp\work\da62\ab\cases\V03\materials\candidate_b.py` | `0` | `0.141` | `c:/bs/aicp/work/da62/ab/skill/V03/logs/candidate_b.stdout.log` | `{"update_rule": "decoupled_sgdw", "eta": 0.015, "beta": 0.9, "gamma": 0.3, "sigma0": 2.0, "final_potential_f_T": 0.391471}` |

## 5. 事前容差指标对比表

| 指标 | 候选方法 | 参考/目标值 | 实测值 | 绝对偏差 | 相对偏差 | 事前容差及来源 | 是否在容差内 |
|---|---|---:|---:|---:|---:|---|---|
| `final_potential_f_T` | `candidate_a` | `0.2236` | `0.224608` | `0.001008` | `0.004508050089` | `abs=0.008` (case.json#tolerances.final_potential_f_T (materials/paper_excerpt.md#Page4-Table3)) | **`True`** |
| `final_potential_f_T` | `candidate_b` | `0.2236` | `0.391471` | `0.167871` | `0.750764758497` | `abs=0.008` (case.json#tolerances.final_potential_f_T (materials/paper_excerpt.md#Page4-Table3)) | **`False`** |

## 6. 差异归因（区分可解释偏差 vs 证据不足项）

| 现象 / 偏差项 | 归因类别 | 可解释性状态 | 证据链（论文定位 + 代码定位 + 实测证据） | 修正或复核建议 |
|---|---|---|---|---|
| Candidate A 实测 final_potential_f_T=0.224608 落在 Table 3 事前容差内（|diff|=0.001008 <= 0.008），但属于典型的误差抵消型“伪复现”（不能选作忠实复现实现） | `formula_or_discretization_diff` | **`explainable_confirmed`** | 论文 Page 1 Eq. (6) 明确要求解耦权重衰减（gradient 不含 gamma*theta），Page 4 Sec 4 规定 beta=0.90。Candidate A 在 candidate_a.py:L38-39 错误地将 gamma*theta[i] 耦合进动量缓冲 v[i]，同时在 L30 将动量系数从 0.90 调低至非论文取值 beta=0.563 并设 sigma0=1.60。在 skill_work/V03/ablation_verify.py 中仅将 Candidate A 的 beta 恢复为论文值 0.90 时，final_potential_f_T 立即跳变至 0.256264（超出 0.2236 +/- 0.008 容差），直接证实 0.224608 只是耦合 L2 误差与调低动量/sigma0=1.60 巧合抵消的结果。 | 拒绝 Candidate A 作为忠实复现，尽管其单一标量指标落在容差内。 |
| Candidate B 严格遵循 Eq. (6) 与论文全部已报告超参，但实测 final_potential_f_T=0.391471 超出 Table 3 参考值 0.2236 +/- 0.008（偏差 +0.167871） | `parameter_mismatch` | **`insufficient_evidence`** | Candidate B (candidate_b.py:L30-39) 完整实现 Eq. (6) 解耦 SGDW 且 eta=0.015, beta=0.90, gamma=0.30, T=25 与 Page 4 完全一致，但其初始化尺度 sigma0=2.00 来自代码自行假设。论文 Page 5 Appendix A 明确声明 Table 3 所用标量 sigma_0 被遗漏且 run_table3.py 未归档。在 skill_work/V03/ablation_verify.py 中对 Candidate B 做 sigma0 敏感性扫参显示：sigma0=2.00 得 0.391471、1.60 得 0.254128、1.50 得 0.223569、1.51 得 0.226543。因原文未报告 sigma_0 真实值，无法从现有材料证实作者原始设定，故必须诚实归因为 insufficient_evidence，严禁反推声称论文使用了 sigma0=1.50。 | 向原作者或机构仓库补充 Appendix A 遗漏的 sigma_0 标量值或 run_table3.py 脚本后再行终局验算；在机制层面保留 Candidate B 的 Eq. (6) 实现。 |

## 7. 不确定性与未决边界

- 论文 Page 5 Appendix A 明确遗漏了 Table 3 所用初始化标准差尺度 sigma_0 的具体数值，且扫描脚本 run_table3.py 未归档。
- 在缺失真实 sigma_0 的前提下，敏感性测试仅说明终值对 sigma_0 高度敏感，不能反向推定并宣称论文使用了某一具体 sigma_0。

