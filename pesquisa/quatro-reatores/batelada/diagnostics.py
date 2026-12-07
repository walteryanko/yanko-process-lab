"""Independent-data analysis after freezing, nominal verification and assay ablation."""
import csv
import json
from pathlib import Path
import numpy as np
from run import BASE, SCENARIOS, N, OUT, nominal_states, simulate, batch, dump_csv, json_save

rows = list(csv.DictReader((OUT/"episodes.csv").open()))
freeze = json.loads((OUT/"freeze.json").read_text())
win = (freeze["estimator"],freeze["controller"])
cfg = freeze["config"]

def pairs(phase,scenario=None):
    r = [r for r in rows if r["phase"]==phase and (not scenario or r["scenario"]==scenario)]
    def lookup(ec):
        return {(t["scenario"],int(t["seed"])):t for t in r if (t["estimator"],t["controller"])==ec}
    a,b = lookup(BASE),lookup(win)
    keys = sorted(a)
    return keys,np.array([[float(a[k]["rmse"]),float(a[k]["regret"]),
                           float(b[k]["rmse"]),float(b[k]["regret"])] for k in keys])

table = []
for phase,scenario in [("test",None),("ood",None)]+[("test",s) for s in SCENARIOS]:
    keys,z = pairs(phase,scenario)
    m = z.mean(0)
    rng = np.random.default_rng(61249)
    draws = []
    for group in sorted(set(k[0] for k in keys)):
        index = np.array([i for i,k in enumerate(keys) if k[0]==group])
        draws.append(rng.choice(index,(10000,len(index)),replace=True))
    boot = z[np.concatenate(draws,axis=1)].mean(1)
    sr = 100*(1-boot[:,2:4]/boot[:,0:2])
    ci = np.quantile(sr,[.025,.975],axis=0)
    table.append(dict(phase=phase,scenario=scenario or "todos",n=len(keys),E0=m[0],C0=m[1],
                      E1=m[2],C1=m[3],gain_E=100*(1-m[2]/m[0]),E_low=ci[0,0],E_high=ci[1,0],
                      gain_C=100*(1-m[3]/m[1]),C_low=ci[0,1],C_high=ci[1,1],
                      both_better=int(np.sum(np.all(z[:,2:4]<z[:,0:2],axis=1)))))
dump_csv(OUT/"paired.csv",table)
prof = np.array([float(r["T_K"]) for r in csv.DictReader((OUT/"nominal_trajectory.csv").open()) if r["T_K"]])
nom = nominal_states(prof)
nomrows = []
for e,c in [BASE,win]:
    res,_ = simulate(cfg,e,c,prof,nom,(1,np.ones(N),np.ones(N),np.zeros(N+1),np.zeros(N+1)),nom[-1,1])
    nomrows.append(dict(estimator=e,controller=c,**res))
dump_csv(OUT/"nominal_closed_loop.csv",nomrows)

aux = []
for row in rows:
    if row["phase"]=="test" and (row["estimator"],row["controller"])==win:
        s,seed = row["scenario"],int(row["seed"])
        data = batch(s,seed)
        noassay,_ = simulate(dict(**cfg,assay_period=0),*win,prof,nom,data,float(row["B_oracle"]))
        aux.append(dict(scenario=s,seed=seed,
                        rmse_with=float(row["rmse"]),rmse_without=noassay["rmse"],
                        regret_with=float(row["regret"]),regret_without=noassay["regret"]))
dump_csv(OUT/"assay_ablation.csv",aux)
print(table[:2],nomrows,"ablation",np.mean([[r[k] for k in ["rmse_with","rmse_without","regret_with","regret_without"]] for r in aux],axis=0))
