"""Infinite-policy PG thermal floor and feasible full-information competitors.
Integrate original SI ODE directly using SciPy DOP853. CSV names state units.
"""
from pathlib import Path
import csv,sys
import numpy as np
from scipy.integrate import solve_ivp
from gaussian_menu import risk
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'models'))
import pg_source as pg

P=pg.Parameters()
X=pg.steady()['x']
D=pg.feed(pg.U0,P)[0]/P.V
VECTOR=np.array([0.,-P.cpC/P.cpB,1.,0.,0.,0.])
LEVELS=np.array([-.24,-.12,-.04,-.01,0.,.01,.04,.12,.24])
HORIZONS=np.array([.06,.15,.30,.60])
AMP=[.18,.30]
ASSAY_SD=.10


def rollout(width, level, fine):
    u=pg.U0.copy();u[1]*=1+level
    def rhs(t,aug):
        x=aug[:6]
        return np.r_[pg.rhs(t,x,u,P),(x[2]-X[2])**2]
    ic=np.r_[X+width*VECTOR,0.]
    sol=solve_ivp(rhs,(0.,max(HORIZONS)),ic,method='DOP853',t_eval=HORIZONS,
                  rtol=3e-12 if fine else 1e-9,atol=1e-13 if fine else 1e-11,
                  max_step=.006 if fine else .025)
    if not sol.success:
        raise ArithmeticError(sol.message)
    return sol.y[-1]


def csv_write(file,rows):
    with (BASE/'results'/file).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)


def main():
    rows=[];paths=[]
    for width in AMP:
        arrays=[]
        for fine in (False,True):
            arrays.append(np.array([[rollout(s*width,l,fine) for l in LEVELS] for s in [-1,1]]))
        coarse,fine=arrays
        for t,h in enumerate(HORIZONS):
            costs=fine[:,:,t]
            for index,l in enumerate(LEVELS):
                paths.append(dict(width=width,hours=h,relative_coolant=l,ISE_minus=costs[0,index],
                                  ISE_plus=costs[1,index]))
            ise=width**2*(-np.expm1(-2*D*h))/(2*D)
            iae=width*(-np.expm1(-D*h))/D
            itae=width*(1-(1+D*h)*np.exp(-D*h))/D**2
            fi=float(costs.min(axis=1).mean())
            assay=risk(costs,.5,2*width/ASSAY_SD)
            nom=float(np.mean(costs[:,LEVELS==0]))
            assert abs(nom-ise)<1e-10
            assert fi<=assay+1e-12 and assay<ise
            rows.append(dict(width_kmol_m3=width,hours=h,dilution_per_h=D,
                IAE_thermal_exact=iae,ITAE_thermal_exact=itae,ISE_thermal_exact=ise,
                RMSE_thermal_exact=np.sqrt(ise/h),
                ISE_full_feasible=fi,ISE_one_assay_feasible=assay,
                at_least_full_gain_pct=100*(ise-fi)/ise,
                attained_assay_gain_pct=100*(ise-assay)/ise,
                full_action_minus=LEVELS[costs[0].argmin()],full_action_plus=LEVELS[costs[1].argmin()],
                max_refine_abs_ise=float(np.max(np.abs(coarse[:,:,t]-costs)))))
    csv_write('pg_continuous_floor.csv',rows);csv_write('pg_constant_competitors.csv',paths)

if __name__=='__main__':
    main()
