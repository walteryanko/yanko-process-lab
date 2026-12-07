"""Exploratory robustness study motivated by subgroup analyses; new holdout seeds."""
import csv
import json
import sys
from pathlib import Path
import numpy as np
from run import (OUT, SCENARIOS, N, DT, BASE, batch, simulate, optimum, nominal_states,
                 score_shifts, offset_control, dump_csv, json_save)
import run

cfg = json.loads((OUT/"freeze.json").read_text())["config"]
prof = np.array([float(r["T_K"]) for r in csv.DictReader((OUT/"nominal_trajectory.csv").open()) if r["T_K"]])
nom = nominal_states(prof)
win = ("ekf_cinetico","economico")
stage = sys.argv[1] if len(sys.argv)>1 else "dev"
basefunc = offset_control

def conservative(thresh, alpha):
    def control(x, schedule):
        delta = basefunc(x,schedule)*alpha
        if abs(delta)<1e-9 or thresh==0:
            return delta
        raw, cautious = score_shifts(x,schedule,np.array([0.,delta]))
        return delta if cautious-raw>thresh else 0.
    return control

if stage=="dev":
    # The pure recipe is present as the zero-gain fallback if all moves increase
    # the worst subgroup regret on development data.
    variants = [(alpha,eps) for alpha in [.35,.65,1.] for eps in [.00025,.00075,.0015,.003,.006]]
    variants += [(0.,0.),(1.,0.)]
    seeds = [*range(100,106),*range(200,206)]
else:
    choice = json.loads((OUT/"secondary_freeze.json").read_text())
    variants = list(dict.fromkeys([(0.,0.),(1.,0.),(choice["alpha"],choice["threshold"])]))
    seeds = list(range(3900,3932))
results = []
for scenario in SCENARIOS:
    for seed in seeds:
        data=batch(scenario,seed)
        _,ref,_=optimum(data[0],data[1],data[2],prof)
        base,_=simulate(cfg,*BASE,prof,nom,data,ref)
        for alpha,eps in variants:
            run.offset_control=conservative(eps,alpha)
            alt,_ = simulate(cfg,*win,prof,nom,data,ref)
            results.append(dict(scenario=scenario, seed=seed, alpha=alpha, threshold=eps,
                                base_E=base["rmse"],base_C=base["regret"],E=alt["rmse"],C=alt["regret"],
                                B_final=alt["B_final"],base_B=base["B_final"],TV=alt["TV_K"]))
dump_csv(OUT/("secondary_"+stage+"_episodes.csv"),results)
summ = []
for alpha,eps in variants:
    dd = [r for r in results if (r["alpha"],r["threshold"])==(alpha,eps)]
    regs = {}
    for scenario in [*SCENARIOS,"all"]:
        d=[r for r in dd if scenario=="all" or r["scenario"]==scenario]
        mm=np.mean([[r["E"],r["C"],r["base_E"],r["base_C"]] for r in d],axis=0)
        regs["R_E_"+scenario],regs["R_C_"+scenario] = mm[:2]/mm[2:]
    summ.append(dict(alpha=alpha,threshold=eps,
                     worst=max(regs["R_C_"+s] for s in SCENARIOS),**regs))
summ.sort(key=lambda r:(r["worst"],r["R_C_all"],r["R_E_all"],r["alpha"],r["threshold"]))
dump_csv(OUT/("secondary_"+stage+"_summary.csv"),summ)
if stage=="dev":
    json_save("secondary_freeze.json",summ[0])
print(summ[:3])
