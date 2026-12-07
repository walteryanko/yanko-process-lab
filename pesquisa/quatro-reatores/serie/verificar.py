"""Check episode identities, units, nominal consistency and paired uncertainty."""
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent
runs=pd.read_csv(ROOT/'episodios.csv')
assert not runs.duplicated(['phase','scenario','seed','estimator','controller']).any()
assert np.isfinite(runs[['RMSE','IAE','TV','CPU_ms_step']]).all().all()
assert runs.groupby('phase').size().to_dict()=={'refine':144,'test':432,'train':81}
d=runs[runs.phase=='test']
a=d.query('estimator=="OL" and controller=="terminal"').sort_values(['seed','scenario'])
b=d.query('estimator=="EKF3_q07" and controller=="traj_move"').sort_values(['seed','scenario'])
assert a[['seed','scenario']].reset_index(drop=True).equals(b[['seed','scenario']].reset_index(drop=True))
ids=np.random.default_rng(726).integers(0,12,(10000,12))
rows=[]
for m in ['RMSE','IAE','TV']:
    aa=a[m].to_numpy().reshape(12,3)[ids].mean(axis=(1,2))
    bb=b[m].to_numpy().reshape(12,3)[ids].mean(axis=(1,2))
    lo,hi=np.quantile(100*(1-bb/aa),[.025,.975])
    rows.append(dict(metric=m,reduction_pct=100*(1-b[m].mean()/a[m].mean()),ci_low=lo,ci_high=hi))
pd.DataFrame(rows).to_csv(ROOT/'bootstrap.csv',index=False)
nom=pd.read_csv(ROOT/'nominal_EKF3_q07_traj_move_rk4.csv')
assert len(nom)==350 and nom.u.between(0,200).all()
assert abs(nom.feed_hat.iloc[-1]-7)<.001
f=pd.read_csv(ROOT/'fonte_fig2.csv')
assert f.b_global.max()>1.49 and f.b_local.max()<1.11
assert abs(f.u_global.iloc[0]-181)<.1
print('Passed identities, bounds, final feed, digitized traces and pairing.')
