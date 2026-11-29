"""Numerical validation of low- and high-bias transition asymptotics."""
import argparse
import csv
import math
from pathlib import Path

from scipy.integrate import quad
from scipy.optimize import brentq
import sympy as sp

from verifica_curvatura import P_MIN, kernel, scipy_reference


def tilted_integral(b,a):
    # Fixed finite window has exponentially negligible tails in this rare-prior validation.
    lam=a/b
    c=math.atanh(1/math.sqrt(3))
    def integrand(r):
        return float(kernel(r))*math.exp(lam*r-r*r/(2*b))
    intervals=[-75,-c,c,75]
    return sum(quad(integrand,lo,hi,epsabs=2e-13,epsrel=2e-12)[0]
               for lo,hi in zip(intervals,intervals[1:]))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path(__file__).parent/"resultados")
    out=parser.parse_args().output
    out.mkdir(exist_ok=True,parents=True)
    s=sp.symbols("s")
    lam=1+s
    transform=-sp.pi*(1-lam*lam)**2/(8*sp.sin(sp.pi*s/2))
    coeff=sp.series(transform,s,0,5).removeO().expand()
    expected=[0,-1,-2,-sp.Rational(3,2)-sp.pi**2/4,-sp.pi**2]
    assert all(sp.simplify(sp.factorial(k)*coeff.coeff(s,k)-val)==0 for k,val in enumerate(expected))
    rare=[]
    for a in (3.,5.,10.,20.,50.,100.,200.,500.):
        root=brentq(lambda b:tilted_integral(b,a),a-1.3,a+.4,xtol=1e-13)
        two_term=a-1+1/(4*a)
        rare.append(dict(log_half_odds=a,root=root,leading_ratio=root/a,
            correction_scaled=a*(root-a+1),two_term=two_term,
            remainder_scaled=a*a*(root-two_term),root_integral=tilted_integral(root,a)))
    central=[]
    for delta in (.02,.01,.005,.001,.0001,.00001):
        p=P_MIN-delta
        root=brentq(lambda b:scipy_reference(b,p),0,1,xtol=1e-14)
        central.append(dict(prior=p,distance_to_threshold=delta,root=root,
                            ratio_to_first_order=root/(math.sqrt(3)*delta)))
    for name,rows in (("rare_prior_asymptotics.csv",rare),("central_prior_asymptotics.csv",central)):
        with (out/name).open("w",encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print("Rare-prior scaled first correction at a=500:",rare[-1]["correction_scaled"])
    print("Near-boundary leading ratio at distance 1e-5:",central[-1]["ratio_to_first_order"])


if __name__=="__main__":
    main()
