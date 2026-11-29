"""Check the marginal value of an initial signal in the homogeneous PG fibre.
Energy-positive objective. Nonlinear controls are feasible competitors; finite-horizon
LQ values are global for the linearization, not for the nonlinear plant.
"""
from pathlib import Path
import sys,csv
import numpy as np
from scipy.integrate import solve_ivp
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'models'))
import pg_source as pg

P=pg.Parameters(); X=pg.steady()['x']; U=pg.U0
D=pg.feed(U,P)[0]/P.V
width=.30;rho=1.
# w is relative coolant deviation. No finite-difference coefficient in the theorem.
k=P.k0*np.exp(-P.E/(P.R*(X[4]+P.arrhenius_offset)))
rT=k*X[0]*P.E/(P.R*(X[4]+P.arrhenius_offset)**2)
eta=P.UA/(U[1]*P.cpB)
heatcap=P.V*(X[:4]@np.array([P.cpA,P.cpB,P.cpC,P.cpM]))
b=rT*(U[1]*P.cpB*(U[2]-X[4])*(1.-(1+eta)*np.exp(-eta))/heatcap)
nom_rhs=pg.rhs(0.,X,U,P)


def nonlinear(h,m,hold):
    def ode(s,a):
        t=s*h
        w=(-b*m*h*h/(6*rho) if hold else -b*m*(h-t)**2/(2*rho))
        u=U.copy();u[1]*=1+w
        d=a[:6]
        # delta in stage cost relative to nominal. Nominal residual subtraction only
        # represents equilibrium in floating point; max absolute residual < 3e-13.
        dc=pg.rhs(t,X+d,u,P)-nom_rhs
        inc=2*m*np.exp(-D*t)*d[2]+d[2]**2+rho*w*w
        # Keep H^5-normalized increment at numerical scale O(1).
        return np.r_[h*dc,inc/h**4]
    sol=solve_ivp(ode,[0.,1.],np.zeros(7),method='DOP853',rtol=1e-10,atol=2e-14,max_step=.07)
    assert sol.success
    return -sol.y[-1,-1]*h**5


def lq(h):
    A,B,_=pg.jacobian(X,U,P)
    F=np.zeros((7,7));F[:6,:6]=A;F[-1,-1]=-D
    act=np.r_[B[:,1]*U[1],0.]
    C=np.array([0.,0.,1.,0.,0.,0.,1.])
    Q=np.outer(C,C)
    def ode(s,state):
        K,L=state.reshape((2,7,7))
        v=K@act
        outer=np.outer(v,v)/rho
        return h*np.stack([F.T@K+K@F+Q-outer,F.T@L+L@F+outer]).ravel()
    sol=solve_ivp(ode,[0,1],np.zeros(98),rtol=5e-12,atol=2e-20,method='DOP853',max_step=.04)
    assert sol.success
    return sol.y[-1,-1]


def main():
    rows=[]
    for h in [.04,.025,.016,.010,.0063,.004,.0025,.0016,.001,.00063,.0004,.00025]:
        k_lq=lq(h)
        for prob_flip in [0.,.15,.35,.5]:
            m=(1-2*prob_flip)*width
            coeff=b*b*m*m/(20*rho)
            expected=coeff*h**5
            shaped=(nonlinear(h,-m,False)+nonlinear(h,m,False))*.5
            hold=(nonlinear(h,-m,True)+nonlinear(h,m,True))*.5
            rows.append(dict(H_h=h,H_s=h*3600,prior_width=width,flip_prob=prob_flip,rho=rho,
                dilution_per_h=D,b_product_per_h2=b,variance_explained=m*m,
                leading_coefficient=coeff,gain_leading=expected,
                gain_shaped_nonlinear=shaped,gain_held_nonlinear=hold,gain_opt_lq=m*m*k_lq,
                ratio_shaped_to_leading=shaped/expected if m else '',
                ratio_held_to_shaped_leading=hold/expected if m else '',
                ratio_lq_to_leading=m*m*k_lq/expected if m else ''))
    with (BASE/'results'/'short_horizon.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

if __name__=='__main__':
    main()
