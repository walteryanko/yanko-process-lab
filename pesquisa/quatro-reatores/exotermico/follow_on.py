"""Prospective second decision after inspecting the first holdout. New seed block."""
import csv,json
from pathlib import Path
import numpy as np
from campaign import OUT,BASE,SCEN,COLUMNS,load_csv,run_grid,save_csv

# Fixed before any second-block episodes are run.
NEW_SEEDS=[1009,1013,1031,1033,1049,1051,1069,1087,1091,1097,1103,1109,1117,1123,1129,1151]
EPS=.01  # Dimensionless minimax score. One percentage point of reference performance.
scores=load_csv('development_ranking.csv')
best=float(scores[0]['score'])
feasible=[r for r in scores if float(r['score'])<=best+EPS]
chosen=min(feasible,key=lambda r:(float(r['iae']),float(r['rmse'])))
second=(chosen['estimator'],chosen['controller'])
first=tuple(json.loads((OUT/'frozen.json').read_text())['winner'])
grid=sorted({BASE,first,second,(BASE[0],second[1]),(second[0],BASE[1])})
(OUT/'follow_on_frozen.json').write_text(json.dumps({'origin':'devised after first holdout; all retesting uses new seeds','margin':EPS,'seeds':NEW_SEEDS,'primary':first,'secondary':second,'rule':'among development max ratios <= best score + 0.01 minimize development mean IAE','grid':grid},indent=2))
rows=run_grid('follow_on',grid,SCEN,NEW_SEEDS)
rows+=run_grid('follow_on_stress',grid,['stress'],NEW_SEEDS)
save_csv('follow_on.csv',COLUMNS,rows)
for phase in ['follow_on','follow_on_stress']:
    for pair in (BASE,first,second):
        vals=np.array([r[5:8] for r in rows if r[0]==phase and tuple(r[3:5])==pair])
        print(phase,pair,vals.mean(axis=0))
from campaign import episode
source_rows=[['source_secondary',sc,s,*second,*episode(*second,sc,s,source=True)] for sc in ['servo','feedT','combined'] for s in range(10)]
save_csv('published_conditions_secondary.csv',COLUMNS,source_rows)
