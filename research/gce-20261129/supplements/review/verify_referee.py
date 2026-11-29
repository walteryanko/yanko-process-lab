"""External calculations from frozen tables. Only dependencies are numpy and scipy."""
import argparse, csv, json, math
from pathlib import Path
import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr

HERE = Path(__file__).resolve().parent

def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def write(name, data):
    with (HERE/name).open('w', newline='') as f:
        w=csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)

def phi(x):
    return math.exp(-0.5*x*x)/math.sqrt(2*math.pi)

def integral(costs, p, d):
    """Integral of the lower *density* envelope. Does not compute switching thresholds."""
    if d < 1.e-12:
        return min((1-p)*costs[0]+p*costs[1])
    def f(x):
        q=(1-p)*phi(x+d/2)*costs[0] + p*phi(x-d/2)*costs[1]
        return min(q)
    bound=12.+d/2
    grid=np.linspace(-bound,bound,55)
    return sum(quad(f,a,b,epsabs=1.e-13,epsrel=2.e-11,limit=200)[0] for a,b in zip(grid,grid[1:]))

def map_risk(costs,p,d,favor_high):
    weights= np.array([1.-p,p])
    if d<1.e-12:
        world=int(p>.5 or (p==.5 and favor_high))
        return float(weights@costs[:,costs[world].argmin()])
    threshold=math.log((1-p)/p)/d
    choose_high=np.array([ndtr(-d/2-threshold),ndtr(d/2-threshold)])
    return weights@(choose_high*costs[:,costs[1].argmin()]+(1-choose_high)*costs[:,costs[0].argmin()])

def finite_benchmark(results):
    rows=read(results/'active_branch_costs.csv')
    summaries=read(results/'active_cells.csv')
    output=[]
    for row in summaries:
        plant, width, shift, p = row['plant'],float(row['width']),float(row['shift']),float(row['prior'])
        group=[r for r in rows if r['plant']==plant and float(r['width'])==width and float(r['shift'])==shift]
        first=sorted(set(float(r['first']) for r in group))
        costs=[];separation=[];summ=[]
        for a in first:
            leaf=sorted([r for r in group if float(r['first'])==a], key=lambda r:float(r['last']))
            C=np.array([[float(r['cost_world0']) for r in leaf],[float(r['cost_world1']) for r in leaf]])
            dt, dj=float(leaf[0]['thermal_d']), float(leaf[0]['joint_d'])
            costs.append(C);separation.append(dt);summ.append([integral(C,p,dt),integral(C,p,dj)])
        C=np.array(costs);summ=np.array(summ)
        opposite=int(p>=.5)
        map_hi=int(C[:,opposite,:].min(axis=1).argmin())
        hi=map_risk(C[map_hi],p,separation[map_hi],True)
        output.append(dict(plant=plant,width=width,shift=shift,prior=p,
            oracle_table=float(row['full']),oracle_recalc=float(np.array([1-p,p])@C.min(axis=(0,2))),
            optimal_thermal_table=float(row['optimal_thermal']),optimal_thermal_recalc=float(summ[:,0].min()),
            optimal_joint_table=float(row['optimal_joint']),optimal_joint_recalc=float(summ[:,1].min()),
            map_p0_tiebreak=float(row['map_thermal']),map_p1_tiebreak=float(hi)))
    return output

def terminal_counterexample():
    # Exact, by completing a square in L²; concentrated terminal tracking.
    out=[]
    for r in (1,2,3):
        for h in (.1,.03,.01,.003,.001):
            n=h**(2*r-1)/((math.factorial(r-1)**2)*(2*r-1))
            gain=n/(1+n) # unit terminal weight, explained variance, effort weight and gain
            out.append(dict(relative_degree=r,H=h,kernel_norm_sq=n,exact_gain=gain,
                expected_terminal_power=2*r-1,ratio_to_terminal_leading=gain/n,
                ratio_to_running_leading=gain/(h**(2*r+1)/(math.factorial(r)**2*(2*r+1)))))
    return out

def main():
    pa=argparse.ArgumentParser();pa.add_argument('campaign',type=Path)
    args=pa.parse_args()
    rec=finite_benchmark(args.campaign/'results')
    write('independent_menu.csv',rec);write('terminal_counterexample.csv',terminal_counterexample())
    errors={k:max(abs(r[k+'_table']-r[k+'_recalc']) for r in rec) for k in ('oracle','optimal_thermal','optimal_joint')}
    out=dict(menu_cells=len(rec),max_abs_discrepancies=errors,
             n_ties=sum(r['prior']==.5 for r in rec),
             max_alternative_MAP_tie_delta=max(abs(r['map_p0_tiebreak']-r['map_p1_tiebreak']) for r in rec))
    print(json.dumps(out,indent=2))
    assert errors['oracle']<1e-12 and max(errors.values())<1e-6
    (HERE/'audit_checks.json').write_text(json.dumps(out,indent=2)+'\n')

if __name__=='__main__':
    main()
