"""Replay de seletores com igual número de células. Execute: python metodo/busca.py"""
from __future__ import annotations

import csv
import itertools
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def choose_count(n, k):
    if not 0 <= k <= n:
        return 0
    return math.comb(n, k)


def analyze(train, holdout, baseline):
    """Inputs: dict (estimator,controller) -> (mean estimation, mean control)."""
    keys = set(train)
    estimators = sorted({key[0] for key in keys})
    controllers = sorted({key[1] for key in keys})
    assert set(itertools.product(estimators, controllers)) == keys == set(holdout)
    assert min(len(estimators), len(controllers)) >= 2
    B = len(estimators) + len(controllers) - 1
    N = len(keys)

    def normalized(data):
        den = data[baseline]
        assert all(math.isfinite(v) and v > 0 for v in den)
        return {k: tuple(v / den[i] for i, v in enumerate(loss)) for k, loss in data.items()}

    dev = normalized(train)
    test = normalized(holdout)

    def rank(k):
        return max(dev[k]), statistics.mean(dev[k]), k

    def first_e():
        row = min(((e, baseline[1]) for e in estimators), key=rank)[0]
        return min(((row, c) for c in controllers), key=rank)

    def first_c():
        col = min(((baseline[0], c) for c in controllers), key=rank)[1]
        return min(((e, col) for e in estimators), key=rank)

    ordered = sorted(keys, key=rank)
    order = {k: i for i, k in enumerate(ordered)}
    probabilities = {}
    denominator = choose_count(N - 1, B - 1)
    for i, k in enumerate(ordered):
        n_worse_free = N - i - 1 - int(order[baseline] > i)
        if k == baseline:
            probabilities[k] = choose_count(n_worse_free, B - 1) / denominator
        elif i < order[baseline]:
            probabilities[k] = choose_count(n_worse_free, B - 2) / denominator
        else:
            probabilities[k] = 0
    assert math.isclose(sum(probabilities.values()), 1, abs_tol=1e-12)

    policies = [
        ("estimador_primeiro", B, {first_e(): 1}),
        ("controlador_primeiro", B, {first_c(): 1}),
        ("uniforme_exato", B, probabilities),
        ("grade_completa", N, {ordered[0]: 1}),
    ]
    results = []
    detail = []
    for name, budget, choices in policies:
        re = sum(p * test[k][0] for k, p in choices.items())
        rc = sum(p * test[k][1] for k, p in choices.items())
        risk = sum(p * max(test[k]) for k, p in choices.items())
        success = sum(p for k, p in choices.items() if max(test[k]) < 1)
        train_risk = sum(p * max(dev[k]) for k, p in choices.items())
        results.append(dict(policy=name, B_pairs=budget, N_pairs=N, E_dev_S=train_risk,
                            E_test_S=risk, E_test_R_est=re, E_test_R_control=rc,
                            prob_test_dual_gain=success))
        for k, p in choices.items():
            if p:
                detail.append(dict(policy=name, estimator=k[0], controller=k[1], p=p,
                                   dev_S=max(dev[k]), test_S=max(test[k]),
                                   test_R_est=test[k][0], test_R_control=test[k][1]))
    return results, detail


def mean_cells(files, config, which):
    spec = config[which]
    headers = config["columns"] | spec.get("columns", {})
    records = defaultdict(dict)
    for file in files:
        with file.open() as stream:
            for row in csv.DictReader(stream):
                if not all(row[k] in v for k, v in spec.get("filters", {}).items()):
                    continue
                e, c = row[headers["e"]], row[headers["c"]]
                if e not in config["estimators"] or c not in config["controllers"]:
                    continue
                episode = tuple(row[k] for k in spec.get("episode", config["episode"]))
                cell = records[e, c]
                if episode in cell:
                    raise ValueError(f"duplicate {file} {e} {c} {episode}")
                vals = float(row[headers["rmse"]]), float(row[headers["control"]])
                assert all(math.isfinite(v) and v >= 0 for v in vals), (file, e, c, vals)
                cell[episode] = vals
    baseline = tuple(config["base"])
    if baseline not in records:
        raise ValueError(f"missing baseline in {which}")
    episodes = set(records[baseline])
    assert episodes and all(set(values) == episodes for values in records.values())
    assert len(records) == len(config["estimators"]) * len(config["controllers"])
    means = {k: tuple(statistics.mean(r[i] for r in values.values()) for i in range(2))
             for k, values in records.items()}
    return means, episodes


def write_csv(name, rows):
    with (HERE / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    configs = json.loads((HERE / "grades.json").read_text())
    all_results, all_details, matrix = [], [], []
    for case, config in configs.items():
        def data(which):
            spec = config[which]
            files = [HERE.parent / fil for fil in spec["files"]]
            return mean_cells(files, config, which)
        train, train_ids = data("development")
        holdout, holdout_ids = data("holdout")
        assert not train_ids.intersection(holdout_ids), (case, "overlap of episode IDs")
        base = tuple(config["base"])
        res, det = analyze(train, holdout, base)
        for e, c in sorted(train):
            k = (e, c)
            matrix.append(dict(reactor=case, estimator=e, controller=c,
                               R_E_dev=train[k][0]/train[base][0], R_C_dev=train[k][1]/train[base][1],
                               R_E_test=holdout[k][0]/holdout[base][0], R_C_test=holdout[k][1]/holdout[base][1],
                               n_dev=len(train_ids), n_test=len(holdout_ids), is_baseline=(k == base)))
        for r in res:
            r.update(n_dev_episodes_per_pair=len(train_ids), n_test_episodes_per_pair=len(holdout_ids))
        all_results.extend(dict(reactor=case, **r) for r in res)
        all_details.extend(dict(reactor=case, **r) for r in det)
    write_csv("resultados_busca.csv", all_results)
    write_csv("probabilidades_selecao.csv", all_details)
    write_csv("grade_inicial_harmonizada.csv", matrix)


if __name__ == "__main__":
    main()
