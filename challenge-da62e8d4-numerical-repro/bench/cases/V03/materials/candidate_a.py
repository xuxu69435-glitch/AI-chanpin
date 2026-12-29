#!/usr/bin/env python3
"""Candidate A optimizer: coupled L2 gradient penalty with tuned lower momentum."""

import json
import random


def grad_f(theta):
    g = []
    for idx, th in enumerate(theta):
        k = idx + 1
        ck = ((-1.0) ** k) / (k + 1.0)
        diff = th - ck
        ak = 0.25 + 0.15 * k
        g.append(ak * diff + 0.16 * (diff ** 3))
    return g


def eval_f(theta):
    tot = 0.0
    for idx, th in enumerate(theta):
        k = idx + 1
        ck = ((-1.0) ** k) / (k + 1.0)
        diff = th - ck
        ak = 0.25 + 0.15 * k
        tot += 0.5 * ak * (diff ** 2) + 0.04 * (diff ** 4)
    return tot


def run_opt(eta: float = 0.015, beta: float = 0.563, gamma: float = 0.30, steps: int = 25, sigma0: float = 1.60, seed: int = 7):
    rng = random.Random(seed)
    theta = [sigma0 * rng.gauss(0.0, 1.0) for _ in range(8)]
    v = [0.0] * 8

    # Coupled L2 penalty inside momentum buffer (violates Eq. 6!) + non-paper beta=0.62
    for _ in range(steps):
        g = grad_f(theta)
        for i in range(8):
            v[i] = beta * v[i] + (g[i] + gamma * theta[i])
            theta[i] = theta[i] - eta * v[i]

    return {
        "candidate": "candidate_a",
        "update_rule": "coupled_l2_momentum",
        "eta": eta,
        "beta": beta,
        "gamma": gamma,
        "sigma0": sigma0,
        "final_potential_f_T": round(eval_f(theta), 6),
    }


if __name__ == "__main__":
    print(json.dumps(run_opt()))
