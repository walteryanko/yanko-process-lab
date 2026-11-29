"""Exact Gaussian two-stage probe price using one-dimensional quadrature."""
from pathlib import Path
import csv, math
from functools import lru_cache
from scipy.integrate import quad_vec
from scipy.optimize import brentq
from scipy.special import expit
import numpy as np
HERE=Path(__file__).resolve().parent

@lru_cache(maxsize=32768)
def stats(p,b):
    """Return G/(4p), G'/(4p), g''/(4p); assume 0 < p <= 0.5."""
    a=(math.log1p(-p)-math.log(p))*.5
    if b==0:
        return 0.,4*p*(1-p)**2,8*p*(1-p)**2*(1-3*(2*p-1)**2)
    sb=math.sqrt(b)
    def integrand(z):
        logodds=2*(b+sb*z-a)
        prob=expit(logodds)
        neg=expit(-logodds)
        weight=prob*neg**2
        return np.array([prob,4*weight,8*weight*(1-3*(2*prob-1)**2)])*math.exp(-z*z/2)/math.sqrt(2*math.pi)
    transition=(a-b)/sb
    splits=[x for x in (transition-1/sb, transition, transition+1/sb) if -13<x<13]
    val, _=quad_vec(integrand,-13,13,points=splits,epsabs=2e-14,epsrel=2e-13)
    return val[0]-p,val[1],val[2]


def solve(p):
    a=.5*(math.log1p(-p)-math.log(p));v0=4*p*(1-p)
    central=abs(2*p-1)<=1/math.sqrt(3)
    if central:
        bstar=bt=0.; price=v0*v0
    else:
        lo=0. if a<4 else a-2
        hi=max(1.,a+2)
        bstar=brentq(lambda b:stats(p,b)[2],lo,hi,xtol=5e-13)
        def tangent(b):
            gain,ds,_=stats(p,b)
            return b*ds-gain
        hi=max(2*bstar,1.)
        while tangent(hi)>0:
            hi*=2
        bt=brentq(tangent,bstar,hi,xtol=5e-13)
        price=4*p*stats(p,bt)[1]
    return dict(p=p,half_prior_logodds=a,inflection=bstar,positive_tangent_snr=bt,
                local_price=v0*v0,global_price=price,global_over_local=price/(v0*v0) if v0*v0>0 else '',
                global_over_rare_asymptote=price*a/(4*p) if a>0 else '',
                tangent_snr_over_a=bt/a if a>0 else '',
                centered_inflection_correction=a*(bstar-(a-1)) if not central else '')

if __name__=='__main__':
    scene=[.5,.25,.21,.20,.10,.05,.01,.001,1e-5,1e-10,1e-25,1e-45,1e-100]
    rows=[solve(p) for p in scene]
    with (HERE/'gaussian_probe_price.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    print([(r['p'],round(r['positive_tangent_snr'],5),float(f"{r['global_price']:.6g}")) for r in rows[:8]])
