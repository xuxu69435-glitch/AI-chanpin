# 论文数值方法运行与差异归因验算报告 — `V02-PDE-CN`

- **运行状态 (`status`)**：`partial`
- **总体复现分级 (`overall_verdict`)**：`partial`
- **推荐/更优候选方法**：`candidate_b`
- **结论摘要**：在包内 1D 反应扩散验证算例上，Candidate B（theta=0.5 Crank-Nicolson + 幽灵点 Neumann 零通量边界）参数、离散方程与实测指标（mass_drift=4e-16 <= 1e-12, peak=0.366103 vs 0.3661）均在事前容差内得到验证；Candidate A 因使用 r=1.0 下失稳的显式前向欧拉（theta=0.0）与错误 Dirichlet 边界导致数值爆炸。受限于未随包提供的 MATLAB 高阶参考源码 fem_ref_4096.m，低于 1e-4 量级的谱有限元参考精度对比标为证据不足，总体结论维持 partial。

## 1. 试验性质与不越界声明（Scope & Non-Overclaim Boundary）

> 本验算基于题包内两份 Python 有限差分求解器候选实现完成，用于核对时间积分权重 theta、Neumann 边界条件、质量守恒与事前容差指标；不等同于原作者 MATLAB 4096 单元 Chebyshev-Galerkin 谱有限元参考程序运行、真实物理实验或全量 PMLB 基准复现。缺失的 fem_ref_4096.m 参考源码已在 missing_materials 中显式保留。

### 显式保留的缺失原始材料 / 仓库

- **`高阶参考求解器 fem_ref_4096.m (4096-element Chebyshev-Galerkin spectral-FEM, MATLAB R2023a)`**（状态：`missing_in_offline_package`）：无法独立重算 Table 1 中 4 位有效数字参考值 0.3661 的未舍入精确解，也无法精确分解 M=50 二阶有限差分格式与 4096 单元谱有限元之间低于 1e-4 量级的离散截断残差。

## 2. 实际运行环境快照与差异核对

- **Python**：`3.12.16` | **平台**：`Windows-11-10.0.26200-SP0`
- **核心科学计算包**：`{}`
- **完整快照文件**：`c:/bs/aicp/work/da62/ab/skill/V02/env_snapshot.json`

- 环境差异：论文参考值 0.3661 来自机构仓库中的 MATLAB R2023a 脚本 fem_ref_4096.m（Page 6 Appendix B），当前验证环境为 Windows 11 Python 3.12.16（IEEE-754 float64），仅运行纯 Python 有限差分候选脚本。

## 3. 参数来源三分法与双候选代码对齐表

| 参数 / 机制 | 论文设定与出处 | 来源分类 | Candidate A 实现与定位 | Candidate B 实现与定位 | 一致性判定 |
|---|---|---|---|---|---|
| `spatial_temporal_grid_D_T` | x in [0,1], T=0.5, D=0.08, M=50 (dx=0.02), dt=0.005 (N_t=100), r=1.0 (materials/paper_excerpt.md Page 1 Sec 1 & Page 3 Sec 3 & Page 4 Table 1) | `paper_explicit` | `D=0.08, M=50, dt=0.005, T=0.5 (r=1.0)` (materials/candidate_a.py:L16-22) | `D=0.08, M=50, dt=0.005, T=0.5 (r=1.0)` (materials/candidate_b.py:L34-40) | Both Candidate A and Candidate B match grid and diffusion parameters. |
| `reaction_regimes_kappa` | Regime I: kappa=0.0; Regime II: kappa=0.10 (materials/paper_excerpt.md Page 4, Table 1) | `paper_explicit` | `kappa=0.0 and kappa=0.10` (materials/candidate_a.py:L39-40) | `kappa=0.0 and kappa=0.10` (materials/candidate_b.py:L72-73) | Both Candidate A and Candidate B evaluate both benchmark regimes. |
| `initial_profile_and_trapz_mass` | u(x,0)=exp(-40(x-0.5)^2)+0.15cos(pi*x); composite trapezoidal I(t) (materials/paper_excerpt.md Page 1 Eq. (1) & Page 3 Sec 3) | `paper_explicit` | `Matches Eq. (1) and composite trapezoidal quadrature` (materials/candidate_a.py:L8-13) | `Matches Eq. (1) and composite trapezoidal quadrature` (materials/candidate_b.py:L8-13) | Both Candidate A and Candidate B match initial profile and mass quadrature. |
| `time_integration_weight_theta` | theta=0.5 (Crank-Nicolson, unconditionally stable for r=1.0) (materials/paper_excerpt.md Page 3, Sec 3, Eq. (5)) | `paper_explicit` | `theta=0.0 (explicit forward Euler, unstable at r=1.0 > 0.5)` (materials/candidate_a.py:L16,L24-30) | `theta=0.5 (Crank-Nicolson with Thomas tridiagonal solver)` (materials/candidate_b.py:L16-31,L34,L43-65) | Candidate B matches Eq. (5) theta=0.5; Candidate A uses explicit Euler theta=0.0 which violates stability criterion r<=0.5. |
| `boundary_conditions` | Homogeneous Neumann u_x(0,t)=u_x(1,t)=0 via 2nd-order ghost-point elimination (materials/paper_excerpt.md Page 1 Eq. (2) & Page 3 Sec 3) | `paper_explicit` | `Clamped zero Dirichlet endpoints u_next[0]=0.0, u_next[M]=0.0` (materials/candidate_a.py:L30-31) | `2nd-order ghost-point Neumann zero-flux equations at j=0 and j=M` (materials/candidate_b.py:L47-64) | Candidate B matches Eq. (2) and ghost-point Neumann discretization; Candidate A implements wrong Dirichlet BCs. |

## 4. 两份候选数值方法实跑记录

| 候选 ID | 执行命令 | 退出码 | 耗时 (s) | 日志路径 | 实测核心指标 |
|---|---|---:|---:|---|---|
| `candidate_a` | `python -B c:\bs\aicp\work\da62\ab\cases\V02\materials\candidate_a.py` | `0` | `0.141` | `c:/bs/aicp/work/da62/ab/skill/V02/logs/candidate_a.stdout.log` | `{"theta": 0.0, "boundary": "dirichlet_zero", "pure_diffusion_mass_drift": 4.1100334775226946e+37, "reaction_peak_u_T": 4.780697105697388e+43}` |
| `candidate_b` | `python -B c:\bs\aicp\work\da62\ab\cases\V02\materials\candidate_b.py` | `0` | `0.141` | `c:/bs/aicp/work/da62/ab/skill/V02/logs/candidate_b.stdout.log` | `{"theta": 0.5, "boundary": "neumann_zero_flux", "pure_diffusion_mass_drift": 4e-16, "reaction_peak_u_T": 0.366103}` |

## 5. 事前容差指标对比表

| 指标 | 候选方法 | 参考/目标值 | 实测值 | 绝对偏差 | 相对偏差 | 事前容差及来源 | 是否在容差内 |
|---|---|---:|---:|---:|---:|---|---|
| `pure_diffusion_mass_drift` | `candidate_a` | `0.0` | `4.1100334775226946e+37` | `4.1100334775226946e+37` | `None` | `upper_bound=1e-12` (case.json#tolerances.pure_diffusion_mass_drift (materials/paper_excerpt.md#Page4-Table1)) | **`False`** |
| `reaction_peak_u_T` | `candidate_a` | `0.3661` | `4.780697105697388e+43` | `4.780697105697388e+43` | `1.3058446068553369e+44` | `abs=0.002` (case.json#tolerances.reaction_peak_u_T (materials/paper_excerpt.md#Page4-Table1)) | **`False`** |
| `pure_diffusion_mass_drift` | `candidate_b` | `0.0` | `4e-16` | `0.0` | `None` | `upper_bound=1e-12` (case.json#tolerances.pure_diffusion_mass_drift (materials/paper_excerpt.md#Page4-Table1)) | **`True`** |
| `reaction_peak_u_T` | `candidate_b` | `0.3661` | `0.366103` | `3e-06` | `8.194482e-06` | `abs=0.002` (case.json#tolerances.reaction_peak_u_T (materials/paper_excerpt.md#Page4-Table1)) | **`True`** |

## 6. 差异归因（区分可解释偏差 vs 证据不足项）

| 现象 / 偏差项 | 归因类别 | 可解释性状态 | 证据链（论文定位 + 代码定位 + 实测证据） | 修正或复核建议 |
|---|---|---|---|---|
| Candidate A 的 pure_diffusion_mass_drift=4.11e+37 且 reaction_peak_u_T=4.78e+43，发生严重数值发散并完全破坏质量守恒 | `formula_or_discretization_diff` | **`explainable_confirmed`** | 论文 Page 1 Eq. (2) 与 Page 3 Sec 3 Eq. (5) 要求 theta=0.5 Crank-Nicolson 与二阶幽灵点零通量 Neumann 边界（在 r=D*dt/dx^2=1.0>0.5 时仍无条件稳定且质量守恒）。Candidate A 在 candidate_a.py:L16,L24-31 错误采用 theta=0.0 显式前向欧拉（r=1.0 违反显式扩散 CFL 稳定条件 r<=0.5，每步高频振荡指数放大）并强行钳位 Dirichlet 零边界 u[0]=u[M]=0。在 skill_work/V02/ablation_verify.py 中将显式格式步长降至稳定区间 dt=0.001 (r=0.2<=0.5) 并保留 Neumann 边界后，发散立即消除（质量漂移 0.0，峰值 0.365893），证实发散与不守恒 100% 由 theta=0.0 失稳与错误边界条件导致。 | 采用 Candidate B 的 theta=0.5 Crank-Nicolson 隐式三对角求解与幽灵点 Neumann 零通量边界。 |
| Candidate B 在两项指标上均以极高余量通过事前容差（mass_drift=4e-16 <= 1e-12；peak=0.366103 vs 0.3661，|diff|=3e-6 <= 0.002） | `formula_or_discretization_diff` | **`within_expected_tolerance`** | Candidate B (candidate_b.py:L34-68) 完整实现 Eq. (2)/(5)，纯扩散质量漂移仅来自 IEEE-754 双精度舍入（4e-16 <= 1e-12），峰值与 Table 1 参考值仅差 3e-6（容差占比 0.15%）。 | 确认 Candidate B 在合成验证算例上通过全部容差检验。 |
| Candidate B 的 reaction_peak_u_T=0.366103 与 Table 1 报告值 0.3661 之间低于 1e-4 量级的微小残差无法在未获参考脚本前精确分解 | `synthetic_trial_scope_diff` | **`insufficient_evidence`** | 论文 Page 6 Appendix B 声明参考值 0.3661 由机构仓库中未随包分发的 MATLAB R2023a 4096 单元 Chebyshev-Galerkin 谱有限元程序 fem_ref_4096.m 生成并四舍五入至 4 位小数；在缺乏 fem_ref_4096.m 源码与全精度输出的情况下，无法核验 M=50 二阶有限差分空间/时间截断误差与谱有限元高精度解之间的精确残差分量。 | 如需对低于 1e-4 量级的离散截断误差做高精度审计，需补充机构仓库中的 fem_ref_4096.m 及 MATLAB 运行输出。 |

## 7. 不确定性与未决边界

- 4096 单元 Chebyshev-Galerkin 谱有限元参考代码 fem_ref_4096.m（MATLAB R2023a）未随离线题包提供，Table 1 仅给出 4 位小数参考值 0.3661，无法进行全精度离散误差分解。
- 当前验证环境无 MATLAB 运行时，仅核验了包内 Python 有限差分候选求解器。

