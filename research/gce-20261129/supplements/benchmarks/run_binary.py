#!/usr/bin/env python3
"""Rebuild all binary decision experiments. All paths resolve from this file."""
import argparse
import csv
from dataclasses import replace
from fractions import Fraction as F
import json
from pathlib import Path
import platform
import sys
import time
import numpy as np
import scipy
from gcebench.decision import BinaryExperiment, Design, HALF, POLICIES
from gcebench.frontier import convex_lower_envelope, pareto_three
from gcebench.sampling import simulate, mean_interval, wilson

ROOT = Path(__file__).resolve().parent
R = ROOT / "results"


def write_csv(name, records):
    with (R / name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="Skip supplementary Monte Carlo")
    args = parser.parse_args()
    R.mkdir(exist_ok=True)
    cfg = json.loads((ROOT / "scenarios.json").read_text())
    design = [Design.from_row(row) for row in cfg["scenarios"]]
    totals, stages, exact, gaps, comparisons, runtimes, front, trees = ([] for _ in range(8))
    raw_episodes = {}
    for index, d in enumerate(design):
        games = {name: BinaryExperiment(d.observation_design(bool(tag)))
                 for name, tag in [("base", 0), ("upgraded", 1)]}
        values = {}
        for instrument, game in games.items():
            start = time.perf_counter()
            for policy in POLICIES:
                m, stage = game.evaluate(policy)
                meta = dict(design=d.name, split=d.split, instrument=instrument,
                            policy=policy, horizon=d.horizon)
                td = {key: float(val) for key, val in m.items()}
                cost = td["j"]
                mse = td["est_mse_sum"]/d.horizon
                td.update(est_rmse=np.sqrt(mse), est_mse=mse,
                          action_rmse=np.sqrt(td["ise"]/d.horizon),
                          fraction_saturated=td["saturation"]/d.horizon,
                          oracle_j=0, oracle_gap=cost,
                          algorithm_gap=cost-td["policy_optimum"])
                for t in stage:
                    stages.append(dict(**meta, **{k: float(v) if k != "t" else v
                                                  for k, v in t.items()}))
                totals.append(dict(**meta, **td))
                exact.append(dict(**meta, **{k:str(v) for k,v in m.items()
                                              if isinstance(v,F)}))
                values[(instrument,policy)] = (float(m["j"]), mse)
            runtimes.append(dict(design=d.name, instrument=instrument,
                                 machine_dependent_wall_s=time.perf_counter()-start,
                                 solved_beliefs=len(game.solutions)))
        J0, E0 = values["base","myopic"]
        Jb, Eb = values["base","optimal"]
        Ja, Ea = values["upgraded","optimal"]
        assert J0 >= Jb - 1e-12 and Jb >= Ja - 1e-12
        gaps.append(dict(design=d.name, split=d.split, naive_J=J0,
                         optimal_base_J=Jb, optimal_upgraded_J=Ja, oracle_J=0.,
                         removable_with_algorithm=J0-Jb,
                         removable_with_extra_channel=Jb-Ja,
                         residual_under_extra_channel=Ja,
                         base_est_rmse=np.sqrt(Eb), upgraded_est_rmse=np.sqrt(Ea)))
        if d.split == "validation" and not args.quick:
            n = cfg["definitions"]["episodes_per_validation_scenario"]
            seed = cfg["definitions"]["validation_seed"] + index
            rng = np.random.default_rng(seed)
            draws = (rng.random(n), rng.random((n,d.horizon)), rng.random((n,d.horizon)))
            simulations = {(instr,pol):simulate(games[instr],pol,draws)
                           for instr,pol in [("base","myopic"),("base","optimal"),
                                             ("upgraded","optimal")]}
            for (instr,pol), output in simulations.items():
                raw_episodes[d.name+"_"+instr+"_"+pol] = output
            for a,b in [(("base","myopic"),("base","optimal")),
                        (("base","optimal"),("upgraded","optimal"))]:
                delta = simulations[a] - simulations[b]
                joint = (delta[:,0] > 1e-12) & (delta[:,1] > 1e-12)
                joint_summary = wilson(joint)
                row = dict(design=d.name, before="_".join(a), after="_".join(b),
                           n=n, seed=seed, joint_improved=joint_summary[0],
                           joint_ci_low=joint_summary[1], joint_ci_high=joint_summary[2])
                for j, label in enumerate(("cost","est_mse")):
                    mean,lo,hi = mean_interval(delta[:,j])
                    row.update({label+"_exact_difference":values[a][j]-values[b][j],
                                label+"_mc_difference":mean, label+"_ci_low":lo,
                                label+"_ci_high":hi})
                comparisons.append(row)
        if d.name == cfg["definitions"]["pareto_design"][0]:
            h = cfg["definitions"]["pareto_design"][1]
            g = BinaryExperiment(replace(games["base"].s, horizon=h))
            pts = pareto_three(g)
            nondom2, vertices = convex_lower_envelope(pts)
            assert min(p[0] for p in pts) == g.optimal(h, g.s.prior)[0]
            for jj,ee,ww in pts:
                front.append(dict(design=d.name,horizon=h,cost=float(jj),
                                  time_averaged_est_mse=float(ee/h), drive_energy=float(ww),
                                  nondominated_in_cost_and_mse=int((ee,jj) in nondom2),
                                  convexified_vertex=int((ee,jj) in vertices),
                                  exact_j=str(jj), exact_mse=str(ee/h), exact_drive_energy=str(ww)))
        if d.name == "D1":
            g = games["base"]
            # Traverse optimal reachable posterior nodes to explicitly show dual actions.
            occ = dict([(d.prior, F(1))])
            for t in range(d.horizon):
                nxt = {}
                for p,wt in sorted(occ.items()):
                    u, probe = g.choose("optimal",d.horizon-t,p)
                    myu, _ = g.choose("myopic",d.horizon-t,p)
                    trees.append(dict(t=t, posterior_p_plus=float(p),prob_mass=float(wt),
                                      optimal_u=u, optimal_probe=probe, myopic_u=myu,
                                      optimal_cost_to_go=float(g.optimal(d.horizon-t,p)[0])))
                    if t+1 < d.horizon:
                        for w,b in g.next_beliefs(p,g.s.accuracy(u,probe)):
                            nxt[b] = nxt.get(b, F(0))+wt*w
                occ=nxt
    write_csv("binary_totals.csv", totals)
    write_csv("binary_exact_rationals.csv", exact)
    write_csv("binary_stages.csv", stages)
    write_csv("binary_oracle_decomposition.csv", gaps)
    write_csv("binary_pareto.csv", front)
    write_csv("binary_policy_tree_D1.csv", trees)
    write_csv("binary_runtime.csv", runtimes)
    if comparisons:
        write_csv("binary_paired_validation.csv", comparisons)
        np.savez_compressed(R/"binary_validation_episodes.npz", **raw_episodes)
    print(f"{len(totals)} exact policy/design/sensor results, {len(front)} Pareto triples, "
          f"{len(comparisons)} paired MC comparisons.")
    print(f"Python {platform.python_version()}, numpy {np.__version__}, scipy {scipy.__version__}.")

if __name__ == "__main__":
    main()
