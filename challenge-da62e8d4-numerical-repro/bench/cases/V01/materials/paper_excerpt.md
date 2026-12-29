# [Page 1] Standardized Quadratic-Interaction Ridge Regression on Tabular Benchmarks

## Abstract
Linear ridge regression augmented with degree-2 pairwise interaction features provides a fast, deterministic baseline across tabular regression suites. While our full benchmark evaluates 120 regression datasets from Penn Machine Learning Benchmarks (PMLB v1.0), reproducible calibration requires exact alignment of feature standardization scope and objective sample-size scaling.

---

# [Page 3] 3. Method and Mathematical Formulation

### 3.1 In-Fold Feature Standardization and Sample-Scaled Objective
Given an input matrix $X_{\text{raw}} \in \mathbb{R}^{N \times d}$ ($d = 5$), we first construct the degree-2 feature map $\phi(x) \in \mathbb{R}^{20}$ consisting of the $5$ original features, $5$ squared features $x_j^2$, and $10$ upper-triangular pairwise products $x_j x_k$ ($1 \le j < k \le 5$).

Crucially, during $K$-fold cross-validation ($K = 5$, contiguous deterministic folds without shuffling), **feature standardization must be fitted strictly inside each training fold** $\mathcal{I}_{\text{train}}$ using the **unbiased sample standard deviation (`ddof = 1`)**:

$$\mu_m = \frac{1}{N_{\text{train}}} \sum_{i \in \mathcal{I}_{\text{train}}} \Phi_{i,m}, \qquad s_m = \sqrt{\frac{1}{N_{\text{train}} - 1} \sum_{i \in \mathcal{I}_{\text{train}}} (\Phi_{i,m} - \mu_m)^2} \tag{3}$$

Both training and validation design matrices are standardized as $\tilde{\Phi}_{i,m} = (\Phi_{i,m} - \mu_m) / s_m$, and target centering $\tilde{y}_i = y_i - \bar{y}_{\text{train}}$ is computed solely from $\bar{y}_{\text{train}}$ on $\mathcal{I}_{\text{train}}$.

On each training fold of size $N_{\text{train}}$, weights $w \in \mathbb{R}^{20}$ minimize the **mean** squared residual plus $L_2$ penalty:

$$\mathcal{L}(w) = \frac{1}{N_{\text{train}}} \|\tilde{\Phi}_{\text{train}} w - \tilde{y}_{\text{train}}\|_2^2 + \lambda \|w\|_2^2, \qquad \lambda = 0.05 \tag{4}$$

Setting $\nabla_w \mathcal{L}(w) = 0$ yields the normal equations $(\tilde{\Phi}_{\text{train}}^\top \tilde{\Phi}_{\text{train}} + N_{\text{train}} \lambda I) w = \tilde{\Phi}_{\text{train}}^\top \tilde{y}_{\text{train}}$.

---

# [Page 4] 4. Synthetic Calibration Trial and Evaluation Protocol

### 4.1 Environment and Synthetic Friedman-1 Calibration Fixture
Reference experiments were executed in **Python 3.10.12** with **NumPy 1.24.3** (IEEE-754 float64). To allow lightweight verification without downloading the 120-dataset PMLB archive, we define a deterministic synthetic calibration fixture (`N = 200`, `d = 5`, Python `random.Random(2026)`):
- Features $x_{i,1}, \dots, x_{i,5} \stackrel{\text{i.i.d.}}{\sim} \text{Uniform}(0, 1)$ drawn row-by-row;
- Response $y_i = 10 \sin(\pi x_{i,1} x_{i,2}) + 20 (x_{i,3} - 0.5)^2 + 10 x_{i,4} + 5 x_{i,5} + \varepsilon_i$, with $\varepsilon_i \sim \mathcal{N}(0, 0.25^2)$ via `rng.gauss(0.0, 0.25)`.

### Table 2: 5-Fold Cross-Validation Reference Metrics on Synthetic Calibration Fixture
| Metric | Definition | Reference Value | Pre-Agreed Verification Tolerance |
|---|---|---:|---|
| `cv_r2_mean` | Arithmetic mean of test-fold $R^2$ across $K=5$ folds | `0.8170` | `abs_tol = 0.008` |
| `cv_rmse_mean` | Arithmetic mean of test-fold RMSE across $K=5$ folds | `2.1900` | `abs_tol = 0.035` |

---

# [Page 5] 5. Data and Code Availability
- Full 120-dataset PMLB benchmark scripts and raw CSV results are hosted at `https://github.com/example-org/pmlb-poly-ridge` (tag `v1.0.2`, commit `9a4c1e2`).
- PMLB v1.0 benchmark datasets must be fetched separately from the official PMLB Zenodo archive (`10.5281/zenodo.example`) and are not bundled in standalone verification packages.
