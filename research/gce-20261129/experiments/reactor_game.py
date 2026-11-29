"""Prospectively specified two-decision active benchmark. Run from any directory."""
from pathlib import Path
import csv
import hashlib
import sys
import numpy as np
from gaussian_menu import risk
BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'models'))
import pg_source as pg
import eb_source as eb
SOURCES={'pg_source.py':'0bd4c320d2ef6d164b6348a1e7f5ccaafe55ee4bfefda53c136d75053add9aae',
         'eb_source.py':'6126af707269a656430108c008d4fc619c09b81d53ad914200da192afa5e326f'}
FIRST = np.array([-.12,0.,.12])
LAST = np.linspace(-.24,.24,5)
OUT=BASE/'results'


def make_case(plant, width):
    if plant == 'PG':
        eq = pg.steady()['x']
        d = np.array([0, -pg.Parameters().cpC/pg.Parameters().cpB, 1, 0, 0, 0]) * width
        return eq, np.stack([eq-d, eq+d]), pg.U0, 1, 8, .15, .10, np.sqrt(np.diag(pg.RBASE))
    eq = eb.BASE
    d = np.array([0,-1,1,0,0]) * width
    return eq, np.stack([eq-d, eq+d]), eb.U0, 0, 6, .015, .007, np.array([.25])


def product(plant, x):
    return x[...,2] if plant=='PG' else eb.fraction(x)


def trajectories(plant,width,target_shift,refine):
    eq,x0,u0,j,nlast,scale,sigma_assay,sigT=make_case(plant,width)
    target=product(plant,eq)+target_shift
    nt=nlast+2
    def advance(x,level):
        u=u0.copy()
        u[j] *= 1+level
        if plant=='PG':
            return pg.step(x,u,substeps=4*refine)
        return eb.transition(x,u,substeps=8*refine)
    costs=np.empty((len(FIRST),2,len(LAST)))
    ds=[]
    rows=[]
    for i,level0 in enumerate(FIRST):
        x=x0.copy()
        pre=[]; sig=[]
        for _ in range(2):
            x=advance(x,level0)
            pre.append(((product(plant,x)-target)/scale)**2+.015*(level0/.12)**2)
            theta=x[:,4:] if plant=='PG' else x[:,4,None]
            sig.extend((theta[1]-theta[0])/sigT)
        dam=(product(plant,x)[1]-product(plant,x)[0])/sigma_assay
        dt=float(np.linalg.norm(sig))
        ds.append([dt,float(np.hypot(dt,dam))])
        for k,level1 in enumerate(LAST):
            xx=x.copy()
            stage=sum(pre)
            for _ in range(nlast):
                xx=advance(xx,level1)
                stage+=((product(plant,xx)-target)/scale)**2+.015*(level1/.12)**2
            costs[i,:,k]=stage/nt
            rows.append(dict(plant=plant,width=width,shift=target_shift,first=level0,last=level1,
                          cost_world0=stage[0]/nt,cost_world1=stage[1]/nt,
                          thermal_d=dt,assay_d=abs(dam),joint_d=ds[-1][1]))
    return costs,np.asarray(ds),rows


def summarize(plant,width,shift,split,c,ds,p):
    w=np.array([1-p,p])
    values=np.array([[risk(cc,p,di) for di in d] for cc,d in zip(c,ds)])
    aT,aC=np.argmin(values,axis=0)
    oracle=float(w@c.min(axis=(0,2)))
    thermal=float(values[aT,0]); new=float(values[aC,1])
    mapfirst=int(c[:,int(p>.5),:].min(axis=1).argmin())
    jmap=risk(c[mapfirst],p,ds[mapfirst,0],map_policy=True)
    nom=float(w@c[1,:,2])
    blind=float(np.min(np.tensordot(c,w,axes=(1,0))))
    if not (oracle-3e-12<=new<=thermal+3e-12 and thermal<=min(nom,blind,jmap)+3e-12):
        raise ArithmeticError("violation of nested information bounds")
    return dict(split=split,plant=plant,width=width,shift=shift,prior=p,full=oracle,
        nominal=nom,blind=blind,map_thermal=jmap,optimal_thermal=thermal,optimal_joint=new,
        map_recoverable=jmap-thermal,assay_value=thermal-new,residual_joint=new-oracle,
        no_probe_first=float(values[1,0]),benefit_free_first=values[1,0]-thermal,
        first_thermal=FIRST[aT],first_joint=FIRST[aC],thermal_d=ds[aT,0],joint_d=ds[aC,1])


def write_csv(name,rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)


def main():
    for file,sha in SOURCES.items():
        assert hashlib.sha256((BASE/'models'/file).read_bytes()).hexdigest()==sha
    OUT.mkdir(exist_ok=True)
    cells=[]; records=[]; checks=[]
    for plant,wdev,wval,dy in [('PG',.18,.30,.08),('EB',.05,.12,.008)]:
        for split,width,shift in [('dev',wdev,0.),('validation',wval,-dy),('validation',wval,dy)]:
            c,d,rows=trajectories(plant,width,shift,1)
            c2,d2,_=trajectories(plant,width,shift,2)
            records+=rows
            for p in [.2,.5,.8]:
                a=summarize(plant,width,shift,split,c,d,p)
                b=summarize(plant,width,shift,split,c2,d2,p)
                cells.append(b)
                checks.append(dict(plant=plant,width=width,shift=shift,prior=p,
                    max_path_cost_delta=np.max(np.abs(c-c2)),max_d_delta=np.max(np.abs(d2-d)),
                    optimal_thermal_delta=abs(a['optimal_thermal']-b['optimal_thermal']),
                    optimal_joint_delta=abs(a['optimal_joint']-b['optimal_joint']),
                    first_agree=a['first_thermal']==b['first_thermal'] and a['first_joint']==b['first_joint']))
    write_csv('active_cells.csv',cells);write_csv('active_refinement.csv',checks)
    # Use refined trajectories as the inputs represented by active_cells.csv.
    fine=[]
    for plant,wdev,wval,dy in [('PG',.18,.30,.08),('EB',.05,.12,.008)]:
        for width,shift in [(wdev,0.),(wval,-dy),(wval,dy)]:
            fine+=trajectories(plant,width,shift,2)[2]
    write_csv('active_branch_costs.csv',fine)

if __name__=='__main__':
    main()
