"""Cross-check global binary MMSE curvature with quadrature and exact algebra.

Usage: python verifica_curvatura.py [--output DIR]. Additional library: SymPy.
"""
import argparse
import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import roots_hermitenorm
import sympy as sp

from sondagem_e_cstr import mmse, sech


P_MIN=(1-1/math.sqrt(3))/2


def kernel(x):
    v=sech(x)
    return v**3*(3*v*v-2)


def exact_polynomials():
    x,m=sp.symbols("x m", real=True)
    v=1-m*m
    generator=lambda f: sp.expand(v*v*sp.diff(f,m,2)/2)
    assert sp.factor(generator(generator(v))-2*v*v*(1-3*m*m))==0
    factored=8*x*x*(3-10*x*x-9*x**4)/(1-x*x)**5
    direct=4*x*((1-x)**-5-(1+x)**-5)-8*x*x*((1-x)**-5+(1+x)**-5)
    assert sp.factor(direct-factored)==0
    # x in (0,1/3) bounds the only possibly negative factor.
    assert (3-10*sp.Rational(1,9)-9*sp.Rational(1,81))==sp.Rational(16,9)
    U,z=sp.symbols("U z", positive=True)
    P=(1-3*U)+(31-30*U-3/U)*z+(55-15*U-30/U)*z**2+(9-15/U)*z**3
    expanded=(1-3*U+(1-3/U)*z)*(1+10*z+5*z*z)+4*z*(5+10*z+z*z)
    assert sp.factor(P-expanded)==0
    return str(sp.factor(factored))


def scipy_reference(clock,p):
    a=math.atanh(2*p-1)
    if clock==0:
        m=2*p-1
        return 2*(1-m*m)**2*(1-3*m*m)
    # Integrate the tilted heat kernel in y. Split at the two sign changes.
    mag=math.sqrt(clock)
    critical=math.atanh(1/math.sqrt(3))
    def integrand(z):
        return float(kernel(a+mag*z))*math.exp(-z*z/2)/math.sqrt(2*math.pi)
    points=[-12,*sorted(z for z in ((critical-a)/mag,(-critical-a)/mag) if -12<z<12),12]
    total=sum(quad(integrand,l,r,epsabs=1e-13,epsrel=2e-12)[0] for l,r in zip(points,points[1:]))
    return 2*float(sech(a))*math.exp(-clock/2)*total


def make_figure(out):
    p=np.linspace(.014,.986,181)
    clock=np.linspace(0,1.3,151)
    nodes,weights=roots_hermitenorm(180)
    weights=weights/math.sqrt(2*math.pi)
    offsets=np.arctanh(2*p-1)
    values=[]
    for b in clock:
        expect=kernel(offsets[:,None]+np.sqrt(b)*nodes[None,:])@weights
        values.append(2*sech(offsets)*math.exp(-b/2)*expect)
    values=np.array(values)
    fig,ax=plt.subplots(figsize=(7.5,4.5))
    im=ax.pcolormesh(p,clock,values,shading="auto",cmap="RdBu",norm=TwoSlopeNorm(vmin=-.31,vcenter=0,vmax=2))
    ax.contour(p,clock,values,levels=[0],colors=["#292929"],linewidths=.9)
    ax.axvline(P_MIN,c="#474747",linestyle=":",lw=1)
    ax.axvline(1-P_MIN,c="#474747",linestyle=":",lw=1)
    ax.set(xlabel="Probabilidade inicial da hipótese positiva, p",ylabel="Informação da leitura, b",
        title="Curvatura do risco quadrático binário")
    bar=fig.colorbar(im,ax=ax,label="Segunda derivada da MSE mínima")
    fig.tight_layout()
    fig.savefig(out/"curvatura_prior.png",dpi=200)
    ax.set(xlabel="Prior probability of the positive state, p",ylabel="Accumulated signal-to-noise ratio, b",
        title="Curvature of binary minimum mean squared error")
    bar.set_label("Second derivative of MMSE")
    fig.tight_layout()
    fig.savefig(out/"binary_curvature_en.png",dpi=200)
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path(__file__).parent/"resultados")
    args=parser.parse_args()
    out=args.output
    out.mkdir(exist_ok=True,parents=True)
    algebra=exact_polynomials()
    priors=sorted(set([.001,.01,.05,.1,.2,P_MIN-1e-4,P_MIN,P_MIN+1e-4,
                       *np.linspace(P_MIN,.5,27),.57,.65,.78,1-P_MIN,1-P_MIN+.01,.95,.99]))
    clocks=[0.,1e-5,.001,.005,.02,.05,.1,.2,.4,.7,1.,1.7,3,5,9,15.]
    rows=[]
    for p in priors:
        at_zero=scipy_reference(0.,p)
        for b in clocks:
            curvature=scipy_reference(b,p)
            if P_MIN<=p<=1-P_MIN and curvature < -1e-12:
                raise AssertionError((p,b,curvature))
            if 0<p<P_MIN or 1-P_MIN<p<1:
                assert at_zero<0
            rows.append(dict(p=float(p),clock=float(b),analytic_curvature=curvature))
    with (out/"curvature_grid.csv").open("w",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    errors=[]
    for p in (.1,P_MIN,.27,.39,.5,.7,.87):
        for b in (.01,.1,.5,1.7,3.):
            # Central second-order five-point stencil; use direct independent posterior variance integration.
            h=.001
            f=lambda delta: mmse(b+delta,p)
            numeric=(-(f(2*h)+f(-2*h))+16*(f(h)+f(-h))-30*f(0))/(12*h*h)
            errors.append(abs(numeric-scipy_reference(b,p)))
    if max(errors)>2.5e-7:
        raise AssertionError("Independent curvature computation disagrees")
    inflections=[]
    for prior in (.005,.01,.05,.1,.2,.21):
        root=brentq(lambda b:scipy_reference(b,prior),0,30,xtol=1e-13)
        values=np.array([scipy_reference(b,prior) for b in np.geomspace(1e-5,25,65)])
        assert np.count_nonzero(np.signbit(values[:-1])!=np.signbit(values[1:]))==1
        inflections.append(dict(p=prior,inflection=root,root_residual=scipy_reference(root,prior)))
    with (out/"single_inflection.csv").open("w",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=list(inflections[0]))
        writer.writeheader()
        writer.writerows(inflections)
    result=dict(curvature_evaluations=len(rows),curvature_independent_checks=len(errors),
                max_abs_second_derivative_error=max(errors),sympy=sp.__version__,
                prior_thresholds=[P_MIN,1-P_MIN],verified_rational_expression=algebra,
                curvature_nonnegative_grid_in_central_band=True)
    (out/"curvature_verification.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    make_figure(out)
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
