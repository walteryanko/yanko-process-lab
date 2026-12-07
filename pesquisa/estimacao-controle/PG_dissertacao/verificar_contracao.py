"""Compare all discrete model paths and the forward factor contraction on the same real simulator history."""
import itertools
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import logsumexp
OUT=Path(__file__).resolve().parent
trace=pd.read_csv(OUT/"mensagens_pg.csv")
log_emissions=trace[["log_lik_fixo","log_lik_adapt"]].to_numpy()
p0=trace.prior_mudanca.iat[0]
transition=np.array([[.998,.002],[.01,.99]])
log_trans=np.log(transition)
log_prior=np.log([1-p0,p0])
rows=[]
forward=np.array([1-p0,p0])
for size in range(1,len(trace)+1):
    k=size-1
    # Vectorizing enumeration is for verification, never needed by the controller.
    paths=np.array(list(itertools.product([0,1],repeat=size)),dtype=int)
    log_weight=log_prior[paths[:,0]]+log_emissions[np.arange(size),paths].sum(axis=1)
    log_weight+=log_trans[paths[:,:-1],paths[:,1:]].sum(axis=1)
    enum=np.exp(logsumexp(log_weight[paths[:,-1]==1])-logsumexp(log_weight))
    if k:forward=forward@transition
    forward*=np.exp(log_emissions[k]-np.max(log_emissions[k]))
    forward/=forward.sum()
    actual=trace.posterior_adapt.iat[k]
    rows.append((size,len(paths),actual,enum,forward[1],abs(enum-forward[1]),abs(actual-forward[1])))
out=pd.DataFrame(rows,columns=["passos","caminhos","algoritmo_malha","soma_enum","produto_matrizes","erro_enum_produto","erro_impl_produto"])
out.to_csv(OUT/"contracao_numerica_pg.csv",index=False)
assert out[["erro_enum_produto","erro_impl_produto"]].to_numpy().max()<1e-12
print(out.tail(1).to_string(index=False))
print("Máximo em todos os prefixos:",out[["erro_enum_produto","erro_impl_produto"]].to_numpy().max())
