"""Finite controlled binary experiment, exact rational filtering and optimization."""
from collections import defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction as F
from functools import lru_cache
from math import log2

HALF = F(1, 2)
ACTIONS = ((0, 0), (-1, 0), (1, 0), (0, 1), (-1, 1), (1, 1))
POLICIES = ("optimal", "myopic", "map", "fixed_probe")


@dataclass(frozen=True)
class Design:
    name: str
    split: str
    horizon: int
    prior: F
    idle: F
    drive: F
    probe: F
    price: F
    extra: F

    @classmethod
    def from_row(cls, row):
        return cls(row[0], row[1], row[2], *(F(value) for value in row[3:]))

    def observation_design(self, upgraded):
        return self if upgraded else replace(self, extra=HALF)

    def accuracy(self, u, d):
        if d:
            return self.probe
        return self.drive if u else self.idle


@lru_cache(maxsize=131072)
def update(p, q, sign):
    """Predictive measurement mass and posterior. Posterior is arbitrary on null atoms."""
    plus = q if sign == 1 else 1 - q
    minus = 1 - plus
    weight = p * plus + (1 - p) * minus
    return (weight, p * plus / weight if weight else p)


def reading(p, q):
    if q == HALF:
        return ((F(1), p),)
    return tuple((w, b) for y in (-1, 1) for w, b in [update(p, q, y)] if w)


def mse_u(p, u):
    return p * (1 - u) ** 2 + (1 - p) * (-1 - u) ** 2


def envelope(p):
    return min(F(1), 4 * p, 4 * (1 - p))


def entropy(p):
    v = float(p)
    if v in (0., 1.):
        return 0.
    return -v * log2(v) - (1 - v) * log2(1 - v)


class BinaryExperiment:
    def __init__(self, design):
        self.s = design
        self.transitions = {}
        self.solutions = {}
        self.free_values = {}

    def next_beliefs(self, p, q):
        key = (p, q)
        if key not in self.transitions:
            weights = defaultdict(F)
            for w1, b1 in reading(p, q):
                for w2, b2 in reading(b1, self.s.extra):
                    weights[b2] += w1 * w2
            self.transitions[key] = tuple((w, b) for b, w in weights.items())
        return self.transitions[key]

    def optimal(self, remaining, p):
        key = (remaining, p)
        if key not in self.solutions:
            future = {}
            scored = []
            for u, d in ACTIONS:
                q = self.s.accuracy(u, d)
                if q not in future:
                    future[q] = (sum(w * self.optimal(remaining - 1, b)[0]
                                     for w, b in self.next_beliefs(p, q))
                                 if remaining > 1 else F(0))
                scored.append((mse_u(p, u) + self.s.price * d + future[q], (u, d)))
            # Stable action order resolves ties, preferring passive, then neutral actuation.
            self.solutions[key] = min(scored, key=lambda item: item[0])
        return self.solutions[key]

    def choose(self, policy, remaining, p):
        if policy == "optimal":
            return self.optimal(remaining, p)[1]
        if policy == "map":
            return (1 if p > HALF else -1, 0)
        u = min((0, -1, 1), key=lambda candidate: mse_u(p, candidate))
        if policy == "myopic":
            return (u, 0)
        if policy == "fixed_probe":
            # Do not purchase a signal after the final action.
            return (u, int(remaining > 1))
        if policy == "silent":
            return (0, 0)
        raise ValueError(policy)

    def free_bound(self, remaining, p):
        """Exact relaxed optimum using the most informative free signal after each action."""
        key = (remaining, p)
        if key not in self.free_values:
            result = envelope(p)
            if remaining > 1:
                best_q = max(self.s.idle, self.s.drive, self.s.probe)
                result += sum(w * self.free_bound(remaining - 1, b)
                              for w, b in self.next_beliefs(p, best_q))
            self.free_values[key] = result
        return self.free_values[key]

    def evaluate(self, policy):
        s = self.s
        prior_atoms = reading(s.prior, s.extra)
        occupancy = defaultdict(F)
        for w, p in prior_atoms:
            occupancy[(p, 0)] += w
        output = defaultdict(F)
        stage = []
        previous_entropy = entropy(s.prior)
        for t in range(s.horizon):
            subtotal = defaultdict(F)
            post_entropy = 0.
            next_occ = defaultdict(F)
            remaining = s.horizon - t
            for (p, previous), weight in occupancy.items():
                u, d = self.choose(policy, remaining, p)
                tracking = mse_u(p, u)
                act_env = envelope(p)
                absolute = p * abs(1 - u) + (1 - p) * abs(-1 - u)
                post_entropy += float(weight) * entropy(p)
                for name, val in (
                    ("j", tracking + s.price * d), ("ise", tracking),
                    ("iae", absolute), ("itae", t * absolute),
                    ("est_mse_sum", 4 * p * (1 - p)), ("drive_energy", u * u),
                    ("probe_count", d), ("probe_cost", s.price * d),
                    ("variation", abs(u - previous)), ("saturation", abs(u)),
                    ("overlap_bound", 2 * min(p, 1 - p)), ("bayes_envelope", act_env),
                    ("immediate_action_premium", tracking - act_env),
                    ("error_probability", min(p, 1-p))):
                    subtotal[name] += weight * val
                if remaining > 1:
                    for w, b in self.next_beliefs(p, s.accuracy(u, d)):
                        next_occ[(b, u)] += weight * w
            assert sum(occupancy.values()) == 1
            assert subtotal["j"] >= subtotal["bayes_envelope"] >= subtotal["overlap_bound"]
            assert subtotal["j"] == (subtotal["bayes_envelope"] +
                                     subtotal["immediate_action_premium"] +
                                     subtotal["probe_cost"])
            occupancy = next_occ
            for name, value in subtotal.items():
                output[name] += value
            stage.append(dict(t=t, **subtotal, posterior_entropy_bits=post_entropy,
                              acquired_bits=previous_entropy-post_entropy))
            previous_entropy = post_entropy
        output["inform_bits_pre_last_action"] = entropy(s.prior) - previous_entropy
        output["universal_floor"] = sum(w * self.free_bound(s.horizon, p)
                                        for w, p in prior_atoms)
        output["policy_optimum"] = sum(w * self.optimal(s.horizon, p)[0]
                                        for w, p in prior_atoms)
        assert output["j"] >= output["policy_optimum"] >= output["universal_floor"]
        if policy == "optimal":
            assert output["j"] == output["policy_optimum"]
        return dict(output), stage
