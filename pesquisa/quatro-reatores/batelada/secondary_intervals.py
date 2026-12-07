"""Paired, regime-stratified bootstrap for the second holdout."""
import csv
import json
import numpy as np
from run import OUT, SCENARIOS, dump_csv

rows = list(csv.DictReader((OUT/"secondary_test_episodes.csv").open()))
sel = json.loads((OUT/"secondary_freeze.json").read_text())
summary=[]
for (alpha,th) in [(sel["alpha"],sel["threshold"]),(1.,0.)]:
    candidates=[r for r in rows if (float(r["alpha"]),float(r["threshold"]))==(alpha,th)]
    for s in [*SCENARIOS,"all"]:
        group=[r for r in candidates if r["scenario"]==s or s=="all"]
        z=np.array([[float(r[k]) for k in ["E","C","base_E","base_C","B_final","base_B","TV"]] for r in group])
        rng=np.random.default_rng(194229)
        index=[]
        for label in sorted({r["scenario"] for r in group}):
            ids=[i for i,r in enumerate(group) if r["scenario"]==label]
            index.append(rng.choice(ids,(10000,len(ids)),replace=True))
        b=z[np.concatenate(index,axis=1)].mean(1)
        m=z.mean(0)
        gains=100*(1-b[:,:2]/b[:,2:4])
        lo,hi=np.quantile(gains,[.025,.975],axis=0)
        summary.append(dict(scenario=s,n=len(group),alpha=alpha,threshold=th,
                            E=m[0],C=m[1],base_E=m[2],base_C=m[3],B=m[4],base_B=m[5],
                            TV=m[6],gain_E=100*(1-m[0]/m[2]),E_low=lo[0],E_high=hi[0],
                            gain_C=100*(1-m[1]/m[3]),C_low=lo[1],C_high=hi[1],
                            joint_wins=int(np.sum(np.all(z[:,:2]<z[:,2:4],axis=1)))))
dump_csv(OUT/"secondary_intervals.csv",summary)
print((OUT/"secondary_intervals.csv").read_text())
