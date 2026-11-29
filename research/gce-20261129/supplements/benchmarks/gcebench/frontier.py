"""Pareto dynamic programming, all deterministic policies, exact arithmetic."""
from fractions import Fraction as F
from .decision import ACTIONS, mse_u


def nondominated(points):
    # Sorted first coordinate is nondecreasing. Preserve only nondominated points.
    ordered = sorted(set(points))
    kept = []
    for point in ordered:
        if any(all(a <= b for a, b in zip(old[1:], point[1:])) for old in kept):
            continue
        kept.append(point)
    return kept


def pareto_three(game):
    cache = {}
    def attainable(remaining, p):
        key = (remaining, p)
        if key in cache:
            return cache[key]
        points = set()
        for u, d in ACTIONS:
            current = [(mse_u(p, u) + game.s.price * d, 4 * p * (1 - p), F(u * u))]
            if remaining > 1:
                for weight, posterior in game.next_beliefs(p, game.s.accuracy(u, d)):
                    continuations = attainable(remaining - 1, posterior)
                    combinations = (tuple(x + weight * y for x, y in zip(a, b))
                                    for a in current for b in continuations)
                    current = nondominated(combinations)
            points.update(current)
        cache[key] = nondominated(points)
        return cache[key]
    # The selected frontier design has no initial extra signal.
    return attainable(game.s.horizon, game.s.prior)


def convex_lower_envelope(points):
    # x is estimation MSE, y is total control + sensing cost.
    ordered = sorted(set((row[1], row[0]) for row in points))
    clean = []
    for x, y in ordered:
        if clean and clean[-1][0] == x:
            continue
        if clean and clean[-1][1] <= y:
            continue
        clean.append((x, y))
    lower = []
    for c in clean:
        while len(lower) >= 2:
            a, b = lower[-2:]
            cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if cross > 0:
                break
            lower.pop()
        lower.append(c)
    return set(clean), set(lower)
