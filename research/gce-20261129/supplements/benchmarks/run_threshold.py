#!/usr/bin/env python3
"""Bayesian probing in a nonlinear scalar plant and regular location families."""
import csv
from functools import lru_cache
from math import exp, pi, sqrt
from pathlib import Path
import numpy as np
from scipy.integrate import quad
from scipy.linalg import eigh
from scipy.optimize import brentq, minimize_scalar
from scipy.special import gammaln, lambertw, ndtr, roots_hermitenorm, roots_legendre

ROOT = Path(__file__).resolve().parent
R = ROOT / 'results'
SQRT2PI = sqrt(2*pi)
SLOG = sqrt(3)/pi
SLAP = 1/sqrt(2)
STUD = sqrt(3/5)
MIXMEAN = .84
MIXSTD = sqrt(1-MIXMEAN**2)
T5C = exp(gammaln(3)-gammaln(2.5))/(sqrt(5*pi)*STUD)


def write(name, rows):
    with (R/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)


def normal(x, loc=0., scale=1.):
    z=(x-loc)/scale
    return exp(-.5*z*z)/(scale*SQRT2PI)


def density(kind,x):
    if kind=='gaussian':
        return normal(x)
    if kind=='logistic':
        e=exp(-abs(x)/SLOG)
        return e/(SLOG*(1+e)**2)
    if kind=='student5':
        return T5C/(1+(x/STUD)**2/5)**3
    if kind=='laplace':
        return exp(-abs(x)/SLAP)/(2*SLAP)
    if kind=='mixture':
        return (normal(x,-MIXMEAN,MIXSTD)+normal(x,MIXMEAN,MIXSTD))/2
    raise ValueError(kind)


def fisher(kind):
    if kind=='gaussian': return 1.
    if kind=='logistic': return 1/(3*SLOG**2)
    if kind=='laplace': return 1/(SLAP**2)
    if kind=='student5': return 6/(8*STUD**2)
    if kind=='mixture':
        def deriv(x):
            l=normal(x, -MIXMEAN, MIXSTD)
            r=normal(x, MIXMEAN, MIXSTD)
            den=(l+r)/2
            delta=(-(x+MIXMEAN)*l-(x-MIXMEAN)*r)/(2*MIXSTD**2)
            return (delta/den)*delta if den else 0.
        return quad(deriv, -12., 12., epsabs=3e-13)[0]
    return float('nan')


@lru_cache(maxsize=None)
def saved_from_probe(kind,shift):
    # S=E(E[theta|Y]^2), as a variance reduction. Conditional densities are centrally symmetric.
    v=abs(float(shift))
    if v==0: return 0.
    if kind=='uniform':
        return min(v/sqrt(3),1.)
    def integrand(y):
        plus,minus=density(kind,y-v),density(kind,y+v)
        den=plus+minus
        return (plus-minus)*((plus-minus)/den) if den else 0.
    # The integrand here omits 1/2 from S; even symmetry supplies its other half.
    breaks=sorted(set([0.,v,max(0.,v-MIXMEAN),v+MIXMEAN, max(2.,v+2)]))
    total=0.
    for a,b in zip(breaks, breaks[1:]+[np.inf]):
        total+=quad(integrand, a, b, epsabs=2e-13, epsrel=1e-10, limit=160)[0]
    return total


def sech(x):
    e=exp(-abs(x))
    return 2*e/(1+e*e)


def gaussian_moment(gamma,power=1):
    if gamma==0: return 1.
    s=sqrt(gamma)
    return exp(-gamma/2)*quad(lambda z:2*normal(z)*sech(s*z)**power,0,13.,
                              epsabs=2e-13,epsrel=2e-12)[0]


def gaussian_opt(rho):
    if rho>=1: return 0.
    upper=1.
    while gaussian_moment(upper,3)>rho: upper*=2
    return brentq(lambda x:gaussian_moment(x,3)-rho,0.,upper,xtol=1e-13)


def scalar_checks():
    costs, grids = [],[]
    kinds=('gaussian','logistic','student5','laplace','mixture','uniform')
    for kind in kinds:
        info=fisher(kind)
        critical=4*info
        points=np.concatenate(([0.,.0001,.0005,.001,.002,.005,.01,.025],np.linspace(.05,1.8,100)))
        for a in points:
            saved=saved_from_probe(kind,float(2*a))
            if a and kind != 'uniform':
                assert saved <= info*(2*a)**2+1e-10, (kind,a,saved,info)
            grids.append(dict(noise=kind,a=float(a),variance=1.,fisher=info,
                              risk_reduction=saved,mmse=1-saved,
                              small_signal_ratio=saved/(4*a*a) if a else ''))
        ratios=(.55,.95,1.,1.05,2.)
        prices=sorted(set([4.5]+([critical*r for r in ratios] if kind!='uniform' else [1.,4.,8.])))
        for price in prices:
            # 0 has cost one, so all globally improving amplitudes lie in [0, 1/sqrt(price)).
            cap=1/sqrt(price)
            obj=lambda a: 1.+price*a*a-saved_from_probe(kind,2*a)
            if kind=='gaussian':
                best=.5*sqrt(gaussian_opt(price/4))
                method='unique analytic stationarity root or exact boundary'
            elif kind=='uniform':
                best=min(sqrt(3)/2,1/(price*sqrt(3)))
                method='closed form'
            elif price>=critical:
                best=0.
                method='global spectral theorem'
            else:
                # Bracket every local minimum seen on 121 nodes then add both endpoints.
                scan=np.linspace(0,cap,121)
                values=[obj(x) for x in scan]
                candidates=[0.,cap]
                for i in range(1,len(scan)-1):
                    if values[i] <= min(values[i-1],values[i+1]):
                        res=minimize_scalar(obj, bounds=(scan[i-1],scan[i+1]),method='bounded',
                                            options={'xatol':2e-10})
                        candidates.append(float(res.x))
                best=min(candidates,key=obj)
                method='grid of 121 + all detected local brackets; numerical'
            cost=obj(best)
            if kind!='uniform' and price<critical:
                assert cost<1-1e-8
            costs.append(dict(noise=kind,probe_price=price,fisher=info,threshold=critical,
                              amplitude=best,J=cost,benefit=1-cost,method=method))
    write('threshold_noise_sweep.csv',grids);write('threshold_noise_decisions.csv',costs)


def gaussian_checks():
    ratios=[];pols=[]
    for gamma in np.r_[0.,np.geomspace(1e-4,196.,161)]:
        mse=gaussian_moment(float(gamma))
        overlap=2*ndtr(-sqrt(gamma))
        ratios.append(dict(gamma=gamma,mmse=mse,overlap=overlap,ratio=mse/overlap))
    rs=np.array([r['ratio'] for r in ratios])
    assert np.all(np.diff(rs)>0) and rs[-1]<pi/2
    for rho in np.unique(np.r_[np.geomspace(.01,10,100),[.25,.5,.9,1.,1.05,1.5,2.,4.]]):
        gamma=gaussian_opt(rho)
        optimized=gaussian_moment(gamma)+rho*gamma
        proxy_gamma=float(lambertw(1/(2*pi*rho*rho)).real)
        evaluated=gaussian_moment(proxy_gamma)+rho*proxy_gamma
        bound=2*ndtr(-sqrt(proxy_gamma))+rho*proxy_gamma
        assert bound<=optimized+1e-12 and optimized<=evaluated+1e-12
        assert evaluated <= pi/2 * optimized+1e-12
        pols.append(dict(rho=rho,lambda_at_sigma1=4*rho,gamma_bayes=gamma,
                         gamma_overlap_choice=proxy_gamma,optimal_cost=optimized,
                         overlap_relaxation_optimum=bound,real_cost_overlap_choice=evaluated,
                         realized_factor=evaluated/optimized))
    write('gaussian_overlap.csv',ratios);write('gaussian_probe.csv',pols)


def vector_checks():
    B=np.array([[1.,.8],[.2,1.1]])
    Q=np.array([[2.,.15],[.15,.8]])
    I=np.diag([1.,1/(3*SLOG**2)])
    values,directions=eigh(B.T@I@B,Q)
    nodes, wn=roots_hermitenorm(50)
    u, wl=roots_legendre(80)
    l=SLOG*np.log((1+u)/(1-u))
    z1,z2=np.meshgrid(nodes,l,indexing='ij')
    weights=np.outer(wn/SQRT2PI,wl/2)
    def log_f(x,y):
        a=np.abs(y)/SLOG
        return -x*x/2-a-2*np.log1p(np.exp(-a))
    def saved(v):
        # Under symmetric f, the integrand posterior_mean^2 has equal expectation in both states.
        loglr=log_f(z1,z2)-log_f(z1+2*v[0],z2+2*v[1])
        return np.sum(weights*np.tanh(loglr/2)**2)
    rows=[]
    for factor in [.85,1.,1.2]:
        R0=factor*max(values)*Q
        for k,d in enumerate(directions.T):
            for t in [0.,.001,.01,.1,.35,.8]:
                a=t*d
                v=B@a
                signal=saved(v); global_cap=float(v@I@v)
                extra=float(a@R0@a)-signal
                assert signal<=global_cap+3e-10
                if factor>=1.: assert extra>=-1e-10
                if factor<1 and k==1 and t==.001: assert extra<0
                rows.append(dict(price_factor=factor,eigendirection=k+1,
                                 generalized_gain_unscaled=values[k],amplitude=t,
                                 ax=a[0],ay=a[1],risk_reduction=signal,
                                 fisher_upper_bound=global_cap,cost_minus_no_probe=extra))
    write('threshold_vector.csv',rows)


def failure_checks():
    p,q=.05,.95
    def weighted(y):
        a,b=normal(y-1.),normal(y+1.);mix=p*a+q*b
        return (a-b)*((a-b)/mix) if mix else 0.
    gain=4*p*p*q*q*quad(weighted,-14,14,epsabs=1e-13)[0]
    fp=ndtr(-2); z=p/2+q*fp
    hard_gain=4*p*p*q*q*(.5-fp)**2/(z*(1-z))
    price=.038; slope=16*p*p*q*q
    assert slope<price<hard_gain<gain
    rows=[dict(case='unequal_prior',prior_plus=p,price=price,chosen_amplitude=1.,
               no_probe_loss=4*p*q,local_gain_coefficient=slope,
               feasible_terminal_policy_cost=4*p*q+price-hard_gain,
               full_bayes_fixed_probe_cost=4*p*q+price-gain),
          dict(case='quadratic_separation',prior_plus=.5,price=.05,chosen_amplitude=2.,
               no_probe_loss=1.,local_gain_coefficient=0.,
               feasible_terminal_policy_cost=.2+4*ndtr(-4),
               full_bayes_fixed_probe_cost=.2+gaussian_moment(16.))]
    write('threshold_counterexamples.csv',rows)


if __name__=='__main__':
    R.mkdir(exist_ok=True)
    scalar_checks();gaussian_checks();vector_checks();failure_checks()
    print('Scalar, binary Gaussian and two-dimensional spectral checks passed.')
