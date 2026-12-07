"""Summarize fresh matched EB simulations, putting failure ahead of performance."""
from pathlib import Path
import numpy as np
import pandas as pd
D=Path(__file__).resolve().parent
df=pd.concat([pd.read_csv(D/'episodes.csv'),pd.read_csv(D/'extra.csv')],ignore_index=True)
assert df.duplicated(['law','scenario','seed','controller','observer']).sum()==0
fields=['iae','rmse','iae_post','rmse_post','valve_tv']
baseline=df[(df.controller=='PI')&(((df.law=='gradiente')&(df.observer=='informado'))|((df.law=='fixo')&(df.observer=='fixo')))]
assert len(baseline)==2*4*12
alpha=np.random.default_rng(64993).integers(0,12,(5000,12))
rows=[]
for (law,case,obs,ctrl),g in df.groupby(['law','scenario','observer','controller']):
    b=baseline[(baseline.law==law)&(baseline.scenario==case)].set_index('seed').sort_index()
    g=g.set_index('seed').sort_index()
    assert g.index.equals(b.index)
    o=dict(law=law,scenario=case,observer=obs,controller=ctrl,complete=int(g.complete.sum()),n=len(g))
    if (g.complete==1).all() and (b.complete==1).all():
        o['joint_wins']=int(((g.iae<b.iae)&(g.rmse<b.rmse)).sum())
        o.update(tmax_mean_C=g.tmax.mean(),tmin_mean_C=g.tmin.mean())
        for f in fields:
            gv,bv=g[f].values,b[f].values
            gains=100*(1-gv[alpha].mean(axis=1)/bv[alpha].mean(axis=1))
            o[f]=gv.mean()
            o[f+'_gain_pct']=100*(1-gv.mean()/bv.mean())
            o[f+'_ci_lo_pct'],o[f+'_ci_hi_pct']=np.quantile(gains,[.025,.975])
    rows.append(o)
out=pd.DataFrame(rows);out.to_csv(D/'summary.csv',index=False)
for o,c in [('projetado','media_acoes'),('projetado','regret'),('posto2','media_acoes'),('posto2','regret'),('completo','regret')]:
    part=out[(out.observer==o)&(out.controller==c)]
    print(o,c,part[['law','scenario','iae_gain_pct','rmse_gain_pct','joint_wins','complete']].round(3).to_string(index=False))
print('failures',int((df.complete==0).sum()))
