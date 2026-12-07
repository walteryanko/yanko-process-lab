"""Independent Pontryagin check of APMonitor's unperturbed economic objective.

Run: python batch_pmp.py. Requires numpy and scipy.
A and B are normalized concentrations and t is the source's dimensionless time.
"""
import csv
from pathlib import Path
import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parent
gamma = 620000.0 / 4000.0**2
umin = 4000.0 * math.exp(-2500.0 / 298.0)
umax = 4000.0 * math.exp(-2500.0 / 398.0)


def reaction_rate(a, b, z):
    # H is strictly concave in u when B p_B > 0. At B=0 use the sign rule.
    if b <= 1e-15:
        return umax if z >= 0 else umin
    return min(umax, max(umin, (a*a*z)/(2*gamma*b)))


def rhs(t, x):
    a, b, z = x
    u = reaction_rate(a, b, z)
    consumption = u*a*a
    removal_rate = gamma*u*u
    return [-consumption, consumption-removal_rate*b, 2*u*a*z + (1-z)*removal_rate]


def integrate(z0, **kwargs):
    sol = solve_ivp(rhs, (0, 1), (1, 0, z0), method='DOP853',
                    atol=2e-13, rtol=2e-12, max_step=.01, **kwargs)
    if not sol.success:
        raise ArithmeticError(sol.message)
    return sol


def main():
    z0 = brentq(lambda v: integrate(v).y[2, -1]-1, -0.15, 0.2, xtol=5e-15)
    grid = np.linspace(0, 1, 501)
    sol = integrate(z0, t_eval=grid)
    a, b, z = sol.y
    with (ROOT/'batch_pmp_nominal.csv').open('w', newline='') as dst:
        writer = csv.writer(dst)
        writer.writerow(['t', 'a', 'b', 'c', 'z', 'T_K'])
        for t, ai, bi, zi in zip(grid, a, b, z):
            ui = reaction_rate(ai, bi, zi)
            writer.writerow([t, ai, bi, 1-ai-bi, zi, -2500/math.log(ui/4000.)])
    print(f'z0={z0:.12g}; z(1)={z[-1]:.12g}; A(1)={a[-1]:.12g}; B(1)={b[-1]:.12g}; C(1)={1-a[-1]-b[-1]:.12g}')


if __name__ == '__main__':
    main()
