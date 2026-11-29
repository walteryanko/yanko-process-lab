"""Fixed clock, delayed delivery and independent checks for relative degree r=1,2,3."""
from fractions import Fraction
from math import factorial
from pathlib import Path
import math,csv
import numpy as np
from scipy.integrate import solve_ivp
from pg_short_horizon import b,rho,width,D,X,U,pg,P,nom_rhs
BASE=Path(__file__).resolve().parents[1]

def grid_fraction(n):
    proj=sum((Fraction(j**3-(j-1)**3,3*n**3))**2*n for j in range(1,n+1))
    closed=1-Fraction(5,9*n**2)+Fraction(1,9*n**4)
    assert 5*proj==closed
    return float(closed)

def delayed_gain(h,eta,n,m):
    start=eta*h
    breaks=np.linspace(start,h,n+1) if n else [start,h]
    dur=h-start
    state=np.zeros(7)
    for left,right in zip(breaks,breaks[1:]):
        second=((h-left)**3-(h-right)**3)/(3*(right-left))
        def ode(q,a):
            t=left+(right-left)*q
            move=-b*m*((h-t)**2 if n==0 else second)/(2*rho)
            u=U.copy();u[1]*=1+move
            dx=pg.rhs(t,X+a[:6],u,P)-nom_rhs
            inc=a[2]**2+2*m*np.exp(-D*t)*a[2]+rho*move**2
            return np.r_[(right-left)*dx,(right-left)*inc/h**5]
        sol=solve_ivp(ode,(0,1),state,method='DOP853',max_step=.16,rtol=1e-9,atol=2e-14)
        assert sol.success
        state=sol.y[:,-1]
    return -state[-1]*h**5

def chain_coefficient(r,h):
    # r-fold integrator from the input to y. Static hidden offset in y.
    F=np.zeros((r+1,r+1));F[np.arange(r-1),np.arange(1,r)]=1
    act=np.zeros(r+1);act[r-1]=1
    C=np.zeros(r+1);C[0]=C[-1]=1
    Q=np.outer(C,C);n=(r+1)**2
    def ode(t,z):
        P0=z[:n].reshape((r+1,r+1));E0=z[n:].reshape((r+1,r+1))
        cross=P0@act
        g=np.outer(cross,cross)
        return h*np.r_[np.ravel(F.T@P0+P0@F+Q-g),np.ravel(F.T@E0+E0@F+g)]
    sol=solve_ivp(ode,(0,1),np.zeros(2*n),method='DOP853',atol=1e-24,rtol=1e-11,max_step=.025)
    assert sol.success
    return sol.y[-1,-1]/h**(2*r+1)

def write(name,rows):
    with (BASE/'results'/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

def main():
    ts=[];ck=[]
    for h in [.01,.003,.001]:
        for eta in [0.,.25,.5,.75]:
            for n in [0,1,2,4]:
                nl=np.mean([delayed_gain(h,eta,n,s*width) for s in (-1,1)])
                theory=(1-eta)**5*(grid_fraction(n) if n else 1)
                leading=b*b*width*width*h**5/(20*rho)
                ts.append(dict(H_h=h,relative_delay=eta,n_holds=n,nonlinear_gain=nl,
                   leading_full_early=leading,normalized_gain=nl/leading,predicted_fraction=theory))
    for r in [1,2,3]:
        for h in [.25,.1,.05]:
            pred=1/((factorial(r)**2)*(2*r+1))
            fitted=chain_coefficient(r,h)
            ck.append(dict(relative_degree=r,H=h,theoretical_coefficient=pred,
                          optimal_LQ_coefficient=fitted,fraction=fitted/pred))
    write('delay_grid_check.csv',ts);write('relative_degree_check.csv',ck)
if __name__=='__main__':
    main()
