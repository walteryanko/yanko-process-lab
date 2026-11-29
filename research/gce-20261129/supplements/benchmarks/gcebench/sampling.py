"""Paired validation with common exogenous uniforms, independent of policy choice."""
import numpy as np
from scipy.stats import norm, t as student
from .decision import update


def compile_tree(game, policy):
    s = game.s
    # Extra null-probability initial outcomes obtain arbitrary posteriors for indexing.
    init = [update(s.prior, s.extra, y)[1] for y in (-1, 1)]
    nodes = list(dict.fromkeys(init))
    first = np.array([nodes.index(p) for p in init])
    stages = []
    for stage in range(s.horizon):
        means = []
        drives = []
        probes = []
        qualities = []
        children = []
        nxt = {}
        for p in nodes:
            u, d = game.choose(policy, s.horizon - stage, p)
            quality = s.accuracy(u, d)
            means.append(float(2 * p - 1))
            drives.append(u)
            probes.append(d)
            qualities.append(float(quality))
            if stage + 1 < s.horizon:
                four = []
                for y in (-1, 1):
                    for a in (-1, 1):
                        w, b = update(p, quality, y)
                        va, b = update(b, s.extra, a)
                        # The simulated path cannot hit a null branch; a valid index is convenient.
                        destination = b if w and va else nodes[0]
                        if destination not in nxt:
                            nxt[destination] = len(nxt)
                        four.append(nxt[destination])
                children.append(four)
        stages.append(tuple(map(np.asarray, [means, drives, probes, qualities, children])))
        nodes = list(nxt.keys())
    return first, stages


def simulate(game, policy, draws):
    prior_u, controlled_u, extra_u = draws
    theta = np.where(prior_u < float(game.s.prior), 1, -1)
    aux = np.where(extra_u < float(game.s.extra), theta[:, None], -theta[:, None])
    first, stages = compile_tree(game, policy)
    node = first[(aux[:, 0] > 0).astype(int)]
    loss = np.zeros(len(theta))
    est_mse = np.zeros(len(theta))
    for k, (means, drives, probes, qualities, children) in enumerate(stages):
        loss += (drives[node] - theta) ** 2 + float(game.s.price) * probes[node]
        est_mse += (means[node] - theta) ** 2
        if k + 1 < game.s.horizon:
            y = np.where(controlled_u[:, k] < qualities[node], theta, -theta)
            branches = 2 * (y > 0).astype(int) + (aux[:, k+1] > 0)
            node = children[node, branches]
    return np.stack([loss, est_mse / game.s.horizon], axis=1)


def mean_interval(values):
    n = len(values)
    point = values.mean()
    margin = student.ppf(.975, n - 1) * values.std(ddof=1) / np.sqrt(n)
    return point, point-margin, point+margin


def wilson(events):
    n = len(events)
    p = events.mean()
    z = norm.ppf(.975)
    denom = 1 + z*z/n
    ctr = (p + z*z/(2*n))/denom
    m = z/denom * np.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return p, 0. if p == 0 else max(0., ctr-m), 1. if p == 1 else min(1., ctr+m)
