"""Exact finite-action Bayes decisions for two equally likely Gaussian mean shifts."""
import numpy as np
from scipy.integrate import quad
from scipy.special import logit, ndtr


def overlap(distance):
    return 2 * ndtr(-distance / 2)


def posterior_variance_factor(distance):
    """E[p(1-p)], using the standardized midpoint observation for stability."""
    def integrand(z):
        e = np.exp(-abs(distance * z / 2))
        sech = 2 * e / (1 + e * e)
        return np.exp(-z * z / 2) * sech / np.sqrt(2 * np.pi)

    integral = quad(integrand, 0, 12, epsabs=3e-14)[0] * 2
    return np.exp(-distance * distance / 8) * integral / 4


def envelope(cost):
    """Positive-length intervals of posterior p=P(world 1) with a common minimizer."""
    lo_cost, hi_cost = cost.T
    slopes = hi_cost - lo_cost
    cells = []
    for j in range(len(cost)):
        lower, upper = 0.0, 1.0
        duplicate = False
        for k in range(len(cost)):
            offset = lo_cost[j] - lo_cost[k]
            slope = slopes[j] - slopes[k]
            if slope > 0:
                upper = min(upper, -offset / slope)
            elif slope < 0:
                lower = max(lower, -offset / slope)
            elif offset > 0 or (offset == 0 and k < j):
                duplicate = True
                break
        if not duplicate and lower < upper:
            cells.append((j, lower, upper))
    return cells


def probability_gap(a, b):
    """P(a < Z < b), with accurate far-right tails."""
    if a > 0:
        return ndtr(-a) - ndtr(-b)
    return ndtr(b) - ndtr(a)


def bayes_probabilities(cost, distance, cells=None):
    """P(action j | world w); column w=0/1, risk = 0.5 * sum(prob * cost)."""
    prob = np.zeros(cost.shape)
    if distance <= 1e-11:
        prob[np.argmin(cost.mean(axis=1)), :] = 1
        return prob
    if cells is None:
        cells = envelope(cost)
    mean = np.array([-1, 1]) * distance * distance / 2
    for j, lower, upper in cells:
        a = (logit(lower) - mean) / distance
        b = (logit(upper) - mean) / distance
        prob[j] = [probability_gap(a[w], b[w]) for w in range(2)]
    if not np.allclose(prob.sum(axis=0), 1.0, rtol=0, atol=2e-9):
        raise ArithmeticError(f"posterior partition does not sum to 1: {prob.sum(axis=0)}")
    return prob


def map_probabilities(cost, distance):
    opt = np.argmin(cost, axis=0)
    wrong = overlap(distance) / 2
    prob = np.zeros_like(cost)
    # At d=0 both worlds tie in MAP, so use uniform tie breaking.
    for w in range(2):
        prob[opt[w], w] += 1 - wrong
        prob[opt[1 - w], w] += wrong
    return prob
