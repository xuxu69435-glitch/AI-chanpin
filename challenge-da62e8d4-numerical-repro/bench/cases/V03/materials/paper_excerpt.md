# [Page 1] Decoupled Weight Decay in Damped Momentum Optimization on Quartic Landscapes

## 2. Benchmark Potential and Decoupled Momentum Update
Consider the 8-dimensional anisotropic quartic benchmark potential ($d = 8$, index $k = 1, \dots, 8$):

$$f(\theta) = \sum_{k=1}^{8} \left[ \frac{0.25 + 0.15 k}{2} (\theta_k - c_k)^2 + 0.04 (\theta_k - c_k)^4 \right], \qquad c_k = \frac{(-1)^k}{k + 1} \tag{2}$$

Unlike classical $L_2$-regularized momentum (which injects $\gamma \theta_t$ into the gradient and momentum buffer), **Decoupled Momentum Weight Decay (SGDW)** updates the velocity buffer purely with $\nabla f(\theta_t)$ and applies multiplicative decay $(1 - \eta \gamma)$ directly to $\theta_t$:

$$v_{t+1} = \beta v_t + \nabla f(\theta_t), \qquad \theta_{t+1} = (1 - \eta \gamma)\theta_t - \eta v_{t+1} \tag{6}$$

---

# [Page 4] 4. Hyperparameter Protocol and Reference Trajectory Endpoint
All trajectories run for $T = 25$ iterations starting from $v_0 = 0$ with learning rate $\eta = 0.015$, momentum coefficient $\beta = 0.90$, and decoupled decay rate $\gamma = 0.30$.

### Table 3: Endpoint Potential at $T = 25$
| Metric Key | Paper Setup | Reported Value | Pre-Agreed Verification Tolerance |
|---|---|---:|---|
| `final_potential_f_T` | Eq. (6) Decoupled SGDW ($\eta=0.015, \beta=0.90, \gamma=0.30, T=25$) | `0.2236` | `abs_tol = 0.0080` |

---

# [Page 5] Appendix A: Initialization Note
Initial coordinates are sampled via Python `random.Random(7)` as $\theta_{0,k} = \sigma_0 \cdot \text{gauss}(0, 1)$ for $k = 1, \dots, 8$. *(Editorial note in archived preprint: the exact scalar value of the initialization scale $\sigma_0$ used for Table 3 was omitted from Appendix A, and the authors' sweep script `run_table3.py` was not archived.)*
