"""Reproducible independent APMonitor Arrhenius CSTR campaign. Python 3, NumPy, SciPy."""
from __future__ import annotations
import argparse, csv, json, math, platform, time
from pathlib import Path
from functools import lru_cache
import numpy as np
import scipy
from scipy.linalg import expm, solve_discrete_are
from scipy.optimize import brentq

OUT = Path(__file__).resolve().parent
DT, END = .05, 10
H = 50000/(1000*.239)
U = 50000/(100*1000*.239)
N = round(END/DT)
R = .15**2
EST = ['LKF-load','EKF','EKF-heat','EKF-feed']
CTRL = ['PI-source','PI-fast','INV-6','INV-12']
SCEN = ['servo','feedT','feedC','combined']
BASE = ('LKF-load','PI-source')
DEV = [11,23,37,41,59]
TEST = [103,107,127,137,149,163,181,191,211,227,239,257]
COLUMNS = ['phase','scenario','seed','estimator','controller','rmse','iae','tv','sat_fraction','above_400_min','max_T','post_sp_peak','feed_peak','final_jacket','iae_measured','us_step']

def rate(T):
    return 7.2e10*math.exp(-8750/T)

def equilibrium(T):
    c=1/(1+rate(T))
    return c, T-(350-T+H*rate(T)*c)/U

CS,US = equilibrium(340)

def dyn(c,T,u,tf,cf,g):
    r=rate(T)*c
    return cf-c-r, tf-T+H*r+U*g*(u-T)

def step(c,T,u,tf=350.,cf=1.,g=1.,duration=DT,sub=2):
    h=duration/sub
    for i in range(sub):
        a,b=dyn(c,T,u,tf,cf,g)
        d,e=dyn(c+h*a/2,T+h*b/2,u,tf,cf,g)
        f,j=dyn(c+h*d/2,T+h*e/2,u,tf,cf,g)
        p,q=dyn(c+h*f,T+h*j,u,tf,cf,g)
        c += h*(a+2*d+2*f+p)/6
        T += h*(b+2*e+2*j+q)/6
    return c,T

@lru_cache(None)
def linear_filter(sd):
    k=rate(340); kt=k*8750/340**2*CS
    F=np.array([[-1-k,-kt,0,0],[H*k,H*kt-1-U,U,U],[0,0,0,0],[0,0,0,0]])
    D=expm(F*DT)
    A,B=D[:3,:3],D[:3,3]
    C=np.array([[0.,1,0]])
    Q=np.diag([.0008**2,.035**2,sd**2])
    P=solve_discrete_are(A.T,C.T,Q,np.array([[R]]))
    G=P[:,1]/(P[1,1]+R)
    return A,B,G

def design(seed, scenario, source=False):
    rng=np.random.default_rng(seed)
    amp,amp2,sgn,g0,c0 = rng.uniform(.72,1.23),rng.uniform(.72,1.23),rng.choice([-1,1]),rng.uniform(.88,.96),rng.normal(0,.014)
    y_noise=rng.normal(0,.15,N)
    if source:
        amp=amp2=1.;sgn=1; c0=0.
    if scenario=='stress':
        amp *= 1.35; amp2 *= 1.35
    t=np.arange(N)*DT
    ref=np.full(N,340.); tf=np.full(N,350.); cf=np.ones(N); ua=np.ones(N)
    if scenario in ('servo','combined','stress'): ref[t>=1] += sgn*5*amp
    if scenario=='servo' and not source: ref[t>=6] -= sgn*8*amp2
    if scenario=='feedT': tf[t>=1] += 15*amp
    if scenario=='feedC': cf[t>=1] += sgn*.20*amp
    if scenario=='combined':
        tf[t>=5] += 15*amp2
        if not source: cf[t>=6.5] -= sgn*.1*amp
    if scenario=='stress':
        ua[t>=2]=g0; tf[t>=4] += 15*amp2; cf[t>=6] += sgn*.22*amp
    return ref,tf,cf,ua,y_noise,c0

def est_init(name):
    x=np.array([CS,340.,0.])
    if name.startswith('LKF'):
        sd=float(name.split(':')[1]) if ':' in name else .5
        return x,linear_filter(sd)
    if name=='EKF': s=0.
    elif name.startswith('EKF-feed'): s=.05
    else: s=1.
    return x,np.diag([.025**2,.15**2,s**2])

def ekf_forecast(x,P,name,u):
    c,T,b=x
    is_feed=name.startswith('EKF-feed')
    d=not is_feed and name!='EKF'
    sd=float(name.split(':')[1]) if ':' in name else (.012 if is_feed else (.5 if d else 0))
    k=rate(T); kt=k*8750/T**2*c
    J=np.array([[-1-k,-kt,float(is_feed)],[H*k,H*kt-1-U,U*float(d)],[0.,0.,0.]])
    F0=J*DT
    F=np.eye(3)+F0+.5*(F0@F0)
    x[0],x[1]=step(c,T,u+float(d)*b,350.,1+float(is_feed)*b)
    P=F@P@F.T+np.diag([.0008**2,.035**2,sd**2])
    return P

class Mixture:
    """Parallel EKF branches with a Markov prior and innovation likelihoods."""
    def __init__(self, name):
        self.stay = 1.-float(name.split(':')[1])
        self.names = ['EKF-heat','EKF-feed','EKF']
        pairs=[est_init(branch) for branch in self.names]
        self.x=np.array([q[0] for q in pairs])
        self.p=[q[1] for q in pairs]
        self.weights=np.full(3,1./3)

    def correct(self, y):
        prior=self.weights*self.stay+(1-self.weights)*(1-self.stay)/2
        logw=np.log(prior)
        for i in range(3):
            x,p=self.x[i],self.p[i]
            residual=y-x[1]; variance=p[1,1]+R
            logw[i]-=.5*(math.log(variance)+residual**2/variance)
            gain=p[:,1]/variance
            x+=gain*residual
            self.p[i]=p-np.outer(gain,p[1,:])
        self.weights=np.exp(logw-np.max(logw)); self.weights/=self.weights.sum()
        out=self.weights@self.x
        # Only the thermal-load branch has an unmodeled input in K of jacket.
        out[2]=self.weights[0]*self.x[0,2]
        return out

    def forecast(self, jacket):
        for i,branch in enumerate(self.names):
            self.p[i]=ekf_forecast(self.x[i],self.p[i],branch,jacket)


def episode(est,ctrl,scenario,seed,source=False,trace=False,sub=4):
    ref,tf,cf,g,noise,c0=design(seed,scenario,source)
    mix=Mixture(est) if est.startswith("MIX") else None
    xhat,aux=est_init(est) if mix is None else (None,None)
    c,T=CS+c0,340.
    z=0.; u=US; sat=0; cost=0; rh=[]; tracks=[]; walls=[]
    sums=0.; iae=0.; iameas=0.; tv=0.; above=0.; mx=T; peak1=-1e6; peak2=-1e6
    for i in range(N):
        y=T+noise[i]
        t0=time.perf_counter_ns()
        if mix is not None:
            xhat=mix.correct(y)
        elif est.startswith('LKF'):
            A,B,G=aux
            xhat += G*(y-xhat[1])
        else:
            gain=aux[:,1]/(aux[1,1]+R)
            xhat += gain*(y-xhat[1])
            aux=aux-np.outer(gain,aux[1,:])
        ec=xhat[0]-c
        if ctrl.startswith('PI'):
            kp=4 if ctrl=='PI-source' else 8
            err=ref[i]-y
            zp=z+kp*DT*err/(4/3)
            raw=US+kp*err+zp
            un=min(350.,max(250.,raw))
            z=zp+(un-raw)
        else:
            # Input-output linearization for T, with a physical heat-release estimate.
            kp=float(ctrl.split('-')[1]); ki=.9*kp
            err=ref[i]-xhat[1]
            bias=xhat[2] if est.startswith(('LKF','EKF-heat','MIX')) else 0.
            nominal=xhat[1]-(350-xhat[1]+H*rate(xhat[1])*xhat[0])/U-bias
            zp=z+DT*err
            raw=nominal+(kp*err+ki*zp)/U
            un=min(350.,max(250.,raw))
            z=zp+(un-raw)*U/ki
        if mix is not None:
            mix.forecast(un)
        elif est.startswith('LKF'):
            origin=np.array([CS,340.,0.])
            xhat=origin+A@(xhat-origin)+B*(un-US)
        else:
            aux=ekf_forecast(xhat,aux,est,un)
        cost += time.perf_counter_ns()-t0
        cnext,Tnext=step(c,T,un,tf[i],cf[i],g[i],sub=sub)
        # Integrate |r_i - T| under ZOH reference by endpoint trapezoid.
        iae+=.5*DT*(abs(ref[i]-T)+abs(ref[i]-Tnext))
        iameas+=DT*abs(ref[i]-y)
        sums+=ec*ec; tv+=abs(un-u)
        sat+=int(un<=250.+1e-9 or un>=350.-1e-9)
        above+=DT*int(Tnext>400); mx=max(mx,Tnext)
        if 1<=i*DT<5: peak1=max(peak1,Tnext)
        if i*DT>=5: peak2=max(peak2,Tnext)
        if trace: tracks.append([i*DT,ref[i],c,c+ec,T,y,un,tf[i],cf[i],g[i]])
        u,c,T=un,cnext,Tnext
    metrics=[math.sqrt(sums/N),iae,tv,sat/N,above,mx,peak1,peak2,u,iameas,cost/(1000*N)]
    return (metrics,tracks) if trace else metrics

def save_csv(path,head,rows):
    with (OUT/path).open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(head);writer.writerows(rows)

def load_csv(path):
    with (OUT/path).open() as f: return list(csv.DictReader(f))

def run_grid(phase,grid,scenarios,seeds):
    return [[phase,sc,s,e,c,*episode(e,c,sc,s)] for e,c in grid for sc in scenarios for s in seeds]

def rank(rows):
    scores={}
    for row in rows:
        key=(row[3],row[4]); scores.setdefault(key,[]).append(row[5:7])
    m={k:np.mean(v,axis=0) for k,v in scores.items()}
    div=m[BASE]
    return sorted([(max(v/div),k,*v) for k,v in m.items()],key=lambda x:x[0])

def stage1():
    rows=run_grid('development',[(e,c) for e in EST for c in CTRL],SCEN,DEV)
    save_csv('development.csv',COLUMNS,rows)
    print(rank(rows)[:16])

def assembled():
    entries=load_csv('development.csv')
    rows=[[r[c] for c in COLUMNS[:5]]+[float(r[c]) for c in COLUMNS[5:]] for r in entries]
    return rows

def refine():
    rows=assembled()
    chosen=rank(rows)[0][1]; est,ctrl=chosen
    # Fixed neighborhood of coarse winner, chosen with development cases only.
    if est.startswith('EKF-feed'): es=[est,'EKF-feed:0.005','EKF-feed:0.025']
    elif est.startswith('EKF-heat'): es=[est,'EKF-heat:0.20','EKF-heat:1.0']
    elif est.startswith('LKF'): es=[est,'LKF-load:0.20','LKF-load:1.0']
    else: es=[est]
    cs=[ctrl]
    if ctrl.startswith('INV'):
        k=float(ctrl.split('-')[1]);cs+=[f'INV-{k*.75:g}',f'INV-{k*1.25:g}']
    grid=sorted(({(e,c) for e in es for c in cs}|{(e,c) for e in ['MIX:0.002','MIX:0.02'] for c in CTRL})-{tuple(r[3:5]) for r in rows})
    more=run_grid('refinement',grid,SCEN,DEV)
    save_csv('refinement.csv',COLUMNS,more)
    ranking=rank(rows+more); winner=list(ranking[0][1])
    (OUT/'frozen.json').write_text(json.dumps({'initial_winner':chosen,'winner':winner,'objective':'min max of ratios of mean episode RMSE and mean episode IAE to BASE (equally weighted scenarios)','coarse_grid':[EST,CTRL],'extra_grid':grid,'dev_seeds':DEV,'test_seeds':TEST},indent=2))
    save_csv('development_ranking.csv',['score','estimator','controller','rmse','iae'],[(v[0],*v[1],*v[2:]) for v in ranking])
    print(ranking[:4])

def validate():
    cfg=json.loads((OUT/'frozen.json').read_text());win=tuple(cfg['winner'])
    coarse={(e,c) for e in EST for c in CTRL}
    all_grid=coarse|set(map(tuple,cfg['extra_grid']))|{(win[0],BASE[1]),(BASE[0],win[1])}
    rows=run_grid('validation',sorted(all_grid),SCEN,TEST)
    stress=run_grid('stress',sorted({BASE,win,(win[0],BASE[1]),(BASE[0],win[1])}),['stress'],TEST)
    save_csv('validation.csv',COLUMNS,rows)
    save_csv('stress.csv',COLUMNS,stress)
    print('test ranking (diagnostic only)',rank(rows)[:5])
    from scipy.optimize import brentq
    cold=brentq(lambda temp: equilibrium(temp)[1]-300,321,327)
    src=[]
    for e,c in (BASE,win):
        for sc in ['servo','feedT','combined']:
            for s in range(10):
                ms,tr=episode(e,c,sc,s,source=True,trace=True)
                src.append(['source_case',sc,s,e,c,*ms])
                if s==0:
                    save_csv(f'trace_{sc}_{"reference" if (e,c)==BASE else "selected"}.csv',['t','reference','C','C_est','T','measurement','jacket','Tfeed','Cfeed','UA_ratio'],tr)
    save_csv('published_conditions.csv',COLUMNS,src)
    diffs=[np.abs(np.array(episode(*p,'combined',TEST[0],sub=4))[:2]-np.array(episode(*p,'combined',TEST[0],sub=8))[:2]).tolist() for p in (BASE,win)]
    (OUT/'verification.json').write_text(json.dumps({'cold_T':cold,'cold_C':equilibrium(cold)[0],'340_C':CS,'340_jacket':US,'fine_step_abs_diff_RMSE_IAE':diffs,'numpy':np.__version__,'scipy':scipy.__version__,'python':platform.python_version()},indent=2))
    for group in [rows,stress]:
        for pair in (BASE,win):
            arr=np.array([r[5:] for r in group if tuple(r[3:5])==pair])
            print(group[0][0],pair,arr.mean(axis=0))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['development','refinement','validation','all'],default='all',nargs='?');a=p.parse_args()
    if a.phase in ('development','all'): stage1()
    if a.phase in ('refinement','all'): refine()
    if a.phase in ('validation','all'): validate()
