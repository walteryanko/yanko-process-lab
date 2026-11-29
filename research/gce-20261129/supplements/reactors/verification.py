"""Independent integrations, Gaussian risk quadrature and process-noise crossover."""
import ctypes
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time

import numpy as np
import pandas as pd
from scipy.integrate import quad, solve_ivp
from scipy.special import ndtr
from scipy.stats import norm

from reactor_pairs import CFG, HERE, derivative, eb, simulation_clock, write_table


def radau_trace(plant, law, start, factor, feed, times):
    def f(t,z):
        return derivative(plant,law,feed,np.array([factor]),z[None,None,:])[0,0]

    sol=solve_ivp(f,(0.,times[-1]),start,t_eval=times,method="Radau",rtol=4e-10,atol=2e-11)
    if not sol.success:
        raise RuntimeError(sol.message)
    return sol.y.T


def eb_native_checks(trace,case,law,lib):
    p=ctypes.POINTER(ctypes.c_double)
    lib.eb_step.argtypes=[p,p,ctypes.c_int,p,ctypes.c_int,p]
    lib.eb_step.restype=None
    lib.eb_initialize.argtypes=[ctypes.c_double]
    lib.eb_initialize(eb.TNOM)
    def ptr(x):return x.ctypes.data_as(p)
    kin=np.ones(3)
    def step(x,u):
        out=np.empty(5)
        lib.eb_step(ptr(x),ptr(u),int(law=="gradient_Q"),ptr(kin),32,ptr(out))
        return out
    maximum=0.
    for w in range(2):
        u=eb.U0.copy()
        u[1]*=case[5]
        x=np.ascontiguousarray(trace["prefix"][0,w])
        for target in trace["prefix"][1:,w]:
            x=step(x,u)
            maximum=max(maximum,np.max(np.abs(x-target)))
        for j in [0,len(trace["action"])//2,len(trace["action"])-1]:
            u2=u.copy()
            u2[0]*=trace["action"][j]
            xx=x.copy()
            for target in trace["state"][1:,j,w]:
                xx=step(xx,u2)
                maximum=max(maximum,np.max(np.abs(xx-target)))
    return maximum


def independent_bayes(cost,d):
    # Integrate raw class-conditional losses in midpoint measurement coordinates.
    # Direct winner search here is independent of posterior-cell construction.
    def f(z):
        a=np.exp(-.5*(z+d/2)**2)
        b=np.exp(-.5*(z-d/2)**2)
        return np.min(a*cost[:,0]+b*cost[:,1]) / (2*np.sqrt(2*np.pi))
    lim=12.+d/2
    splits=[]
    # Raw Gaussian densities interchange the weighted losses of actions i,j
    # at exp(d z)=-(c0_i-c0_j)/(c1_i-c1_j). Shell every crossing, without
    # selecting an envelope or reusing posterior-action probabilities.
    if d>1e-12:
        for j in range(len(cost)):
            di=cost[:j]-cost[j]
            interior=di[:,0]*di[:,1]<0
            crossing=np.log(-di[interior,0]/di[interior,1])/d
            splits.extend(crossing[abs(crossing)<lim].tolist())
    splits=np.unique(np.r_[np.arange(-lim,lim,.7)[1:],splits])
    return quad(f,-lim,lim,points=splits,epsabs=2e-11,epsrel=2e-11,limit=4000)[0]


def crossover(out):
    p=.28**2
    r=.10**2
    sym=pd.read_csv(out/"pg_symmetry_checks.csv")
    dec=float(sym.loc[sym.case=="central","decay_per_hour"].iloc[0])
    tau=.09
    a=np.exp(-dec*tau)
    b=(a*p)**2/(p+r)
    qstar=.5*(b+np.sqrt(b*b+4*b*r))-a*a*p
    rows=[]
    # Independent evaluations of Schur-complement conditioning and Monte Carlo.
    rng=np.random.default_rng(261129171)
    n=200000
    prior,eps,old_measurement,late_measurement=rng.standard_normal((4,n))
    for q in np.linspace(0,3*qstar,31):
        pt=a*a*p+q
        old_post=pt-(a*p)**2/(p+r)
        late_post=pt-pt*pt/(pt+r)
        z0=np.sqrt(p)*prior
        zt=a*z0+np.sqrt(q)*eps
        y0=z0+np.sqrt(r)*old_measurement
        yt=zt+np.sqrt(r)*late_measurement
        e0=zt-(a*p/(p+r))*y0
        et=zt-(pt/(pt+r))*yt
        # Independent joint Gaussian Cholesky Schur complements.
        cov=np.array([[pt,a*p],[a*p,p+r]])
        perm=cov[[1,0],:][:,[1,0]]
        chk=np.linalg.cholesky(perm)[-1,-1]**2
        if not np.isclose(old_post,chk):
            raise ArithmeticError("conditional covariance mismatch")
        rows.append(dict(a=a,p=p,r=r,q=q,qstar=qstar,old_variance=old_post,fresh_variance=late_post,
                         old_variance_MC=np.mean(e0**2),fresh_variance_MC=np.mean(et**2),
                         paired_difference_MC=np.mean(e0**2-et**2),
                         paired_difference_MC_se=np.std(e0**2-et**2,ddof=1)/np.sqrt(n),draws=n))
    write_table(out/"assay_process_noise.csv",rows)
    return dict(a=a,p=p,r=r,qstar=qstar,sigma_star=float(np.sqrt(qstar)))


def main():
    out=HERE/"results"
    starts=time.perf_counter()
    risks=pd.read_csv(out/"decisions.csv",keep_default_na=False)
    grids=pd.read_csv(out/"objective_grid.csv",keep_default_na=False)
    audit=[]
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        subprocess.run(["cc","-O2","-shared","-fPIC",str(HERE/"inputs"/"eb_nov26.c"),"-lm","-o",str(tmp/"r1.so")],check=True)
        lib=ctypes.CDLL(str(tmp/"r1.so"))
        for plant in CFG["families"]:
            for law in CFG["thermal_laws"][plant]:
                for family in CFG["families"][plant]:
                    for case in CFG["cases"]:
                        c=case[0]
                        data=np.load(out/"traces"/f"{plant}_{law}_{family}_{c}.npz")
                        key=dict(plant=plant,law=law,pair=family,case=c)
                        feed=case[5]
                        error=0.
                        # Each test uses a fresh, independent integration for one action in each world.
                        for w in range(2):
                            x0=data["prefix"][0,w]
                            if len(data["prefix_t"])>1:
                                pre=radau_trace(plant,law,x0,1.,feed,data["prefix_t"])
                                error=max(error,np.max(abs(pre-data["prefix"][:,w])))
                                x0=pre[-1]
                            j=0 if w==0 else len(data["action"])-1
                            dst=radau_trace(plant,law,x0,data["action"][j],feed,data["time"])
                            error=max(error,np.max(abs(dst-data["state"][:,j,w])))
                        c_error=eb_native_checks(data,case,law,lib) if plant=="EB" else None
                        audit.append(dict(**key,check="independent_Radau_and_archived_C",error=error,
                                          native_C_RK4_32substeps_error=c_error))
                        if c not in ["central","large_feed_down"]:
                            continue
                        gg=grids[(grids.plant==plant)&(grids.law==law)&(grids.pair==family)&(grids.case==c)]
                        gg=gg.sort_values(["action_factor","world"])
                        cost=gg.cost.to_numpy().reshape(-1,2)
                        temp=gg.Tmax.to_numpy().reshape(-1,2)
                        cost=cost[temp.max(axis=1)<=CFG["temperature_study_limits"][plant]+1e-10]
                        rr=risks[(risks.plant==plant)&(risks.law==law)&(risks.pair==family)&(risks.case==c)&
                                 (risks.guard=="screened_temperature")&(risks.grid_size==CFG["action_grid"])]
                        for row in rr.itertuples():
                            direct=independent_bayes(cost,row.d_mahalanobis)
                            audit.append(dict(**key,check="direct_mixture_quadrature",design=row.design,
                                              error=abs(direct-row.Bayes_J)))
    write_table(out/"verification.csv",audit)
    gap=crossover(out)
    a=pd.DataFrame(audit)
    report=dict(
        independent_rad_max_absolute=float(a[a.check=="independent_Radau_and_archived_C"].error.max()),
        max_Nov26_C_RK4_32substeps_absolute=float(a.native_C_RK4_32substeps_error.max()),
        direct_quadrature_max_absolute=float(a[a.check=="direct_mixture_quadrature"].error.max()),
        n_direct_quadratures=int(sum(a.check=="direct_mixture_quadrature")),
        n_ode_configurations=int(sum(a.check=="independent_Radau_and_archived_C")),
        qstar_example=gap,
        seconds=time.perf_counter()-starts)
    if report["independent_rad_max_absolute"]>1e-7 or report["max_Nov26_C_RK4_32substeps_absolute"]>2e-6 or report["direct_quadrature_max_absolute"]>3e-7:
        raise ArithmeticError(report)
    (out/"verification.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))


if __name__=="__main__":
    main()
