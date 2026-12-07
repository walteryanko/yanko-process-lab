"""Independent seed confirmation; 10 000 paired bootstrap resamples, shared across all cells."""
import sys
import numpy as np
import pandas as pd
from pathlib import Path
D=Path(__file__).resolve().parent
final='--final' in sys.argv
prefix='final' if final else 'confirmation'
method='regime_modelo' if final else 'regime'
df=pd.read_csv(D/('final.csv' if final else 'confirm.csv'))
keys=['law','scenario','seed','observer','controller']
assert len(df)==(864 if final else 1152) and not df.duplicated(keys).any()
base=df[df.observer=='informado'].set_index(['law','scenario','seed']).sort_index()
seeds=np.array(sorted(df.seed.unique()))
boot=np.random.default_rng(468820).integers(0,len(seeds),(10000,len(seeds)))
regs=['reciclo','benzeno']
fields=['iae','rmse','iae_post','rmse_post','valve_tv']
rows=[]; primary=[];primary_draws=[]
for (law,s,ob,co),group in df.groupby(['law','scenario','observer','controller']):
    g=group.set_index('seed').sort_index()
    b=base.loc[(law,s)].sort_index()
    assert list(g.index)==list(seeds) and list(b.index)==list(seeds)
    out=dict(law=law,scenario=s,observer=ob,controller=co,complete=g.complete.sum(),n=len(g))
    if min(g.complete)==1 and min(b.complete)==1:
        out.update(joint_wins=int(((g.iae<b.iae)&(g.rmse<b.rmse)).sum()),tmax_mean_C=g.tmax.mean(),tmin_mean_C=g.tmin.mean())
        for f in fields:
            a,ref=g[f].values,b[f].values
            ratio=a.mean()/ref.mean()
            draws=a[boot].mean(axis=1)/ref[boot].mean(axis=1)
            out[f]=a.mean()
            out[f+'_gain_pct']=100*(1-ratio)
            out[f+'_ci_lo_pct'],out[f+'_ci_hi_pct']=np.quantile(100*(1-draws),[.025,.975])
            if co==method and s in regs and f in ['iae','rmse']:
                primary.append(ratio);primary_draws.append(draws)
    rows.append(out)
out=pd.DataFrame(rows);out.to_csv(D/(prefix+'_summary.csv'),index=False)
print(out[out.controller==method][['law','scenario','complete','joint_wins','iae_gain_pct','rmse_gain_pct','iae_post_gain_pct','rmse_post_gain_pct','valve_tv_gain_pct','tmax_mean_C','tmin_mean_C']].round(3).to_string(index=False))
if len(primary)==8:
    mx=np.max(primary_draws,axis=0)
    interval=np.quantile(mx,[.025,.975])
    print('maximum ratio in eight regulatory comparisons, full horizon',max(primary),interval)
    pd.DataFrame([{'max_ratio':max(primary),'lo95':interval[0],'hi95':interval[1],'seeds':24,'draws':10000}]).to_csv(D/(prefix+'_minimax.csv'),index=False)
print('failure count',int((df.complete==0).sum()))
