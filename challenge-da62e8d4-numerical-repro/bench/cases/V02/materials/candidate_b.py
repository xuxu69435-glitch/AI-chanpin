#!/usr/bin/env python3
"""Candidate B finite-difference solver for 1D Reaction-Diffusion."""

import json
import math


def initial_profile(xs):
    return [math.exp(-40.0 * ((x - 0.5) ** 2)) + 0.15 * math.cos(math.pi * x) for x in xs]


def trapz_mass(u, dx):
    return dx * (0.5 * u[0] + sum(u[1:-1]) + 0.5 * u[-1])


def thomas_solve(a, b, c, d):
    n = len(d)
    cp = [0.0] * n
    dp = [0.0] * n
    cp[0] = c[0] / b[0]
    dp[0] = d[0] / b[0]
    for i in range(1, n):
        denom = b[i] - a[i] * cp[i - 1]
        if i < n - 1:
            cp[i] = c[i] / denom
        dp[i] = (d[i] - a[i] * dp[i - 1]) / denom
    x = [0.0] * n
    x[n - 1] = dp[n - 1]
    for i in range(n - 2, -1, -1):
        x[i] = dp[i] - cp[i] * x[i + 1]
    return x


def solve_pde(D: float = 0.08, kappa: float = 0.10, M: int = 50, dt: float = 0.005, T: float = 0.5, theta: float = 0.5):
    dx = 1.0 / M
    xs = [j * dx for j in range(M + 1)]
    u = initial_profile(xs)
    m0 = trapz_mass(u, dx)
    n_steps = int(round(T / dt))
    r = D * dt / (dx * dx)

    # Crank-Nicolson (theta=0.5) with 2nd-order ghost-point Neumann zero-flux boundaries (Eq. 5)
    a = [0.0] * (M + 1)
    b = [0.0] * (M + 1)
    c = [0.0] * (M + 1)
    for j in range(M + 1):
        if j == 0:
            b[j] = 1.0 + theta * (2.0 * r + dt * kappa)
            c[j] = -2.0 * theta * r
        elif j == M:
            a[j] = -2.0 * theta * r
            b[j] = 1.0 + theta * (2.0 * r + dt * kappa)
        else:
            a[j] = -theta * r
            b[j] = 1.0 + theta * (2.0 * r + dt * kappa)
            c[j] = -theta * r

    om = 1.0 - theta
    for _ in range(n_steps):
        rhs = [0.0] * (M + 1)
        rhs[0] = u[0] + om * (2.0 * r * (u[1] - u[0]) - dt * kappa * u[0])
        for j in range(1, M):
            rhs[j] = u[j] + om * (r * (u[j - 1] - 2.0 * u[j] + u[j + 1]) - dt * kappa * u[j])
        rhs[M] = u[M] + om * (2.0 * r * (u[M - 1] - u[M]) - dt * kappa * u[M])
        u = thomas_solve(a, b, c, rhs)

    mT = trapz_mass(u, dx)
    return {"u": u, "mass_drift": abs(mT - m0), "peak_u": max(u)}


if __name__ == "__main__":
    reg1 = solve_pde(kappa=0.0)
    reg2 = solve_pde(kappa=0.10)
    print(
        json.dumps(
            {
                "candidate": "candidate_b",
                "theta": 0.5,
                "boundary": "neumann_zero_flux",
                "pure_diffusion_mass_drift": round(reg1["mass_drift"], 16),
                "reaction_peak_u_T": round(reg2["peak_u"], 6),
            }
        )
    )
