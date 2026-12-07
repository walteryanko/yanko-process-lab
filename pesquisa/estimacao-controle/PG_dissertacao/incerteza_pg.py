"""Bootstrap pareado de sementes, mantendo os oito cenários fixos (teste confirmatório)."""
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent
d=pd.read_csv(OUT/"banco_confirmacao_episodios.csv")
d=d[d.supervisor]
metrics=["IAE","RMSE","TV"]
rng=np.random.default_rng(199611)
draws=rng.integers(0,32,(10000,32))
rows=[]
for mod in ["banco_media","banco"]:
    for ref in ["adaptativo","fixo","banco_media"]:
        if mod==ref:continue
        def by_seed(method):
            return d[d.metodo==method].groupby("semente",sort=True)[metrics].sum().to_numpy()
        vals=by_seed(mod)
        baseline=by_seed(ref)
        sample=vals[draws].sum(axis=1)/baseline[draws].sum(axis=1)
        cn=vals.sum(axis=0)/baseline.sum(axis=0)
        for k,m in enumerate(metrics):
            lo,hi=np.quantile(sample[:,k],[.025,.975])
            rows.append([mod,ref,m,cn[k],lo,hi])
pd.DataFrame(rows,columns=["politica","comparador","metrica","razao_de_somas","P025","P975"]).to_csv(OUT/"bootstrap_pg.csv",index=False)
