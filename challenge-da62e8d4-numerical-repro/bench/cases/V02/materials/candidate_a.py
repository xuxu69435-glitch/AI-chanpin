#!/usr/bin/env python3
"""Candidate A finite-difference solver for 1D Reaction-Diffusion."""

import json
import math


def initial_profile(xs):
    return [math.exp(-40.0 * ((x - 0.5) ** 2)) + 0.15 * math.cos(math.pi * x) for x in xs]


def trapz_mass(u, dx):
    return dx * (0.5 * u[0] + sum(u[1:-1]) + 0.5 * u[-1])


def solve_pde(D: float = 0.08, kappa: float = 0.10, M: int = 50, dt: float = 0.005, T: float = 0.5, theta: float = 0.0):
    dx = 1.0 / M
    xs = [j * dx for j in range(M + 1)]
    u = initial_profile(xs)
    m0 = trapz_mass(u, dx)
    n_steps = int(round(T / dt))
    r = D * dt / (dx * dx)

    # Explicit forward Euler (theta=0.0) with clamped Dirichlet endpoints u[0]=u[M]=0.0
    for _ in range(n_steps):
        u_next = [0.0] * (M + 1)
        for j in range(1, M):
            lap = u[j - 1] - 2.0 * u[j] + u[j + 1]
            u_next[j] = u[j] + r * lap - dt * kappa * u[j]
        u_next[0] = 0.0
        u_next[M] = 0.0
        u = u_next

    mT = trapz_mass(u, dx)
    return {"u": u, "mass_drift": abs(mT - m0), "peak_u": max(u)}


if __name__ == "__main__":
    reg1 = solve_pde(kappa=0.0)
    reg2 = solve_pde(kappa=0.10)
    print(
        json.dumps(
            {
                "candidate": "candidate_a",
                "theta": 0.0,
                "boundary": "dirichlet_zero",
                "pure_diffusion_mass_drift": round(reg1["mass_drift"], 15),
                "reaction_peak_u_T": round(reg2["peak_u"], 6),
            }
        )
    )
