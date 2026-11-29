"""Finite checks for the adversarial review. No external Python dependency.

Run: python verify_exact.py > verification_exact.json
The first model is a hidden two-state controlled Markov chain observed twice.
The second demonstrates the cost of identifying a hidden bit.
Fractions are exact; decimal displays of intervals are for readability only.
"""

from collections import defaultdict
from fractions import Fraction as F
from itertools import product
import json


BITS = (0, 1)


def mass(bit, probability_one):
    return probability_one if bit else 1 - probability_one


def initial(theta, x):
    return mass(x, F(1 + 2 * theta, 4))


def transition(theta, x, action, next_x):
    return mass(next_x, F(1 + 2 * x + theta + 2 * action, 7))


def observation(x, signal, accuracy):
    return accuracy if signal == x else 1 - accuracy


def cost(theta, t, x, action):
    if t == 0:
        return F((action - x) ** 2, 2) + F(action, 5)
    target = x if theta == 0 else 1 - x
    return F((action - target) ** 2) + F(x, 3)


def oracle(theta):
    q = {}
    value = {}
    for t in (1, 0):
        for x in BITS:
            for action in BITS:
                q[t, x, action] = cost(theta, t, x, action)
                if t == 0:
                    q[t, x, action] += sum(
                        transition(theta, x, action, next_x) * value[1, next_x]
                        for next_x in BITS
                    )
            value[t, x] = min(q[t, x, action] for action in BITS)
    return value, {key: val - value[key[:2]] for key, val in q.items()}


def evaluate(row0, row1):
    # row0 indexes y0; row1 indexes (y0, y1). Earlier action is known from row0.
    # Keep each world's history mass and unnormalized advantages for both actions.
    histories = defaultdict(lambda: {theta: [F(0), [F(0), F(0)]] for theta in BITS})
    regret = F(0)
    for theta in BITS:
        value, advantage = oracle(theta)
        comparator = sum(initial(theta, x) * value[0, x] for x in BITS)
        running = F(0)
        for x, y in product(BITS, repeat=2):
            prob = initial(theta, x) * observation(x, y, F(2, 3))
            a = row0[y]
            running += prob * cost(theta, 0, x, a)
            history0 = histories[(y,)][theta]
            history0[0] += prob
            for alt in BITS:
                history0[1][alt] += prob * advantage[0, x, alt]
            for next_x, next_y in product(BITS, repeat=2):
                joint = prob * transition(theta, x, a, next_x)
                joint *= observation(next_x, next_y, F(4, 5) if a else F(1, 2))
                b = row1[2 * y + next_y]
                running += joint * cost(theta, 1, next_x, b)
                history1 = histories[(y, a, next_y)][theta]
                history1[0] += joint
                for alt in BITS:
                    history1[1][alt] += joint * advantage[1, next_x, alt]
        regret += (running - comparator) / 2
    bellman_sum = envelope = overlap = F(0)
    for h, worlds in histories.items():
        probabilities = [worlds[i][0] for i in BITS]
        advantages = [worlds[i][1] for i in BITS]
        implemented = row0[h[0]] if len(h) == 1 else row1[2 * h[0] + h[2]]
        bellman_sum += sum(row[implemented] for row in advantages) / 2
        envelope += min(sum(row[a] for row in advantages) for a in BITS) / 2
        if min(probabilities) > 0:
            incompatible = min(
                sum(advantages[i][a] / probabilities[i] for i in BITS) for a in BITS
            )
            overlap += min(probabilities) * incompatible / 2
    assert regret == bellman_sum
    assert regret >= envelope >= overlap >= 0
    return regret, envelope, overlap


def markov_exhaustive():
    records = [
        evaluate(row0, row1)
        for row0 in product(BITS, repeat=2)
        for row1 in product(BITS, repeat=4)
    ]
    optimum = min(r[0] for r in records)
    return {
        "behaviorally_distinct_pure_plans": len(records),
        "min_partial_oracle_regret": str(optimum),
        "min_policy_dependent_envelope": str(min(r[1] for r in records)),
        "min_overlap_bound": str(min(r[2] for r in records)),
        "strict_regret_over_envelope": sum(r[0] > r[1] for r in records),
        "strict_envelope_over_overlap": sum(r[1] > r[2] for r in records),
        "plans_with_min_regret": sum(r[0] == optimum for r in records),
    }


def probe_exhaustive():
    c = F(2, 5)
    actions = (-1, 0, 1)
    records = []
    for probe in BITS:
        for minus, blank, plus in product(actions, repeat=3):
            u0, u1 = (minus, plus) if probe else (blank, blank)
            expected = probe * c + F((u0 + 1) ** 2 + (u1 - 1) ** 2, 2)
            records.append((expected, 1 - probe))
    optimum = min(r[0] for r in records)
    assert optimum == c
    assert all(envelope == 0 for actual, envelope in records if actual == optimum)
    return {
        "plans_including_off_path_assignments": len(records),
        "optimal_regret": str(optimum),
        "envelope_at_every_optimum": "0",
        "passive_regret_at_its_optimum": "1",
        "zero_oracle_cost": True,
    }


def exp_bounds(positive, terms=100):
    # Positive Taylor terms. Subsequent term ratios are bounded by x/(N+2).
    term = F(1)
    lower = term
    for k in range(1, terms + 1):
        term *= positive / k
        lower += term
    geometric_ratio = positive / (terms + 2)
    assert geometric_ratio < 1
    upper = lower + term * positive / (terms + 1) / (1 - geometric_ratio)
    return lower, upper


def curvature_interval(t):
    el, eu = exp_bounds(F(63, 2) / t)
    fac_low, fac_high = 1 / eu, 1 / el
    first = 4 - 4 * t - t * t
    coef = 64 * (256 - 4 * t - t * t)
    endpoints = [first + coef * factor for factor in (fac_low, fac_high)]
    return min(endpoints), max(endpoints)


def curvature_test():
    result = []
    for t, sign in zip(map(F, ("1/2", "2", "8", "16")), (1, -1, 1, -1)):
        lower, upper = curvature_interval(t)
        assert lower > 0 if sign > 0 else upper < 0
        result.append({"information": str(t), "certified_sign": sign,
                       "approximate_scaled_curvature": float((lower + upper) / 2)})
    return result


def channels():
    rows = []
    for t in (F(0), F(1, 4), F(1, 2), F(3, 4), F(1)):
        experiments = [
            ("erasure", (t, 1 - t, F(0)), (F(0), 1 - t, t)),
            ("bit_flip", ((1 + t) / 2, (1 - t) / 2), ((1 - t) / 2, (1 + t) / 2)),
        ]
        for label, p, q in experiments:
            tv = sum(abs(x - y) for x, y in zip(p, q)) / 2
            tri = sum((x - y) ** 2 / (x + y) for x, y in zip(p, q) if x + y)
            mse = sum(2 * x * y / (x + y) for x, y in zip(p, q) if x + y)
            assert tv == t and mse == 1 - tri / 2
            assert mse == (1 - t if label == "erasure" else 1 - t * t)
            rows.append({"experiment": label, "TV": str(tv), "MSE": str(mse)})
    return rows


if __name__ == "__main__":
    print(json.dumps({"hidden_markov": markov_exhaustive(), "probing": probe_exhaustive(),
                      "multi_action_example": curvature_test(), "TV_examples": channels()},
                     indent=2))
