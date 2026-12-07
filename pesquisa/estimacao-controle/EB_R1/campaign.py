"""Matched EB experiment. Run from any directory with Python, NumPy, SciPy, and cc."""
from pathlib import Path
import csv
import ctypes
from itertools import product
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from numpy.ctypeslib import ndpointer
from scipy.integrate import solve_ivp

import model
import tempfile

DIR = Path(__file__).resolve().parent
SO = DIR / 'kernel.so'
LIB = None
BASE = model.BASE.copy()
REF = float(model.fraction(BASE))
ONES = np.ones(3)
LAW_NAMES = ['fixo','gradiente']
SCENARIOS = ['nominal','benzeno','reciclo','cinetica','reciclo20','reciclo35']
Q = np.diag(64*np.array([1.e-7,2.e-6,2.e-6,1.e-7,.0036]))
IDENT = np.eye(5)
A = np.array([[0,1,1,1], [1,0,1,2]],float)
PROJECTION = np.eye(4)-A.T @ np.linalg.solve(A@A.T,A)
SEEDS = list(range(271126,271138)) # Test set, chosen before inspecting the results.
CONFIGS = [('fixo','PI'),('banco','PI'),('projetado','PI'),
           ('banco','media_acoes'),('projetado','media_acoes'),
           ('banco','regret'),('projetado','regret')]
def initialize():
    global LIB
    LIB = ctypes.CDLL(str(SO))
    d = ndpointer(dtype='float64', flags='C_CONTIGUOUS')
    c = ctypes
    LIB.eb_initialize.argtypes = [c.c_double]
    LIB.eb_initialize(model.TNOM)
    LIB.eb_step.argtypes = [d,d,c.c_int,d,c.c_int,d]
    LIB.eb_forecast.argtypes = [d,d,c.c_int,d,d]
    LIB.eb_input_factor.argtypes = [d,d,c.c_int,d,d]
    LIB.eb_costs.argtypes = [d,d,c.c_int,c.c_int,d,c.c_int,c.c_double,c.c_double,d]
def plant_step(x,u,law,kin):
    xp=np.empty(5)
    LIB.eb_step(x,u,law,kin,16,xp)
    return xp
def pi_control(error, integ, prev):
    kp,ti=20.853744159871113,.125
    integ+=kp*model.DT/ti*error
    sig=1-np.log(2)/np.log(50)+kp*error+integ
    raw=2*np.exp(np.log(50)*(np.clip(sig,0,1)-1))
    val=np.clip(raw,max(.04,prev-.12),min(2.,prev+.12))
    return val, integ+1+np.log(val/2)/np.log(50)-sig
def action(x,w,current_u,prev,ctrl,integ):
    est=sum(p*model.fraction(value) for p,value in zip(w,x))
    if ctrl=='PI':
        return pi_control(REF-est,integ,prev)
    actions=np.clip(prev+np.array([-.12,-.08,-.04,-.02,0,.02,.04,.08,.12]),.04,2.)
    costs=np.empty((len(w),len(actions)))
    for m in range(len(w)):
        LIB.eb_costs(x[m],current_u,m,16,actions,len(actions),prev,REF,costs[m])
    if ctrl=='media_acoes':
        flow=float(w@actions[np.argmin(costs,axis=1)])
    else:
        regret=costs-costs.min(axis=1)[:,None]
        score=(w[:,None]*regret).max(axis=0)
        flow=actions[np.argmin(score)]
    return flow,integ
def episode(task):
    plant_law,scenario,seed,obs,ctrl=task
    rng=np.random.default_rng(seed+SCENARIOS.index(scenario)*100000)
    noise=rng.standard_normal((400,8))
    truth=BASE.copy()
    x=np.tile(BASE+[.006,.22,-.12,.04,1.5], (1 if obs in ('fixo','informado') else 2,1))
    w=np.full(len(x),1/len(x));p=np.tile(np.diag(np.array([.015,.35,.18,.06,2.])**2),(len(x),1,1))
    integ=0.;prev=1.;records=[];turnovers=0.;terminated=False;previous_law=None
    for k,n in enumerate(noise):
        u=model.U0.copy(); kin=ONES
        if k>=200:
            if scenario in ('reciclo','reciclo20','reciclo35'):
                u[2]*={'reciclo':.50,'reciclo20':.80,'reciclo35':.65}[scenario]
            if scenario=='benzeno': u[1]*=1.5
            if scenario=='cinetica': kin=np.array([1.25,.9,1.1])
        law_control=ctrl
        if ctrl=='regime':
            law_control='regret' if u[2]<.75*model.F0[2] else 'PI'
        if ctrl=='regime_modelo':
            # The recycle target loses local stability only on the fixed-duty model.
            law_control='regret' if u[2]<.75*model.F0[2] and w[0]>.5 else 'PI'
            if previous_law=='regret' and law_control=='PI':
                error=REF-sum(p*model.fraction(v) for p,v in zip(w,x))
                issued=1+np.log(prev/2)/np.log(50)
                s0=1-np.log(2)/np.log(50)
                kp=20.853744159871113
                integ=issued-s0-kp*error*(1+model.DT/.125)
        previous_law=law_control
        flow,integ=action(x,w,u,prev,law_control,integ)
        du=abs(flow-prev);prev=flow
        u[0]*=flow
        amp=3 if k>=200 and scenario=='cinetica' else 1
        ua=u.copy();ua[:4]*=1.+.01*amp*n[:4];ua[4:]+=.2*amp*n[4:7]
        ua[0]=np.clip(ua[0],.04*model.F0[0],2*model.F0[0])
        truth=plant_step(truth,ua,plant_law,kin)
        if not np.all(np.isfinite(truth)) or not (0<truth[4]<220):
            terminated=True;break
        y=truth[4]+1.5*n[7]
        available=not (scenario=='cinetica' and 220<=k<240)
        loglike=np.zeros(len(x));turnovers+=model.DT*sum(u[:3])/model.V
        for m in range(len(x)):
            mode = plant_law if obs=='informado' else m
            xp=np.empty(5);f=np.empty((5,5))
            LIB.eb_forecast(x[m],u,mode,xp,f)
            process=Q
            if obs in ('posto2','completo'):
                # Singular vectors are computed in dimensionless state coordinates.
                g=np.empty((5,7));LIB.eb_input_factor(x[m],u,mode,xp,g)
                if obs=='posto2':
                    left,sigma,_=np.linalg.svd(g/model.XS[:,None],full_matrices=False)
                    g=(left[:,:2]*sigma[:2])*model.XS[:,None]
                process=Q/64+g@g.T
            pr=f@p[m]@f.T+process
            if available:
                variance=pr[-1,-1]+2.25
                innovation=y-xp[-1]
                gain=pr[:,-1]/variance
                if obs in ('projetado','posto2','completo'): gain[:4]=(1-np.exp(-turnovers))*PROJECTION@gain[:4]
                xp+=gain*innovation
                transform=IDENT.copy();transform[:,-1]-=gain
                pr=transform@pr@transform.T+2.25*np.outer(gain,gain)
                loglike[m]=-.5*(np.log(variance)+innovation**2/variance)
            xp[:4]=np.maximum(xp[:4],1.e-7)
            if not np.all(np.isfinite(xp)) or not (0<xp[4]<300): terminated=True;break
            x[m]=xp;p[m]=pr
        if terminated: break
        if len(w)>1 and available:
            # Sticky Markov prior, floor on model weights for numerical continuity.
            logp=np.log(.995*w+.005*(1-w))+loglike
            w=np.exp(logp-max(logp));w/=sum(w)
        val=model.fraction(truth)
        xeb=sum(w[m]*model.fraction(v) for m,v in enumerate(x))
        records.append([abs(val-REF), (val-xeb)**2, truth[4], du])
    result=dict(law=LAW_NAMES[plant_law],scenario=scenario,seed=seed,observer=obs,
                controller=ctrl,steps=len(records),complete=int(len(records)==400))
    fields=['iae','rmse','iae_post','rmse_post','tmin','tmax','valve_tv']
    if len(records)==400:
        a=np.array(records)
        vals=[a[:,0].sum()*model.DT,np.sqrt(a[:,1].mean()),a[200:,0].sum()*model.DT,
              np.sqrt(a[200:,1].mean()),a[:,2].min(),a[:,2].max(),a[:,3].sum()]
    else: vals=[None]*len(fields)
    result.update(zip(fields,vals))
    return result
def check():
    for law in [0,1]:
        for factor in [.65,1.23]:
            u=model.U0.copy();u[0]*=factor
            x=BASE+np.array([.005,-.11,.04,.009,2])
            def reference(t,s):
                cmd=u.copy()
                if law: cmd[3]*=max(0,(s[4]-140.85)/(model.TNOM-140.85))
                return model.rhs(s,cmd)
            s=solve_ivp(reference,[0,model.DT],x,method='DOP853',atol=1e-12,rtol=1e-12).y[:,-1]
            delta=np.max(np.abs(s-plant_step(x,u,law,ONES)))
            assert delta < 2e-6, delta
if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=DIR) as temp:
        path=Path(temp)/'kernel.so'
        subprocess.run(['cc','-O3','-fPIC','-shared',str(DIR/'kernel.c'),'-lm','-o',str(path)],check=True)
        os.replace(path,SO)
    initialize();check()
    smoke='--smoke' in sys.argv
    seeds=SEEDS[:1] if smoke else SEEDS
    tasks=[(law,s,seed,ob,co) for law,s,seed in product(range(2),SCENARIOS[:4],seeds)
           for ob,co in CONFIGS]
    extra='--extra' in sys.argv
    if extra:
        configs = [('informado','PI'),('posto2','PI'),('posto2','media_acoes'),('posto2','regret'),('completo','regret')]
        tasks=[(law,s,seed,ob,co) for law,s,seed in product(range(2),SCENARIOS[:4],seeds)
               for ob,co in configs if not (law==0 and ob=='informado')]
    confirmation='--confirm' in sys.argv
    if confirmation:
        configs=[('informado','PI'),('posto2','PI'),('posto2','regret'),('posto2','regime')]
        tasks=[(law,s,seed,ob,co) for law,s,seed in product(range(2),SCENARIOS,range(880731,880755))
               for ob,co in configs]
    final='--final' in sys.argv
    if final:
        configs=[('informado','PI'),('posto2','regime'),('posto2','regime_modelo')]
        tasks=[(law,s,seed,ob,co) for law,s,seed in product(range(2),SCENARIOS,range(3987715,3987739))
               for ob,co in configs]
    with ProcessPoolExecutor(max_workers=int(os.getenv('EB_WORKERS','4')),initializer=initialize) as pool:
        results=pool.map(episode,tasks,chunksize=1)
        with (DIR/('final.csv' if final else ('confirm.csv' if confirmation else ('extra.csv' if extra else ('smoke.csv' if smoke else 'episodes.csv'))))).open('w',newline='') as file:
            for k,res in enumerate(results):
                if k==0:
                    writer=csv.DictWriter(file,fieldnames=res.keys());writer.writeheader()
                writer.writerow(res);file.flush()
    print(f'{len(tasks)} simulated episodes')
