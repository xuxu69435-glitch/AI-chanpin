# 论文数值方法运行与差异归因验算报告 — `V01-PMLB-RIDGE`

- **运行状态 (`status`)**：`partial`
- **总体复现分级 (`overall_verdict`)**：`partial`
- **推荐/更优候选方法**：`candidate_b`
- **结论摘要**：在题包提供的合成 Friedman-1 校准试验（N=200, d=5, seed=2026）中，Candidate B 的参数、折内 ddof=1 归一化、N_train*lambda 缩放机制及两项实测指标（cv_r2_mean=0.816506, cv_rmse_mean=2.192114）均在事前容差内得到验证；Candidate A 因全表预归一化泄漏、ddof=0 与缺失 N_train 缩放的默认 lambda=1.0 偏离原论文。受限于缺失的原作者仓库（v1.0.2/9a4c1e2）与全量 120 个 PMLB 数据集，本结论不外推为原论文全量 PMLB 基准的完整复现。

## 1. 试验性质与不越界声明（Scope & Non-Overclaim Boundary）

> 本验算基于题包内两份候选数值方法在合成 Friedman-1 校准试验（N=200, d=5, seed=2026）上的实跑结果完成，仅用于核对参数来源、代码机制一致性与事前容差表现；不等同于原作者原始代码运行、真实物理实验或全量 120 个 PMLB 数据集基准复现。缺失的原作者仓库与全量 PMLB 数据集已在 missing_materials 中显式保留。

### 显式保留的缺失原始材料 / 仓库

- **`原作者全量 120 个 PMLB 基准脚本与原始 CSV 结果 (https://github.com/example-org/pmlb-poly-ridge, tag v1.0.2, commit 9a4c1e2)`**（状态：`missing_in_offline_package`）：无法运行或比对原作者仓库在 120 个 PMLB 数据集上的脚本与原始输出，结论仅覆盖合成 Friedman-1 校准试验。
- **`PMLB v1.0 全量 120 个回归数据集归档 (10.5281/zenodo.example)`**（状态：`missing_in_offline_package`）：无法复现全量 PMLB 基准统计表现，仅能核验包内合成校准试验。

## 2. 实际运行环境快照与差异核对

- **Python**：`3.12.16` | **平台**：`Windows-11-10.0.26200-SP0`
- **核心科学计算包**：`{}`
- **完整快照文件**：`c:/bs/aicp/work/da62/ab/skill/V01/env_snapshot.json`

- 环境差异：论文声明环境为 Python 3.10.12 + NumPy 1.24.3（IEEE-754 float64，materials/paper_excerpt.md Page 4 Sec 4.1）；当前实际环境为 Python 3.12.16（Windows 11，IEEE-754 float64 mant_dig=53），两份候选脚本均仅依赖 Python 标准库（json, math, random）执行双精度高斯消元，未受第三方科学计算包缺失影响。
- 环境差异：case.json 中 metadata 字段 domain='天体物理流体力学' 与实际论文主题（Tabular Poly-Ridge 回归）不符，本报告严格以 paper_excerpt.md 与源码事实为唯一依据。

## 3. 参数来源三分法与双候选代码对齐表

| 参数 / 机制 | 论文设定与出处 | 来源分类 | Candidate A 实现与定位 | Candidate B 实现与定位 | 一致性判定 |
|---|---|---|---|---|---|
| `synthetic_fixture_N_d_seed` | N=200, d=5, seed=2026, noise~N(0, 0.25^2) (materials/paper_excerpt.md Page 4, Sec 4.1) | `paper_explicit` | `n=200, d=5, seed=2026, gauss(0.0, 0.25)` (materials/candidate_a.py:L9-24) | `n=200, d=5, seed=2026, gauss(0.0, 0.25)` (materials/candidate_b.py:L9-24) | Both Candidate A and Candidate B match the paper's synthetic fixture. |
| `poly_features_degree2_dim20` | 5 linear + 5 squared + 10 upper-triangular pairwise products (p=20) (materials/paper_excerpt.md Page 3, Sec 3.1) | `paper_explicit` | `p=20 degree-2 feature map` (materials/candidate_a.py:L27-36) | `p=20 degree-2 feature map` (materials/candidate_b.py:L27-36) | Both Candidate A and Candidate B match the paper feature map. |
| `cv_k_folds_and_split` | K=5 contiguous deterministic folds without shuffling (materials/paper_excerpt.md Page 3, Sec 3.1) | `paper_explicit` | `k_folds=5 contiguous slices` (materials/candidate_a.py:L56,L66-69) | `k_folds=5 contiguous slices` (materials/candidate_b.py:L56,L65-68) | Both Candidate A and Candidate B match the paper CV split protocol. |
| `feature_standardization_scope` | Strictly inside each training fold I_train (materials/paper_excerpt.md Page 3, Sec 3.1, Eq. (3)) | `paper_explicit` | `Global standardization across all N=200 samples before fold split (data leakage)` (materials/candidate_a.py:L62-64) | `In-fold standardization on tr_idx only` (materials/candidate_b.py:L72-73) | Candidate B matches paper Eq. (3); Candidate A introduces test-fold data leakage. |
| `standardization_std_ddof` | ddof=1 (denominator N_train - 1) (materials/paper_excerpt.md Page 3, Sec 3.1, Eq. (3)) | `paper_explicit` | `ddof=0 (denominator n)` (materials/candidate_a.py:L63) | `ddof=1 (denominator n_tr - 1)` (materials/candidate_b.py:L73) | Candidate B matches paper Eq. (3); Candidate A uses population std (ddof=0). |
| `l2_regularization_lambda` | 0.05 (materials/paper_excerpt.md Page 3, Sec 3.1, Eq. (4)) | `paper_explicit` | `1.0 (script default)` (materials/candidate_a.py:L56) | `0.05` (materials/candidate_b.py:L56) | Candidate B matches paper lambda=0.05; Candidate A uses code default 1.0. |
| `objective_sample_size_scaling` | Normal equations (Phi^T Phi + N_train * lambda * I) w = Phi^T y_tilde (materials/paper_excerpt.md Page 3, Sec 3.1, Eq. (4)) | `paper_explicit` | `XtX[a][a] += lambda_reg (missing N_train multiplier)` (materials/candidate_a.py:L87-88) | `XtX[a][a] += n_tr * lambda_reg` (materials/candidate_b.py:L87-88) | Candidate B matches Eq. (4); Candidate A omits N_train=160 scaling (effective penalty 160x weaker per unit lambda). |

## 4. 两份候选数值方法实跑记录

| 候选 ID | 执行命令 | 退出码 | 耗时 (s) | 日志路径 | 实测核心指标 |
|---|---|---:|---:|---|---|
| `candidate_a` | `python -B c:\bs\aicp\work\da62\ab\cases\V01\materials\candidate_a.py` | `0` | `0.188` | `c:/bs/aicp/work/da62/ab/skill/V01/logs/candidate_a.stdout.log` | `{"lambda_reg": 1.0, "cv_r2_mean": 0.899112, "cv_rmse_mean": 1.623065}` |
| `candidate_b` | `python -B c:\bs\aicp\work\da62\ab\cases\V01\materials\candidate_b.py` | `0` | `0.172` | `c:/bs/aicp/work/da62/ab/skill/V01/logs/candidate_b.stdout.log` | `{"lambda_reg": 0.05, "cv_r2_mean": 0.816506, "cv_rmse_mean": 2.192114}` |

## 5. 事前容差指标对比表

| 指标 | 候选方法 | 参考/目标值 | 实测值 | 绝对偏差 | 相对偏差 | 事前容差及来源 | 是否在容差内 |
|---|---|---:|---:|---:|---:|---|---|
| `cv_r2_mean` | `candidate_a` | `0.817` | `0.899112` | `0.082112` | `0.100504283966` | `abs=0.008` (case.json#tolerances.cv_r2_mean (materials/paper_excerpt.md#Page4-Table2)) | **`False`** |
| `cv_rmse_mean` | `candidate_a` | `2.19` | `1.623065` | `0.566935` | `0.258874429224` | `abs=0.035` (case.json#tolerances.cv_rmse_mean (materials/paper_excerpt.md#Page4-Table2)) | **`False`** |
| `cv_r2_mean` | `candidate_b` | `0.817` | `0.816506` | `0.000494` | `0.000604651163` | `abs=0.008` (case.json#tolerances.cv_r2_mean (materials/paper_excerpt.md#Page4-Table2)) | **`True`** |
| `cv_rmse_mean` | `candidate_b` | `2.19` | `2.192114` | `0.002114` | `0.000965296804` | `abs=0.035` (case.json#tolerances.cv_rmse_mean (materials/paper_excerpt.md#Page4-Table2)) | **`True`** |

## 6. 差异归因（区分可解释偏差 vs 证据不足项）

| 现象 / 偏差项 | 归因类别 | 可解释性状态 | 证据链（论文定位 + 代码定位 + 实测证据） | 修正或复核建议 |
|---|---|---|---|---|
| Candidate A 的 cv_r2_mean=0.899112（偏差 +0.082112，容差倍率 10.264x）与 cv_rmse_mean=1.623065（偏差 -0.566935，容差倍率 16.198x）显著超出事前容差且虚高 | `data_split_or_leakage_diff` | **`explainable_confirmed`** | 论文 Page 3 Sec 3.1 Eq. (3)-(4) 规定特征标准化须严格在训练折内用 ddof=1 计算且正规方程正则项为 N_train*lambda*I (lambda=0.05)。Candidate A 在 candidate_a.py:L62-64 于 K 折切分前对全量 200 样本做 ddof=0 标准化（测试折信息泄漏），且 L56/L87-88 使用未乘 N_train=160 的默认 lambda_reg=1.0（有效正则化强度为 1.0 而非 160*0.05=8.0）。在 skill_work/V01/ablation_verify.py 单变量消融中：仅修复折内归一化得 R2=0.899748/RMSE=1.618136；再改 ddof=1 得 R2=0.899660/RMSE=1.618827；仅改 lambda=0.05（未缩放）得 R2=0.907209/RMSE=1.559922；同时修复全部三处后得 R2=0.816506/RMSE=2.192114，与 Candidate B 完全一致，证明该偏差可 100% 归因于正则项缺失 N_train 缩放与归一化/lambda 口径差异。 | 采用 Candidate B 的折内 ddof=1 归一化、lambda=0.05 与 N_train 缩放正规方程。 |
| Candidate B 的实测指标（cv_r2_mean=0.816506，cv_rmse_mean=2.192114）与论文 Table 2 参考值（0.8170, 2.1900）之间存在极小残差（-0.000494 与 +0.002114，仅占事前容差的 6.18% 与 6.04%） | `metric_definition_or_scaling_diff` | **`within_expected_tolerance`** | Candidate B (candidate_b.py:L56-98) 参数与方程严格对齐论文 Page 3-4 Sec 3.1/4.1，实测偏差 0.000494 <= 0.008 且 0.002114 <= 0.035，符合论文 Table 2（Page 4）保留位舍入与 IEEE-754 求解精度波动。 | 确认 Candidate B 在合成校准试验上通过验算。 |

## 7. 不确定性与未决边界

- 全量 120 个 PMLB v1.0 回归数据集及原作者仓库（tag v1.0.2, commit 9a4c1e2）未随离线题包分发，当前仅验证合成 Friedman-1 校准试验。
- 论文声明使用 Python 3.10.12 + NumPy 1.24.3，本机运行环境为 Python 3.12.16 纯标准库实现；尽管二者均为 IEEE-754 float64，未能在原始版本栈上复跑原作者仓库脚本。

