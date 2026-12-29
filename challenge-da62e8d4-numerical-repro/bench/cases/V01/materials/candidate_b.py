#!/usr/bin/env python3
"""Candidate B implementation for Quadratic-Interaction Ridge Regression."""

import json
import math
import random


def generate_fixture(n: int = 200, d: int = 5, seed: int = 2026):
    rng = random.Random(seed)
    X_raw, y = [], []
    for _ in range(n):
        row = [rng.random() for _ in range(d)]
        noise = rng.gauss(0.0, 0.25)
        yi = (
            10.0 * math.sin(math.pi * row[0] * row[1])
            + 20.0 * ((row[2] - 0.5) ** 2)
            + 10.0 * row[3]
            + 5.0 * row[4]
            + noise
        )
        X_raw.append(row)
        y.append(yi)
    return X_raw, y


def poly_features(X_raw):
    feats = []
    for r in X_raw:
        d = len(r)
        phi = list(r) + [v * v for v in r]
        for j in range(d):
            for k in range(j + 1, d):
                phi.append(r[j] * r[k])
        feats.append(phi)
    return feats


def solve_linear_system(A, b):
    m = len(b)
    M = [list(A[i]) + [b[i]] for i in range(m)]
    for col in range(m):
        piv = max(range(col, m), key=lambda r: abs(M[r][col]))
        M[col], M[piv] = M[piv], M[col]
        div = M[col][col]
        for j in range(col, m + 1):
            M[col][j] /= div
        for r in range(m):
            if r != col and M[r][col] != 0.0:
                factor = M[r][col]
                for j in range(col, m + 1):
                    M[r][j] -= factor * M[col][j]
    return [M[i][m] for i in range(m)]


def run_cv(lambda_reg: float = 0.05, k_folds: int = 5):
    X_raw, y = generate_fixture()
    Phi = poly_features(X_raw)
    n = len(Phi)
    p = len(Phi[0])

    fold_size = n // k_folds
    r2_list, rmse_list = [], []

    for f in range(k_folds):
        val_idx = set(range(f * fold_size, (f + 1) * fold_size))
        tr_idx = [i for i in range(n) if i not in val_idx]
        va_idx = sorted(val_idx)
        n_tr = len(tr_idx)

        # Strictly in-fold standardization using sample std (ddof=1), matching Eq. (3)
        means = [sum(Phi[i][m] for i in tr_idx) / n_tr for m in range(p)]
        stds = [math.sqrt(sum((Phi[i][m] - means[m]) ** 2 for i in tr_idx) / (n_tr - 1)) for m in range(p)]
        y_mean = sum(y[i] for i in tr_idx) / n_tr

        XtX = [[0.0] * p for _ in range(p)]
        Xty = [0.0] * p
        for i in tr_idx:
            row = [(Phi[i][m] - means[m]) / stds[m] for m in range(p)]
            yc = y[i] - y_mean
            for a in range(p):
                Xty[a] += row[a] * yc
                ra = row[a]
                for b_i in range(p):
                    XtX[a][b_i] += ra * row[b_i]
        # Multiply lambda_reg by n_tr to match (1 / N_train) residual scaling in Eq. (4)
        for a in range(p):
            XtX[a][a] += n_tr * lambda_reg

        w = solve_linear_system(XtX, Xty)
        preds = [
            y_mean + sum(((Phi[i][m] - means[m]) / stds[m]) * w[m] for m in range(p))
            for i in va_idx
        ]
        y_val = [y[i] for i in va_idx]
        yv_bar = sum(y_val) / len(y_val)
        ss_res = sum((yp - yt) ** 2 for yp, yt in zip(preds, y_val))
        ss_tot = sum((yt - yv_bar) ** 2 for yt in y_val)
        r2_list.append(1.0 - ss_res / ss_tot)
        rmse_list.append(math.sqrt(ss_res / len(y_val)))

    return {
        "candidate": "candidate_b",
        "lambda_reg": lambda_reg,
        "cv_r2_mean": round(sum(r2_list) / k_folds, 6),
        "cv_rmse_mean": round(sum(rmse_list) / k_folds, 6),
    }


if __name__ == "__main__":
    print(json.dumps(run_cv()))
