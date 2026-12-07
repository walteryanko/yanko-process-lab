"""Neutralização. Python 3, NumPy e pandas. Execute neste diretório ou em outra pasta."""
from pathlib import Path
import argparse
import json
import time
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
DT = 15.
N = 160             # 40 min
A, CV, Q1, QN, UN = 207., 8.75, 16.6, .55, 15.6
WA = np.array([3.,-30.,-3.05])  # mmol/L
WB = np.array([0., 30., .05])
base = ('nominal','LCN')
EST = {'nominal': None,'bank6':6.}
CTL = {'LCN': None,'PI':None,'inv050':.50}
GRID = np.linspace(.10,1.10,21)


def eq(q,u):
    total = Q1+q+u
    h = (total/CV)**2
    a = (Q1*WA[0]+q*WA[1]+u*WA[2])/total
    b = (Q1*WB[0]+q*WB[1]+u*WB[2])/total
    return np.stack(np.broadcast_arrays(h,a,b),axis=-1)


def tit(y):
    z = np.power(10.,y-10.25)
    return (1+2*z)/(1+np.power(10.,6.35-y)+z)


def ph(x):
    a,b = x[...,1], x[...,2]
    lower, upper = np.zeros_like(a)+1., np.zeros_like(a)+13.
    for _ in range(26):
        mid = .5*(lower+upper)
        pos = a+1000*(10.**(mid-14)-10.**(-mid))+b*tit(mid)>0.
        upper, lower = np.where(pos,mid,upper),np.where(pos,lower,mid)
    return .5*(lower+upper)


def advance(x,q,u,acid=Q1):
    # RK4 for level; invariant balances integrated using RK4 on same substeps.
    def f(xx):
        h,a,b = xx[...,0],xx[...,1],xx[...,2]
        total = acid+q+u
        dh = (total-CV*np.sqrt(h))/A
        da = (acid*(WA[0]-a)+q*(WA[1]-a)+u*(WA[2]-a))/(A*h)
        db = (acid*(WB[0]-b)+q*(WB[1]-b)+u*(WB[2]-b))/(A*h)
        return np.stack((dh,da,db),axis=-1)
    a=f(x); b=f(x+DT/2*a); c=f(x+DT/2*b); d=f(x+DT*c)
    return x+(DT/6)*(a+2*b+2*c+d)


def feedforward(ref,q):
    z = tit(ref)
    water = 1000*(10.**(ref-14)-10.**(-ref))
    return -(Q1*(WA[0]+WB[0]*z+water)+q*(WA[1]+WB[1]*z+water))/(WA[2]+WB[2]*z+water)


def episodes(stage):
    seeds = range(31,43) if stage=='train' else range(1101,1141)
    qs,rs,ns = [],[],[]
    for s in seeds:
        gen = np.random.default_rng(s)
        q=np.full(N, QN); ref=np.full(N,7.)
        for i in (24,74,115):
            q[i:]=gen.uniform(.16,1.04)
        for i,lo,hi in [(30,6.1,6.8),(68,7.35,8.15),(109,6.45,7.1),(139,7.,7.7)]:
            ref[i:]=gen.uniform(lo,hi)
        qs.append(q);rs.append(ref);ns.append(gen.normal(0,.035,N))
    return np.array(seeds),np.array(qs).T,np.array(rs).T,np.array(ns).T


def simulate(est,ctl,data,trace=False,acid_steps=None,covariance=False):
    seeds,buf,ref,noise=data
    n=len(seeds)
    x=eq(np.full(n,QN),np.full(n,UN))
    u=np.full(n,UN)
    qg = np.array([QN]) if est=='nominal' else GRID
    models=np.broadcast_to(x[:,None,:],(n,len(qg),3)).copy()
    ym=ph(models)
    yt=ph(x)
    yhist=[yt.copy(),yt.copy()]
    mhist=[ym.copy(),ym.copy()]
    last_y = yt.copy()
    last_e = ref[0]-yt
    prev_e = last_e.copy()
    # Last action and pH enter the source's Gaussian scheduling rule.
    score=np.zeros((n,len(qg)))
    err_e=np.zeros(n); err_c=np.zeros(n); sat=np.zeros(n); tv=np.zeros(n); logs=[]
    mem = EST[est] or 1.
    C=np.array([[.9448,.0956,-.2433],[.6164,.0695,.3882],[.0712,.0499,-.0209]])
    centers=np.array([[4.7272,11.6520],[6.9552,17.3752],[9.6695,12.6338]])
    widths=np.array([[.5319,.6327],[.6143,.7082],[.6252,.4898]])
    if covariance: widths=np.sqrt(widths)
    steps=len(ref)
    for k in range(steps):
        yt=ph(x)
        y=yhist.pop(0)+noise[k]; yhist.append(yt)
        ym=ph(models)
        yd=mhist.pop(0); mhist.append(ym)
        score=np.exp(-1/mem)*score+(y[:,None]-yd)**2
        logw = -.5*(score-score.min(axis=1)[:,None])/(.055**2)
        w=np.exp(np.maximum(logw,-70)); w/=w.sum(axis=1)[:,None]
        qhat = w@qg
        bhat=(w*models[:,:,2]).sum(axis=1)
        r=ref[k]; e=r-y
        if ctl=='LCN':
            sq=(((last_y[:,None]-centers[:,0])/widths[:,0])**2+
                ((u[:,None]-centers[:,1])/widths[:,1])**2)
            g=np.exp(-.5*(sq-sq.min(axis=1)[:,None])); g/=g.sum(axis=1)[:,None]
            coeff=g@C
            new=u+coeff[:,0]*(e-last_e)+coeff[:,1]*e+coeff[:,2]*(e-2*last_e+prev_e)
        elif ctl=='PI':
            new=u+.85*(e-last_e)+.20*e
        else:
            # Bumpless integral feedback around the changing static inverse.
            ff=feedforward(r,qhat)
            if k==0: prev_ff=feedforward(np.full(n,7.),np.full(n,QN))
            gain=CTL[ctl]
            new=u+ff-prev_ff+gain*(e-last_e)+.12*e
            prev_ff=ff
        un=np.clip(new,9,22.)
        err_e+=(bhat-x[:,2])**2
        err_c+=np.abs(yt-r)*DT/60
        sat+=(un!=new);tv+=np.abs(un-u)
        if trace:
            logs.append((k*DT/60,seeds[0],r[0],yt[0],y[0],x[0,2],bhat[0],buf[k,0],qhat[0],un[0]))
        x=advance(x,buf[k],un, Q1 if acid_steps is None else acid_steps[k])
        models=advance(models,qg,un[:,None])
        prev_e,last_e,last_y,u=last_e,e,y,un
    df=pd.DataFrame(dict(seed=seeds,rmse=np.sqrt(err_e/steps),control=err_c,actuator_TV=tv,sat_fraction=sat/steps))
    return df,logs


def evaluate(ests,ctls,split,existing):
    dataset=episodes(split)
    records=[]
    for est in ests:
        for ctl in ctls:
            if (est,ctl) in existing: continue
            start=time.perf_counter()
            df,_=simulate(est,ctl,dataset)
            df['wall_batch_s']=time.perf_counter()-start
            df['estimator']=est; df['controller']=ctl; df['split']=split
            records.append(df)
    return pd.concat(records,ignore_index=True)


def rank(df):
    ag=df.groupby(['estimator','controller'])[['rmse','control']].mean()
    ratio=ag/ag.loc[base]
    ag['worst_ratio']=ratio.max(axis=1); ag['sum_ratio']=ratio.sum(axis=1)
    return ag.sort_values(['worst_ratio','sum_ratio'])


def nominal():
    rows=[]
    for mult in (.9,1.,1.1):
        v=eq(np.array([QN]),np.array([UN*mult]))
        rows.append(dict(base_step_pct=100*(mult-1),q3=UN*mult,pH=float(ph(v)[0]),h_cm=v[0,0],Wb_mM=v[0,2]))
    pd.DataFrame(rows).to_csv(D/'nominal.csv',index=False)
    return rows


def run():
    nominal()
    initial=evaluate(list(EST),list(CTL),'train',set())
    initial.to_csv(D/'initial.csv',index=False)
    first=rank(initial).index[0]
    # Refinamento condicionado à família selecionada na primeira grade.
    if first[0].startswith('bank'): EST.update(bank3=3.,bank12=12.)
    if first[1].startswith('inv'): CTL.update(inv025=.25,inv085=.85)
    done=set(zip(initial.estimator,initial.controller))
    extra=evaluate(list(EST),list(CTL),'train',done) if len(done)<len(EST)*len(CTL) else initial.iloc[:0]
    train=pd.concat([initial,extra]); ranks=rank(train)
    winner=ranks.index[0]
    lock=dict(baseline=list(base),stage1=list(first),winner=list(winner),estimators=EST,controllers=CTL,
              rule='lexicographic worst ratio, sum of ratios, dataframe order',ntrain=12,ntest=40)
    (D/'selection.json').write_text(json.dumps(lock,indent=2))
    ranks.to_csv(D/'train_rank.csv')
    test=evaluate(list(EST),list(CTL),'holdout',set())
    pd.concat([train,test]).to_csv(D/'episodes.csv',index=False)
    for name,pair in [('baseline',base),('winner',winner)]:
        _,logs=simulate(*pair,episodes('holdout'),trace=True)
        pd.DataFrame(logs,columns='time_min seed setpoint pH_true pH_meas_delay Wb_true Wb_hat q2_true q2_hat q3'.split()).to_csv(D/f'trace_{name}.csv',index=False)
    print(lock)
    print(rank(test).to_string())
    print(nominal())


if __name__=='__main__':run()
