"""Closed-loop comparison on the original imperial balances in modeloCT.m (2019).
Usage: OPENBLAS_NUM_THREADS=1 python pg_blocos.py ; requires numpy, scipy, pandas.
"""
from pathlib import Path
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
import itertools
import numpy as np
import pandas as pd
from scipy.optimize import root
from scipy.integrate import solve_ivp
from time import perf_counter
OUT=Path(__file__).resolve().parent
DT=.015
V=500/7.484
VJ=38.85
UNIT=.45359237/.028316846592  # lbmol/ft3 to mol/L
FA,FB,FM=80.,1000.,100.
F=FA/.923+FB/3.45+FM/1.54
D=F/V
FEED_CP=FA*35+FB*18+FM*19.5
CINF=np.array([FA,FB,FM])/F
SIG=np.array([1.,.7])  # degrees F
EPS=np.array([1e-6,.002,.002,.0001])
Q=np.array([.000009**2,.018**2,.018**2,.004**2])
R=np.diag(SIG**2)
METHODS=[("termico_fixo",False),("termico_calor",True)]

def rhs(z,u,theta):
    # Invariants initialized at nominal steady state and constant feeds make this exact.
    c,t,j=np.moveaxis(z,-1,0)
    a,b,m=CINF[0]-c,CINF[1]-c,CINF[2]
    q=u*18*(60-t)*(-np.expm1(-16000/(18*u)))
    rr=16.96e12*np.exp(-32400/(1.987*(t+460)))*a
    capacity=V*(35*a+18*b+46*c+19.5*m)
    return np.stack([rr-D*c,(q-FEED_CP*(t-75)+36000*theta*rr*V)/capacity,(u*18*(60-j)-q)/(3.45*18*VJ)],axis=-1)

def step(z,u,theta,h=DT):
    k1=rhs(z,u,theta)
    k2=rhs(z+.5*h*k1,u,theta)
    k3=rhs(z+.5*h*k2,u,theta)
    k4=rhs(z+h*k3,u,theta)
    return z+(h/6)*(k1+2*k2+2*k3+k4)

def propagate(z,u):
    pred=z.copy()
    pred[...,:3]=step(z[...,:3],u,z[...,3])
    return pred

def filter_step(z,cov,u,y,adaptive,likelihood=False):
    # The fixed-heat arm has exactly zero prior and process variance in theta.
    pred=propagate(z,u)
    perturbed=z[:,None,:]+np.diag(EPS)
    mat=(propagate(perturbed,u[:,None])-pred[:,None,:])/EPS[None,:,None]
    jac=mat.swapaxes(-1,-2)
    cov=jac@cov@mat+np.diag(Q)[None,:,:]
    cov[~adaptive,3,3]=0
    s=cov[:,1:3,1:3]+R[None,:,:]
    gain=np.linalg.solve(s,cov[:,1:3,:]).swapaxes(-1,-2)
    z=pred+(gain@(y-pred[:,1:3])[:,:,None])[:,:,0]
    # Bound theta only far outside the plant scenarios.
    z[:,3]=np.clip(z[:,3],.65,1.35)
    eye=np.broadcast_to(np.eye(4),(len(z),4,4)).copy()
    eye[:,:,1:3]-=gain
    cov=eye@cov@eye.swapaxes(-1,-2)+gain@R@gain.swapaxes(-1,-2)
    if likelihood:
        innov=y-pred[:,1:3]
        ll=-.5*(np.linalg.slogdet(s)[1]+(innov[:,:,None].swapaxes(-1,-2)@np.linalg.solve(s,innov[:,:,None]))[:,0,0])
        return z,cov,ll
    return z,cov

def candidate_cost(z,prev,ref,rank2):
    # Identical candidate FIRST actions; extra basis in second half (a,b) expands the horizon.
    # The grid includes every rank-one candidate as b=0. Setpoint is held at its current value.
    a,b=np.array(list(itertools.product([-180.,-90.,0.,90.,180.],[0.,-180.,180.]))).T
    u1=np.clip(prev[:,None]+a,50,3000)
    u2=np.clip(u1+b,50,3000)
    x=np.broadcast_to(z[:,None,:3],(*u1.shape,3)).copy()
    theta=z[:,3,None]
    cost=.04*((u1-prev[:,None])/180)**2+.04*((u2-u1)/180)**2
    worst=np.zeros_like(u1)
    for k in range(16):
        u=u1 if k<8 else u2
        x=step(x,u,theta,h=DT*1.5)
        worst=np.maximum(worst,x[:,:,1]-160.)
        cost+=((x[:,:,0]-ref[:,None])/(.06*BASE[0]))**2
    cost+=300*worst**2
    # Rule only depends on architecture and causal estimate.
    cost[(~rank2[:,None])&(b[None,:]!=0)]=np.inf
    return u1,cost

def choose(z,prev,ref,rank2):
    commands, costs=candidate_cost(z,prev,ref,rank2)
    return commands[np.arange(len(z)),np.argmin(costs,axis=1)]

BASE=root(lambda x:rhs(x,1000.,1.),[.143,138.5,106.2],tol=1e-11).x

def validate():
    assert np.max(np.abs(rhs(BASE,1000.,1.)))<1e-8
    for u,theta in [(500.,1.05),(1300.,.95)]:
        independent=solve_ivp(lambda t,x:rhs(x,u,theta),(0,DT),BASE,rtol=1e-12,atol=1e-13).y[:,-1]
        actual=BASE.copy()
        for _ in range(3):actual=step(actual,u,theta,h=DT/3)
        assert np.max(np.abs(actual-independent))<1e-6
    # Check against an independently written six-state RHS for non-equilibrium cases.
    for cc,t,j,u,theta in [(.13,140.,103.,1200.,.95),(.11,130.,120.,900.,1.07),(.15,148.,118.,400.,1.02)]:
        z=np.array([cc,t,j])
        full=np.array([FA/F-cc,FB/F-cc,cc,FM/F,t,j])
        ca,cb,c,cm,tt,tj=full
        heat_capacity=(35*ca+18*cb+46*c+19.5*cm)*(500/7.484)
        reaction=16.96e12*np.exp(-32400/(1.987*(tt+460)))*ca
        heat=u*18*(60-tt)*(1-np.exp(-16000/(18*u)))
        deriv=np.array([(FA-F*ca)/V-reaction,(FB-F*cb)/V-reaction,reaction-F*c/V,
            (FM-F*cm)/V,(heat-(35*FA+18*FB+19.5*FM)*(tt-75)+36000*theta*reaction*V)/heat_capacity,
            (u*18*(60-tj)-heat)/(3.45*18*38.85)])
        compact=rhs(z,u,theta)
        assert np.max(abs(compact-deriv[[2,4,5]]))<1e-10
        assert abs(deriv[0]+deriv[2])+abs(deriv[1]+deriv[2])+abs(deriv[3])<1e-10
    return BASE

def run():
    validate()
    seedlist=np.arange(701,717)
    scenarios={"servo_positivo_6":(.06,1.),"servo_negativo_6_calor_mais5":(-.06,1.05),"servo_positivo_18_calor_menos5":(.18,.95),"regulatorio_calor_mais5":(0.,1.05)}
    keys=list(itertools.product(list(scenarios),seedlist,[False,True],[False,True]))
    ds=pd.DataFrame(keys,columns=["cenario","semente","adapta_calor","dois_blocos"])
    n=len(ds)
    rank2=ds.dois_blocos.to_numpy()
    adaptive=ds.adapta_calor.to_numpy()
    z=np.tile(np.r_[BASE,1.],(n,1))
    x=z[:,:3].copy()
    P=np.tile(np.diag([.0002**2,.6**2,.5**2,.035**2]),(n,1,1))
    P[~adaptive,3,3]=0
    u=np.full(n,1000.)
    steps=120
    # Using same noise histories across scenarios and all controller/observer variants.
    noise=np.stack([np.random.default_rng(int(seed)).normal(size=(steps,2)) for seed in seedlist])
    seedids=ds.semente.to_numpy()-seedlist[0]
    sp=np.array([scenarios[s][0] for s in ds.cenario])
    amp=np.array([scenarios[s][1] for s in ds.cenario])
    err_est=np.zeros(n)
    iae=np.zeros(n)
    tv=np.zeros(n)
    peak=np.full(n,BASE[1])
    heat_start=24  # .36 h
    ref_start=36   # .54 h
    for k in range(steps):
        theta=np.where(k>=heat_start,amp,1.)
        target=BASE[0]*(1+(k>=ref_start)*sp)
        if k%3==0:
            new=choose(z,u,target,rank2)
            tv+=np.abs(new-u)
            u=new
        for _ in range(3):
            x=step(x,u,theta,h=DT/3)
            peak=np.maximum(peak,x[:,1])
        sensor=x[:,1:3]+SIG*noise[seedids,k,:]
        z,P=filter_step(z,P,u,sensor,adaptive)
        err_est+=(UNIT*(z[:,0]-x[:,0]))**2
        iae+=np.abs(UNIT*(target-x[:,0]))*DT
    ds["IAE"]=iae
    ds["RMSE"]=np.sqrt(err_est/steps)
    ds["TV"]=tv
    ds["pico_F"]=peak
    ds["excesso_160F"]=peak>160
    ds["theta_final"]=z[:,3]
    ds.to_csv(OUT/"blocos_episodios.csv",index=False)
    ref=ds[(~ds.adapta_calor)&(~ds.dois_blocos)]
    merged=ds.merge(ref[["cenario","semente","IAE","RMSE","TV"]],on=["cenario","semente"],suffixes=("","_ref"))
    rows=[]
    for sub,all_rows in [("todos",merged)]+list(merged.groupby("cenario")):
        for (ae,ctrl),group in all_rows.groupby(["adapta_calor","dois_blocos"]):
            values=group[["IAE","RMSE","TV"]].to_numpy()
            base=group[["IAE_ref","RMSE_ref","TV_ref"]].to_numpy()
            med=np.median(values,axis=0)
            # Use a ratio of sums if the reference deliberately has zero valve movement.
            ratio=np.divide(values.sum(axis=0),base.sum(axis=0),out=np.full(3,np.nan),where=base.sum(axis=0)>0)
            wins=np.all(values[:,:2]<base[:,:2],axis=1).sum()
            rows.append((sub,ae,ctrl,len(group),wins,*med,*ratio,int(group.excesso_160F.sum()),group.pico_F.max()))
    summary=pd.DataFrame(rows,columns=["cenario","adapta_calor","dois_blocos","n","vitorias_conjuntas","IAE_med","RMSE_med","TV_med","IAE_rel_soma","RMSE_rel_soma","TV_rel_soma","excessos","pior_pico_F"])
    summary.to_csv(OUT/"blocos_resumo.csv",index=False)
    print(summary.to_string(index=False))

if __name__=="__main__":
    start=perf_counter()
    run()
    print("Segundos totais",perf_counter()-start)
