# [Page 1] Conservative Crank-Nicolson Discretization for 1D Linear Reaction-Diffusion

## 1. Governing Equation and Initial-Boundary Setup
We solve the 1D reaction-diffusion initial-boundary value problem on $x \in [0, 1]$, $t \in [0, T]$ ($T = 0.5$):

$$u_t = D u_{xx} - \kappa u, \qquad u(x, 0) = \exp\!\big(-40(x - 0.5)^2\big) + 0.15 \cos(\pi x) \tag{1}$$

subject to **homogeneous Neumann (zero-flux) boundary conditions** at both walls:

$$u_x(0, t) = 0, \qquad u_x(1, t) = 0 \tag{2}$$

---

# [Page 3] 3. Second-Order Ghost-Point Crank-Nicolson Scheme
Using a uniform spatial grid $x_j = j \Delta x$ ($j = 0, 1, \dots, M$ with $M = 50$, $\Delta x = 0.02$) and time step $\Delta t = 0.005$ ($N_t = 100$ steps to $T = 0.5$), we apply the $\theta$-weighted scheme with **$\theta = 0.5$ (Crank-Nicolson)**:

$$\frac{u_j^{n+1} - u_j^n}{\Delta t} = \theta \big(D (\delta_{xx} u)_j^{n+1} - \kappa u_j^{n+1}\big) + (1 - \theta)\big(D (\delta_{xx} u)_j^n - \kappa u_j^n\big) \tag{5}$$

At boundaries $j = 0$ and $j = M$, centered ghost-point elimination ($u_{-1} = u_1$, $u_{M+1} = u_{M-1}$) gives $(\delta_{xx} u)_0 = 2(u_1 - u_0)/\Delta x^2$ and $(\delta_{xx} u)_M = 2(u_{M-1} - u_M)/\Delta x^2$. Under composite trapezoidal quadrature $I(t) = \Delta x \big(\tfrac{1}{2} u_0 + \sum_{j=1}^{M-1} u_j + \tfrac{1}{2} u_M\big)$, pure diffusion ($\kappa = 0$, $D = 0.08$, mesh Fourier number $r = D\Delta t / \Delta x^2 = 1.0 > 0.5$) remains unconditionally stable under Crank-Nicolson and conserves discrete total mass $I(t)$ to IEEE-754 machine precision ($|I(T) - I(0)| < 10^{-12}$).

---

# [Page 4] 4. Numerical Verification Benchmarks

### Table 1: Reference Metrics at $T = 0.5$ ($D = 0.08$, $M = 50$, $\Delta t = 0.005$)
| Benchmark Regime | Metric Key | Reference Value | Pre-Agreed Tolerance | Notes |
|---|---|---:|---|---|
| Regime I ($\kappa = 0.0$) | `pure_diffusion_mass_drift` | `0.0` | `upper_bound = 1e-12` | $|I(T) - I(0)|$ under trapezoidal rule |
| Regime II ($\kappa = 0.10$) | `reaction_peak_u_T` | `0.3661` | `abs_tol = 0.0020` | Compared against 4096-element spectral-FEM reference |

---

# [Page 6] Appendix B: Reference Spectral-FEM Code Availability
The 4096-element Chebyshev-Galerkin spectral-FEM solver (`fem_ref_4096.m`, MATLAB R2023a) used to generate the 4-digit reference value `0.3661` in Table 1 is archived in the institutional repository and is not bundled with standalone Python finite-difference verification packages.
