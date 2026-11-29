"""Exact finite-horizon double-integrator benchmark for the PG asymptotic.

Plant: dc/dt=z, dz/dt=w, hidden initial additive offset theta, E theta=0,
E theta^2=1; rho=b=1. This benchmark has no dilution, model noise or bounds.
The LQ solution for a known offset with n equal held moves is computed by
analytical integration and rational Gaussian elimination, without fitting.
"""

from fractions import Fraction as F
from math import comb
import csv
import sys


def integral_hinges(left, right, end):
    """Integral of (t-left)_+² (t-right)_+², exactly."""
    start = max(left, right)
    width = end - start
    return sum(
        F(comb(2, i) * comb(2, j), i + j + 1)
        * (start - left) ** (2 - i) * (start - right) ** (2 - j)
        * width ** (i + j + 1)
        for i in range(3) for j in range(3)
    )


def solve_positive(matrix, vector):
    aug = [row[:] + [rhs] for row, rhs in zip(matrix, vector)]
    n = len(aug)
    for col in range(n):
        pivot = aug[col][col]
        assert pivot > 0
        for row in range(col + 1, n):
            factor = aug[row][col] / pivot
            for j in range(col, n + 1):
                aug[row][j] -= factor * aug[col][j]
    answer = [F(0)] * n
    for col in reversed(range(n)):
        answer[col] = (aug[col][-1] - sum(aug[col][j] * answer[j]
                                          for j in range(col + 1, n))) / aug[col][col]
    return answer


def gain(end, n):
    step = end / n
    nodes = [j * step for j in range(n + 1)]
    vector = [((end - nodes[j])**3 - (end - nodes[j+1])**3) / 6 for j in range(n)]
    matrix = []
    for i in range(n):
        row = []
        for j in range(n):
            gram = sum((-1)**(a+b) * integral_hinges(nodes[i+a], nodes[j+b], end)
                       for a in (0, 1) for b in (0, 1)) / 4
            row.append(gram + (step if i == j else 0))
        matrix.append(row)
    weights = solve_positive(matrix, vector)
    return sum(x * y for x, y in zip(vector, weights))


def mesh_fraction(n):
    return 1 - F(5, 9*n**2) + F(1, 9*n**4)


def benchmark(writer):
    writer.writerow(["H", "moves", "assay_delay_over_H", "gain_exact_decimal",
                     "leading_coefficient_exact", "actual_gain_over_leading",
                     "coercivity_bound_min_ratio"])
    for horizon in map(F, ("1", "1/2", "1/4", "1/8")):
        for n in (1, 2, 4, 8):
            for delay in map(F, ("0", "1/4", "1/2")):
                available = horizon * (1 - delay)
                exact = gain(available, n)
                coefficient = F(1, 20) * mesh_fraction(n) * (1 - delay)**5
                ratio = exact / (horizon**5 * coefficient)
                # ||K|| <= available²/2 for the convolution K with kernel t.
                lower = 1 / (1 + available**4 / 4)
                assert lower <= ratio <= 1
                writer.writerow([str(horizon), n, str(delay), format(float(exact), ".15g"),
                                 str(coefficient), format(float(ratio), ".15g"), str(lower)])


if __name__ == "__main__":
    benchmark(csv.writer(sys.stdout))
