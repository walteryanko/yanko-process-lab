"""Multi-model predictive trial, executed AFTER the exploratory finite-basis study.
Two concurrent local Gaussian models per plant. The Bayesian model likelihoods
change both the reported concentration and the expected control loss.
Usage: OPENBLAS_NUM_THREADS=1 python pg_banco.py
"""
import argparse,itertools
import numpy as np
import pandas as pd
from pg_blocos import (BASE,DT,OUT,SIG,UNIT,candidate_cost,filter_step,step,validate)

def guard_temperature(z,first_commands):
    # Impose first proposed move for one control interval, then maximum jacket cooling.
    # Conservative, finite-horizon model stress from a warmer initial state (+1.4 F)
    # and a heat multiplier bounded from above by 1.10 in the experimental family.
    moves=first_commands[:,::3]
    x=np.broadcast_to(z[:,None,:3],(*moves.shape,3)).copy()
    x[:,:,1]+=1.4
    tmax=x[:,:,1].copy()
    for k in range(16):
        water=moves if k<2 else 3000.
        x=step(x,water,1.10,h=DT*1.5)
        tmax=np.maximum(tmax,x[:,:,1])
    return np.repeat(np.maximum(0,tmax-159.2),3,axis=1)

def run(confirmation=False):
    validate()
    # New randomized histories and modified disturbances. The prior, transition
    # probabilities and cost are fixed for every scenario.
    seeds=np.arange(1101,1133)
    # sp jump, heat multiplier jump, thermometer bias F, actuator time constant h
    scenarios={"nominal_mais6":(.06,1.,0.,0.),
               "calor_103_menos5":(-.05,1.03,0.,0.),
               "calor_093_mais16":(.16,.93,0.,0.),
               "calor_107_regulatorio":(0.,1.07,0.,0.),
               "termopar_mais1":(.06,1.,1.,0.),
               "atraso_atuador":(.06,1.,0.,.06)}
    if confirmation:
        seeds=np.arange(1901,1933)
        scenarios.update({"servo20_termopar_menos15":(.20,1.,-1.5,0.),"servo18_atraso_calor_menos5":(.18,.95,0.,.10)})
    guards=[False,True] if confirmation else [False]
    methods=["fixo","adaptativo","banco","banco_media"] if confirmation else ["fixo","adaptativo","banco"]
    df=pd.DataFrame(list(itertools.product(scenarios,seeds,methods,guards)),columns=["cenario","semente","metodo","supervisor"])
    supervised=df.supervisor.to_numpy()
    n=len(df)
    zfix=np.tile(np.r_[BASE,1.],(n,1))
    zad=zfix.copy()
    pcov=np.tile(np.diag([.0002**2,.6**2,.5**2,.035**2]),(n,1,1))
    fcv=pcov.copy()
    fcv[:,3,3]=0
    truth=zfix[:,:3].copy()
    command=np.full(n,1000.)
    actual_u=command.copy()
    # Prior odds favor the calibrated nominal model.
    probability=np.full(n,.03)
    usefixed=np.full(n,False)
    useadaptive=np.full(n,True)
    rank2=np.full(n,True)
    modes=df.metodo.to_numpy()
    stages=120
    noise=np.stack([np.random.default_rng(int(i)).normal(size=(stages,2)) for i in seeds])
    seed_idx=df.semente.to_numpy()-seeds[0]
    change,amp,biast,acttime=np.array([scenarios[s] for s in df.cenario]).T
    lagfactor=np.ones(n)
    ix=acttime>0
    lagfactor[ix]=-np.expm1(-DT/(3*acttime[ix]))
    rmse=np.zeros(n)
    iae=np.zeros(n)
    tv=np.zeros(n)
    peak=np.full(n,BASE[1])
    trace=[]
    if confirmation:
        trace_idx=df.index[(df.cenario=="calor_107_regulatorio")&(df.semente==1901)&(df.metodo=="banco_media")&df.supervisor][0]
    for k in range(stages):
        target=BASE[0]*(1+(k>=36)*change)
        theta=np.where(k>=24,amp,1.)
        weight=np.select([modes=="fixo",modes=="adaptativo"],[0.,1.],default=probability)
        if k%3==0:
            moves,cf=candidate_cost(zfix,command,target,rank2)
            _,ca=candidate_cost(zad,command,target,rank2)
            cost=(1-weight[:,None])*cf+weight[:,None]*ca
            if confirmation:
                # Ablation: same posterior and models, certainty-equivalent controller at the mean.
                mix=(1-weight[:,None])*zfix+weight[:,None]*zad
                mean_only=modes=="banco_media"
                _,mean_cost=candidate_cost(mix[mean_only],command[mean_only],target[mean_only],rank2[mean_only])
                cost[mean_only]=mean_cost
                # Every architecture gets the same guardian. If all fail, rank by predicted excess before economic cost.
                excess=guard_temperature(mix[supervised],moves[supervised])
                min_excess=excess.min(axis=1,keepdims=True)
                admissible=excess<=min_excess+1e-9
                cost[supervised]=np.where(admissible,cost[supervised],np.inf)
            choice=moves[np.arange(n),np.argmin(cost,axis=1)]
            tv+=np.abs(choice-command)
            command=choice
        for _ in range(3):
            actual_u+=lagfactor*(command-actual_u)
            truth=step(truth,actual_u,theta,h=DT/3)
            peak=np.maximum(peak,truth[:,1])
        y=truth[:,1:3]+SIG*noise[seed_idx,k,:]
        y[:,0]+=(k>=24)*biast
        zfix,fcv,lf=filter_step(zfix,fcv,command,y,usefixed,True)
        zad,pcov,la=filter_step(zad,pcov,command,y,useadaptive,True)
        # Markov mode probabilities. Continuous states are retained within the two experts.
        # Thus this is a parallel-model likelihood bank, not a state-interacting IMM.
        prior=.002*(1-probability)+.99*probability
        logodds=np.log(prior/(1-prior))+la-lf
        probability=1/(1+np.exp(-np.clip(logodds,-60.,60.)))
        if confirmation and 24<=k<38:
            trace.append((k,prior[trace_idx],lf[trace_idx],la[trace_idx],probability[trace_idx]))
        weight=np.select([modes=="fixo",modes=="adaptativo"],[0.,1.],default=probability)
        estimate=zfix[:,0]*(1-weight)+zad[:,0]*weight
        rmse+=(UNIT*(estimate-truth[:,0]))**2
        iae+=DT*np.abs(UNIT*(target-truth[:,0]))
    df["IAE"]=iae
    df["RMSE"]=np.sqrt(rmse/stages)
    df["TV"]=tv
    df["pico_F"]=peak
    df["excesso_160F"]=peak>160
    df["probabilidade_adaptativo_final"]=probability
    if confirmation:
        pd.DataFrame(trace,columns=["k","prior_mudanca","log_lik_fixo","log_lik_adapt","posterior_adapt"]).to_csv(OUT/"mensagens_pg.csv",index=False)
        df.to_csv(OUT/"banco_confirmacao_episodios.csv",index=False)
        summarize_confirmation(df)
        return
    df.to_csv(OUT/"banco_episodios.csv",index=False)
    results=[]
    for label,test in [("todos",df),*df.groupby("cenario")]:
        for m,r in itertools.permutations(methods,2):
            metrics=["IAE","RMSE","TV"]
            a=test[test.metodo==m].set_index(["cenario","semente"]).sort_index()
            b=test[test.metodo==r].set_index(["cenario","semente"]).sort_index()
            assert a.index.equals(b.index)
            rel=a[metrics].sum()/b[metrics].sum().replace(0.,np.nan)
            wins=(a[metrics[:2]]<b[metrics[:2]]).all(axis=1).sum()
            trip=(a[metrics]<b[metrics]).all(axis=1).sum()
            results.append([label,m,r,len(a),wins,trip,*rel,int(a.excesso_160F.sum()),a.pico_F.max(),
                            *a[metrics].median()])
    summary=pd.DataFrame(results,columns=["cenario","metodo","referencia","n","melhor_em_IAE_e_RMSE","melhor_em_IAE_RMSE_TV","razao_somas_IAE","razao_somas_RMSE","razao_somas_TV","excessos","pior_pico_F","mediana_IAE","mediana_RMSE","mediana_TV"])
    summary.to_csv(OUT/"banco_resumo.csv",index=False)
    print(summary[summary.metodo=="banco"].to_string(index=False))

def summarize_confirmation(df):
    rows=[]
    metrics=["IAE","RMSE","TV"]
    for group,x in [("todos",df),*df.groupby("cenario")]:
        def select(method,guard):
            return x[(x.metodo==method)&(x.supervisor==guard)].set_index(["cenario","semente"]).sort_index()
        for method,g in itertools.product(["fixo","adaptativo","banco","banco_media"],[False,True]):
            a=select(method,g)
            for r,h in [("adaptativo",g),("banco",False),("banco_media",g),("fixo",g)]:
                b=select(r,h)
                rel=a[metrics].sum()/b[metrics].sum().replace(0.,np.nan)
                wins=(a[metrics[:2]]<b[metrics[:2]]).all(axis=1).sum()
                trip=(a[metrics]<b[metrics]).all(axis=1).sum()
                rows.append((group,method,g,r,h,len(a),wins,trip,*rel,int(a.excesso_160F.sum()),int(b.excesso_160F.sum()),a.pico_F.max()))
    s=pd.DataFrame(rows,columns=["cenario","metodo","supervisor","referencia","supervisor_ref","n","vitorias_IAE_RMSE","vitorias_IAE_RMSE_TV","razao_somas_IAE","razao_somas_RMSE","razao_somas_TV","excessos","excessos_referencia","pior_pico_F"])
    s.drop_duplicates().to_csv(OUT/"banco_confirmacao_resumo.csv",index=False)
    print(s[(s.cenario=="todos")&(s.metodo=="banco")&s.supervisor].to_string(index=False))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--confirmacao",action="store_true")
    run(parser.parse_args().confirmacao)
