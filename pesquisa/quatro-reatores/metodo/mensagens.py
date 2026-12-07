"""Replay de dois trabalhadores alternados na grade inicial, com e sem compartilhar o incumbente.
Busca usa só custos de desenvolvimento. O orçamento conta pares distintos.
"""
from pathlib import Path
import numpy as np
import pandas as pd
D=Path(__file__).resolve().parent
N=2000

def plan(tags, seq, base, n, order, scores, shared):
    # Idêntica coordenação de agenda e cache de duplicatas nos dois braços.
    archive=[base]; known={base}; private=[base,base];best=base
    for i in range(n-1):
        a=(i+order)%2  # 0 modifica E, 1 modifica C
        anchor=best if shared else private[a]
        prop=next((p for p in seq[i] if p not in known and tags[p][1-a]==tags[anchor][1-a]),None)
        if prop is None:
            prop=next(p for p in seq[i] if p not in known)
        archive.append(prop);known.add(prop)
        if scores[prop]<scores[private[a]]: private[a]=prop
        if scores[prop]<scores[best]: best=prop
    assert len(set(archive))==n
    return best

def main():
    table=pd.read_csv(D/'grade_inicial_harmonizada.csv')
    summaries=[]; results=[]
    for ni,(name,frame) in enumerate(table.groupby('reactor',sort=True)):
        f=frame.sort_values(['estimator','controller']).reset_index(drop=True)
        tags=list(zip(f.estimator,f.controller))
        b=int(np.flatnonzero(f.is_baseline)[0])
        dev=list(zip(f[['R_E_dev','R_C_dev']].max(axis=1),f.R_E_dev+f.R_C_dev,range(len(f))))
        test=f[['R_E_test','R_C_test']].max(axis=1).to_numpy()
        n=f.estimator.nunique()+f.controller.nunique()-1
        assert len(f)==f.estimator.nunique()*f.controller.nunique()
        for trial in range(N):
            gen=np.random.default_rng(193000+ni*N+trial)
            seq=[gen.permutation(len(f)) for i in range(n-1)]
            order=int(gen.integers(2))
            selections=[plan(tags,seq,b,n,order,dev,s) for s in (False,True)]
            a,z=selections
            results.append((name,trial,n,str(tags[a]),str(tags[z]),test[a],test[z]))
        arr=np.array([r[-2:] for r in results if r[0]==name])
        delta=arr[:,0]-arr[:,1]
        summaries.append((name,n,len(f),*arr.mean(axis=0),delta.mean(),delta.std(ddof=1)/np.sqrt(N),
                          (delta>1e-12).mean(),(abs(delta)<=1e-12).mean(),(delta< -1e-12).mean()))
    pd.DataFrame(results,columns=['process','trial','budget','private_pair','shared_pair','private_score','shared_score']).to_csv(D/'mensagens_replicas.csv',index=False)
    summary=pd.DataFrame(summaries,columns='process budget grid private shared gain MCSE prob_better prob_tie prob_worse'.split())
    summary.to_csv(D/'mensagens_resumo.csv',index=False)
    print(summary.to_string(index=False))

if __name__=='__main__':main()
