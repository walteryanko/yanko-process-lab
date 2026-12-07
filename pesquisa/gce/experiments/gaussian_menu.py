"""Exact Gaussian binary-experiment Bayes risk for a fixed finite action menu."""
import math
import numpy as np
from scipy.special import ndtr


def lower_menu(costs):
    """Intervals in posterior probability and minimizing action on each."""
    c0, c1 = np.asarray(costs, dtype=float)
    slopes = c1 - c0
    breaks = {0., 1.}
    for i, _ in enumerate(c0):
        for j in range(i):
            den = slopes[i] - slopes[j]
            if den != 0:
                v = (c0[j] - c0[i]) / den
                if 0 < v < 1:
                    breaks.add(float(v))
    ends = sorted(breaks)
    parts = []
    for lo, hi in zip(ends, ends[1:]):
        k = int(np.argmin(c0 + (lo + hi) * .5 * slopes))
        if parts and parts[-1][2] == k:
            parts[-1] = (parts[-1][0], hi, k)
        else:
            parts.append((lo, hi, k))
    return parts


def log_odds(p):
    if p == 0:
        return -np.inf
    if p == 1:
        return np.inf
    return math.log(p / (1 - p))


def conditional_choices(costs, p, separation, map_policy=False):
    """Returns P(action | true world) for each world, without sampling."""
    c = np.asarray(costs)
    if not (0 < p < 1 and separation >= 0):
        raise ValueError("interior prior and nonnegative standardized separation required")
    probs = np.zeros_like(c, dtype=float)
    if separation <= 1e-12:
        k = c[int(p > .5)].argmin() if map_policy else ((1-p)*c[0]+p*c[1]).argmin()
        probs[:, k] = 1
        return probs
    if map_policy:
        parts = [(0., .5, c[0].argmin()), (.5, 1., c[1].argmin())]
    else:
        parts = lower_menu(c)
    offsets = log_odds(p) + np.array([-.5, .5])*separation**2
    for low, high, action in parts:
        zlo = (log_odds(low) - offsets) / separation
        zhi = (log_odds(high) - offsets) / separation
        # Right-tail interval via survival functions for numerical stability.
        probs[:, action] += np.where(zlo > 0, ndtr(-zlo)-ndtr(-zhi), ndtr(zhi)-ndtr(zlo))
    if not np.allclose(probs.sum(axis=1), 1, rtol=0, atol=2e-13):
        raise ArithmeticError("probability mass lost")
    return probs


def risk(costs, p, separation, map_policy=False):
    probs = conditional_choices(costs, p, separation, map_policy)
    return float(np.sum(np.array([[1-p],[p]]) * np.asarray(costs) * probs))
