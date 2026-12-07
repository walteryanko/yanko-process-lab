"""Reproduce Long et al. (2004), Fig. 2, then search estimator/controller pairs.

Requires numpy and pandas, a C++17 compiler and POSIX. All results next to this script.
python campanha.py nominal ; python campanha.py develop ; python campanha.py test
"""
import argparse
import ctypes
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DT, N, U0 = .002, 350, 181.
tmp = tempfile.TemporaryDirectory()
lib = Path(tmp.name)/'predict.so'
subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O3','-shared','-fPIC',str(ROOT/'mpc.cpp'),'-o',str(lib)],check=True)
optimize = ctypes.CDLL(str(lib)).optimize
optimize.argtypes = [ctypes.c_double]*8
optimize.restype = ctypes.c_double

# Controller tuples are (distributed-error weight, move weight, low-pass offset weight).
C_COARSE = {'terminal':(0.,0.,1.), 'traj':(1.,0.,.4), 'traj_move':(1.,.025,.4)}
E_COARSE = {'OL':0., 'EKF2':0., 'EKF3':.14}
CASES = ['ruido', 'cinetica', 'alimentacao']

def equilibrium(u, feed, k1, k2, k3):
    a = 2*u*feed/(k1+u+np.sqrt((k1+u)**2+4*k3*u*feed))
    return np.array([a,k1*a/(k2+u)])

def implicit(x,u):
    a,b,feed = x
    c=1+DT*(50+u)
    rhs=a+DT*u*feed
    a1=2*rhs/(c+np.sqrt(c*c+4*DT*10*rhs))
    d=1+DT*(100+u)
    return np.array([a1,(b+DT*50*a1)/d,feed])

def jacobian(x,u):
    # Jacobian of the implicit step, evaluated at the predicted state.
    arow=np.array([1.,0.,DT*u])/(1+DT*(50+u+20*x[0]))
    brow=(np.array([0.,1.,0.])+DT*50*arow)/(1+DT*(100+u))
    return np.array([arow,brow,[0.,0.,1.]])

def true_step(x,u,feed,constants):
    # RK4, 4 substeps of the continuous balances, independently of estimator discretization.
    a,b=x
    k1,k2,k3=constants
    def rates(a,b):
        return (u*(feed-a)-k1*a-k3*a*a,k1*a-(u+k2)*b)
    h=DT/4
    for j in range(4):
        a1,b1=rates(a,b)
        a2,b2=rates(a+h*a1/2,b+h*b1/2)
        a3,b3=rates(a+h*a2/2,b+h*b2/2)
        a4,b4=rates(a+h*a3,b+h*b3)
        a+=h*(a1+2*a2+2*a3+a4)/6
        b+=h*(b1+2*b2+2*b3+b4)/6
    return np.array([a,b])

def inputs(seed,case):
    rng=np.random.default_rng(seed)
    ref=np.r_[np.full(50,1.1),np.ones(200),np.full(100,.8)]
    feed=np.r_[np.full(100,10.),np.full(75,9.),np.full(175,7.)]
    constants=np.array([50.,100.,10.])
    noise=0.
    if case == 'patamar_longo':
        ref[50:] = 1.
        feed[:] = 10.
    elif case != 'nominal':
        noise={'ruido':.006,'cinetica':.012,'alimentacao':.020}[case]
        if case=='cinetica':
            constants*=1+rng.uniform(-.06,.06,3)
        if case=='alimentacao':
            feed[:100]+=rng.uniform(-.4,.4)
            event1,event2=rng.integers(88,113),rng.integers(155,195)
            feed[:event1]=feed[0]
            feed[event1:event2]=rng.uniform(8.5,9.7)
            feed[event2:]=rng.uniform(6.5,8.1)
            ref[50:250]=rng.uniform(.93,1.04)
            ref[250:]=rng.uniform(.74,.87)
    return ref,feed,constants,noise,rng.normal(0,noise,N)
    
def episode(seed,case,ename,cname,epar,cpar,trace=False,dtplant='rk4'):
    refs,feeds,kin,sigma,noise=inputs(seed,case)
    x=equilibrium(U0,feeds[0],*kin)
    est=np.r_[equilibrium(U0,10.,50.,100.,10.),10.]
    augmented=ename.startswith('EKF3')
    P=np.diag([.10**2,.02**2,(.30 if augmented else 0.)**2])
    Q=np.diag([.012**2,.002**2,epar**2 if augmented else 0.])
    R=max(.005,sigma)**2
    I=np.eye(3)
    prev=U0
    offset=0
    rows=[]
    t0=time.process_time()
    for t,(ref,feed,bnoise) in enumerate(zip(refs,feeds,noise)):
        y=x[1]+bnoise
        if ename!='OL':
            gain=P[:,1]/(P[1,1]+R)
            est=est+gain*(y-est[1])
            est[2]=np.clip(est[2],4.,15.)
            # Joseph form.
            L=I.copy(); L[:,1]-=gain
            P=L@P@L.T+np.outer(gain,gain)*R
        weight,move,alpha=cpar
        offset=(1-alpha)*offset+alpha*(y-est[1])
        u=optimize(*est,offset,ref,prev,weight,move)
        rows.append((t*DT,x[0],x[1],est[0],est[1],est[2],u,prev,ref,feed))
        xnext=true_step(x,u,feed,kin) if dtplant=='rk4' else implicit([*x,feed],u)[:2]
        est=implicit(est,u)
        if ename!='OL':
            F=jacobian(est,u)
            P=F@P@F.T+Q
        prev=u; x=xnext
    cpu=(time.process_time()-t0)/N*1e3
    arr=np.array(rows)
    iae=DT*np.abs(arr[:,2]-arr[:,8]).sum()
    err=arr[:,1]-arr[:,3]
    metrics=dict(seed=seed, scenario=case,estimator=ename,controller=cname,RMSE=np.mean(err**2)**.5,
                 IAE=iae,TV=np.abs(arr[:,6]-arr[:,7]).sum(),CPU_ms_step=cpu)
    if trace:
        traj=pd.DataFrame(rows,columns='time_h Ca Cb Ca_hat Cb_hat feed_hat u u_prev ref feed'.split())
        return metrics,traj
    return metrics

def score(df):
    group=df.groupby(['estimator','controller'])[['RMSE','IAE']].mean()
    ratios=group/group.loc[('OL','terminal')]
    return group.assign(R_E=ratios.RMSE,R_C=ratios.IAE,worst=ratios.max(axis=1),
                        tie=ratios.mean(axis=1)).sort_values(['worst','tie'])

def runblock(phase,seeds,Es,Cs):
    rows=[]
    for (en,ep),(cn,cp),scenario,seed in itertools.product(Es.items(),Cs.items(),CASES,seeds):
        rows.append(dict(phase=phase,**episode(seed,scenario,en,cn,ep,cp)))
    return pd.DataFrame(rows)

def nominal(Es,Cs):
    d=pd.read_csv(ROOT/'fonte_fig2.csv').iloc[:-1]
    rows=[]
    for algo in ['global','local']:
        vals=d['b_'+algo]
        rows.append(dict(origin='fonte_fig2_'+algo,IAE=(d.reference-vals).abs().sum()*DT,
                         peak=vals.max(),end=vals.iloc[-1]))
    for en,cn in [('OL','terminal')]+[(e,c) for e,c in itertools.product(Es,Cs) if (e,c)!=('OL','terminal')]:
        for plant in (['rk4','implicit'] if (en,cn)==('OL','terminal') else ['rk4']):
            met,tr=episode(0,'nominal',en,cn,Es[en],Cs[cn],trace=True,dtplant=plant)
            rows.append(dict(origin='repro_'+en+'_'+cn+'_'+plant,IAE=met['IAE'],RMSE=met['RMSE'],
                             peak=tr.Cb.max(),end=tr.Cb.iloc[-1],RMSE_vs_figure=np.mean((d.b_global-tr.Cb)**2)**.5))
            tr.to_csv(ROOT/f'nominal_{en}_{cn}_{plant}.csv',index=False)
    pd.DataFrame(rows).to_csv(ROOT/'fonte_comparada.csv',index=False)

if __name__=='__main__':
    mode=argparse.ArgumentParser()
    mode.add_argument('phase',choices=['nominal','develop','test'])
    phase=mode.parse_args().phase
    if phase=='nominal':
        nominal({'OL':0.},{'terminal':C_COARSE['terminal']})
    elif phase=='develop':
        train=runblock('train',range(3),E_COARSE,C_COARSE)
        train.to_csv(ROOT/'train.csv',index=False)
        ranking=score(train); ranking.to_csv(ROOT/'ranking_train.csv')
        ewin,cwin=ranking.index[0]
        # Local refinement of the best family on fresh development episodes.
        es={'OL':0., ewin:E_COARSE[ewin]}
        if ewin=='EKF3':
            es.update({'EKF3_q07':.07,'EKF3_q28':.28})
        cs={'terminal':C_COARSE['terminal'],cwin:C_COARSE[cwin]}
        w,m,alpha=C_COARSE[cwin]
        cs.update({cwin+'_light':(w*.5,m*.5,max(.15,alpha*.65)),
                   cwin+'_strong':(max(.35,2*w),max(.005,2*m),min(1.,1.5*alpha))})
        tune=runblock('refine',range(100,103),es,cs)
        tune.to_csv(ROOT/'refine.csv',index=False)
        ranking=score(tune); ranking.to_csv(ROOT/'ranking_refine.csv')
        e,c=ranking.index[0]
        lock=dict(estimator=e,controller=c,e_params=es[e],c_params=cs[c],
                  train_family=[ewin,cwin],holdout_seeds=list(range(1000,1012)))
        (ROOT/'selecao.json').write_text(json.dumps(lock,indent=2))
        print(lock)
    else:
        lock=json.loads((ROOT/'selecao.json').read_text())
        es={**E_COARSE,lock['estimator']:lock['e_params']}
        cs={**C_COARSE,lock['controller']:lock['c_params']}
        test=runblock('test',lock['holdout_seeds'],es,cs)
        test.to_csv(ROOT/'test.csv',index=False)
        score(test).to_csv(ROOT/'ranking_test_diagnostico.csv')
        pd.concat([pd.read_csv(ROOT/'train.csv'),pd.read_csv(ROOT/'refine.csv'),test]).to_csv(ROOT/'episodios.csv',index=False)
        nominal({'OL':0., lock['estimator']:lock['e_params']},
                {'terminal':C_COARSE['terminal'],lock['controller']:lock['c_params']})
        print(score(test).to_string())
