"""Build auditable tables with seed-blocked uncertainty and nominal peak comparisons."""
import json
from pathlib import Path
import numpy as np, pandas as pd
from campaign import OUT,BASE
primary=tuple(json.loads((OUT/'frozen.json').read_text())['winner'])
secondary=tuple(json.loads((OUT/'follow_on_frozen.json').read_text())['secondary'])
def subset(df,pair):
    return df[df.estimator.eq(pair[0]) & df.controller.eq(pair[1])]

def summary(df,pair):
    ref=subset(df,BASE).groupby('seed')[['rmse','iae','tv']].mean().sort_index()
    cand=subset(df,pair).groupby('seed')[['rmse','iae','tv']].mean().reindex(ref.index)
    a,b=ref.values,cand.values
    i=np.random.default_rng(43528).integers(0,len(a),(10000,len(a)))
    lo,hi=np.quantile(100*(1-b[i].mean(axis=1)/a[i].mean(axis=1)),[.025,.975],axis=0)
    out=[]
    for j,metric in enumerate(ref.columns):
        out.append([metric,a[:,j].mean(),b[:,j].mean(),100*(1-b[:,j].mean()/a[:,j].mean()),lo[j],hi[j]])
    return out

combined=[]
for file in ['validation','stress','follow_on']:
    d=pd.read_csv(OUT/(file+'.csv'))
    for phase,rows in d.groupby('phase'):
        for p in ([primary,secondary] if file=='follow_on' else [primary]):
            for m in summary(rows,p):
                combined.append([phase,*p,*m])
summary_table=pd.DataFrame(combined,columns=['phase','estimator','controller','metric','reference_mean','candidate_mean','gain_percent','lo95','hi95'])
summary_table.to_csv(OUT/'confidence.csv',index=False)
print(summary_table.to_string(index=False))
