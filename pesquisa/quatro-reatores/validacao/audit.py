"""Auditoria independente das matrizes de resultados. Execute: python validacao/audit.py"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DRAWS = 20000
LOSS = ["est", "ctrl"]
ID = ["scenario", "seed"]
BOOT_SEED = 47816


def paired_data(frame, candidates):
    """Reject unbalanced comparisons, duplicate episodes and missing objective values."""
    subset = frame[frame.candidate.isin(candidates)].copy()
    if subset.duplicated(ID + ["candidate"]).any():
        raise ValueError("Duplicate scenario/seed/candidate")
    matrix = subset.pivot(index=ID, columns="candidate", values=LOSS)
    expected = [(metric, candidate) for metric in LOSS for candidate in candidates]
    matrix = matrix.loc[:, expected]
    if not np.isfinite(matrix.to_numpy()).all() or (matrix.to_numpy() < -1e-10).any():
        raise ValueError("Missing or invalid objective / incomplete factorial")
    return matrix


def reduce_relative(before, after):
    return np.divide(before-after, before, out=np.full(np.shape(before), np.nan), where=before>1e-14) * 100


def seed_blocks(matrix, rng, draws, independent_scenarios=False):
    """Fixed scenarios. Preserve dependence when the same seed is used across scenarios."""
    scenarios = matrix.index.unique("scenario")
    seed_sets = [set(matrix.xs(s).index) for s in scenarios]
    groups = []
    if not independent_scenarios and all(seed_sets[0] == ids for ids in seed_sets):
        common = sorted(seed_sets[0])
        array = np.stack([matrix.xs(s).loc[common].to_numpy() for s in scenarios])
        weights = rng.multinomial(len(common), np.ones(len(common)) / len(common), size=draws)
        groups.append(weights @ array.mean(0) / len(common))
        unit = f"{len(common)} sementes em bloco; {len(scenarios)} cenários fixos"
    elif independent_scenarios or sum(map(len, seed_sets)) == len(set.union(*seed_sets)):
        for scenario in scenarios:
            array = matrix.xs(scenario).to_numpy()
            n = len(array)
            count = rng.multinomial(n, np.ones(n)/n, size=draws)
            groups.append(count @ array / n)
        unit = f"{len(scenarios)} cenários fixos; reamostragem estratificada de sementes"
    else:
        raise ValueError("Partially overlapping scenario seeds; inspect protocol before bootstrapping")
    return np.mean(groups, axis=0), unit


def scenario_means(matrix):
    return matrix.groupby("scenario").mean().mean()


def frontier(metrics):
    """Weak dominance, with at least one strictly improved metric. Floating-point guard."""
    values = metrics.to_numpy()
    tolerance = np.maximum(1e-14, np.maximum(np.abs(values).max(0), 1e-9) * 1e-10)
    results = []
    for i in range(len(values)):
        leq = np.all(values <= values[i] + tolerance, axis=1)
        lt = np.any(values < values[i] - tolerance, axis=1)
        results.append(not np.any(leq & lt))
    return results


def audit_one(case, frame, cfg):
    case_seed = int(cfg.get("boot_seed", BOOT_SEED))
    baseline, finalist = cfg["baseline"], cfg["winner"]
    candidates = frame.candidate.unique().tolist()
    matrix = paired_data(frame, candidates)
    means = scenario_means(matrix).unstack(0)[LOSS]
    means["pareto"] = frontier(means[LOSS])
    # Scenarios given equal weight in main score; report a separate per-scenario safeguard.
    case_ratios = matrix.groupby("scenario").mean()
    for metric in LOSS:
        ratios = case_ratios[metric].div(case_ratios[(metric,baseline)],axis=0)
        means["worst_scenario_ratio_"+metric] = ratios.max()
    means["worst_scenario_both"] = means[["worst_scenario_ratio_est","worst_scenario_ratio_ctrl"]].max(axis=1)
    means["case"] = case
    means.index.name = "candidate"
    main = paired_data(frame, [baseline, finalist] if baseline != finalist else [baseline])
    before_cols = [(key, baseline) for key in LOSS]
    after_cols = [(key, finalist) for key in LOSS]
    before = main.loc[:,before_cols].to_numpy()
    after = main.loc[:,after_cols].to_numpy()
    wins = after < before-1e-12*np.maximum(1e-8, before)
    scen = []
    for scenario, sub in main.groupby(level="scenario"):
        a = sub.loc[:,before_cols].to_numpy()
        b = sub.loc[:,after_cols].to_numpy()
        strict = b < a-1e-12*np.maximum(1e-8, a)
        gains = reduce_relative(a.mean(0), b.mean(0))
        scen.append(dict(case=case, scenario=scenario, episodes=len(sub), win_both=int(strict.all(1).sum()),
                         gain_est_pct=gains[0],gain_ctrl_pct=gains[1],positive_both=bool(np.all(gains>1e-9))))
    rng = np.random.default_rng(case_seed)
    boot,unit = seed_blocks(main, rng, DRAWS, cfg.get('independent_scenarios',False))
    bbase = boot[:,main.columns.get_indexer(before_cols)]
    bfinal = boot[:,main.columns.get_indexer(after_cols)]
    gains = reduce_relative(bbase, bfinal)
    estim = means.loc[baseline,LOSS].to_numpy(dtype=float)
    final = means.loc[finalist,LOSS].to_numpy(dtype=float)
    gains_pt = reduce_relative(estim, final)
    overall = dict(case=case,baseline=baseline,finalist=finalist,episodes=len(main),paired_wins=int(wins.all(1).sum()),
                   scenarios=len(scen),scenario_wins=sum(x["positive_both"] for x in scen),boot_unit=unit,
                   candidates=len(candidates),winner_pareto=bool(means.loc[finalist,"pareto"]))
    for m,key in enumerate(LOSS):
        overall.update({f"{key}_base":estim[m],f"{key}_final":final[m],f"gain_{key}_pct":gains_pt[m],
                        f"gain_{key}_lo95":float(np.nanquantile(gains[:,m], .025)),
                        f"gain_{key}_hi95":float(np.nanquantile(gains[:,m], .975))})
    # One-sided 97.5% marginal lower bounds above are also Bonferroni bounds
    # at simultaneous 95% for the pair of gains within this case, asymptotically.
    interactions=[]
    roles=cfg.get("factorial")
    if roles:
        keys = [roles[k] for k in ["E0C0","E1C0","E0C1","E1C1"]]
        fm = paired_data(frame,list(dict.fromkeys(keys)))
        fboot,_ = seed_blocks(fm,np.random.default_rng(case_seed+1),DRAWS,cfg.get('independent_scenarios',False))
        summary = scenario_means(fm)
        for m in LOSS:
            locs = [(m,k) for k in keys]
            a,b,c,d = summary.loc[locs].to_numpy()
            vectors = fboot[:,fm.columns.get_indexer(locs)]
            diff = vectors[:,3]-vectors[:,1]-vectors[:,2]+vectors[:,0]
            norm = np.divide(diff*100,vectors[:,0],out=np.full_like(diff,np.nan),where=vectors[:,0]>1e-14)
            interactions.append(dict(case=case,metric=m,baseline=a,E_only=b,C_only=c,both=d,
                                     delta=d-b-c+a,delta_pct_base=(d-b-c+a)/a*100 if a>1e-14 else np.nan,
                                     pct_lo95=float(np.nanquantile(norm,.025)),pct_hi95=float(np.nanquantile(norm,.975))))
    return overall,scen,means.reset_index().to_dict("records"),interactions


def run(config="config.json",prefix=""):
    configs = json.loads((HERE/config).read_text())
    totals, scenarios, fronts, interactions = [], [], [], []
    for case,cfg in configs.items():
        path = ROOT / cfg["csv"]
        raw = pd.read_csv(path, sep=cfg.get("separator",","))
        frame = raw.rename(columns=cfg["rename"])
        frame = frame.loc[frame.split.isin(cfg["splits"])].copy()
        if "constant_scenario" in cfg:
            frame["scenario"] = cfg["constant_scenario"]
        if "candidate_from" in cfg:
            frame["candidate"] = frame[cfg["candidate_from"]].astype(str).agg(cfg.get("join","|").join,axis=1)
        if "candidate_values" in cfg:
            frame = frame[frame.candidate.isin(cfg["candidate_values"])]
        out,sc,fr,it = audit_one(case,frame,cfg)
        totals.append(out)
        scenarios.extend(sc)
        fronts.extend(fr)
        interactions.extend(it)
    for rows,name in [(totals,"holdout_summary"),(scenarios,"per_scenario"),(fronts,"pareto"),(interactions,"factorial")]:
        pd.DataFrame(rows).to_csv(HERE / (prefix+name+".csv"),index=False)

if __name__ == "__main__":
    run()
    run("config_stress.json","stress_")
