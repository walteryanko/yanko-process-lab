"""Benchmark batch A -> B -> C. Run with Python, NumPy, SciPy and CasADi."""
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import argparse
import csv
import json
import platform
from functools import lru_cache
from pathlib import Path
from time import perf_counter

import casadi as ca
import numpy as np
import scipy
from scipy.integrate import solve_ivp
from scipy.optimize import minimize

OUT = Path(__file__).resolve().parent
N = 40
DT = 1.0 / N
NODES, WEIGHTS = np.polynomial.legendre.leggauss(3)
NODES, WEIGHTS = (NODES + 1)/2, WEIGHTS/2
EST = ["ekf_fixo", "preditor", "ekf_cinetico"]
CTL = ["receita", "realimenta_A", "economico"]
BASE = (EST[0], CTL[0])
SCENARIOS = ["formacao_rapida", "formacao_lenta", "perda_intensa"]
OOD = "mudanca_intrabat"
SIG_A, SIG_B = .008, .012


def dump_csv(path, rows):
    with path.open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def json_save(filename, data):
    (OUT / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2))


def propagate(a, b, T, m1, m2, h, exp):
    # A is analytic. Solve the linear B balance by variation of constants.
    k1 = 4000.0 * exp(-2500.0/T) * m1
    k2 = 620000.0 * exp(-5000.0/T) * m2
    a_end = a / (1.0 + a * k1 * h)
    b_end = b * exp(-k2*h)
    for z, weight in zip(NODES, WEIGHTS):
        aq = a/(1.0 + a*k1*h*z)
        b_end += h * weight * k1 * aq**2 * exp(-k2*h*(1-z))
    return a_end, b_end


@lru_cache(None)
def step_fun():
    x = ca.SX.sym("x", 4)
    T = ca.SX.sym("T")
    a, b = propagate(x[0],x[1],T,ca.exp(x[2]),ca.exp(x[3]),DT,ca.exp)
    nxt = ca.vertcat(a,b,x[2],x[3])
    return ca.Function("step", [x,T], [nxt,ca.jacobian(nxt,x)])


@lru_cache(None)
def objective(n):
    temps = ca.SX.sym("temps", n)
    a0 = ca.SX.sym("a0")
    b0 = ca.SX.sym("b0")
    m1, m2 = ca.SX.sym("m1",n), ca.SX.sym("m2",n)
    a,b = a0,b0
    for i in range(n):
        a,b = propagate(a,b,temps[i],m1[i],m2[i],1/n,ca.exp)
    return ca.Function("objective", [temps,a0,b0,m1,m2],
                       [b,ca.gradient(b,temps)])


def optimum(a, m1, m2, init=None):
    n = len(m1)
    f = objective(n)
    guess = (np.linspace(375,320,n) if init is None else init).copy()
    # Scale the temperature to [0, 1] for the box solver.
    def value(v):
        y,grad = f(298+100*v,a,0,m1,m2)
        return -float(y), -100*np.asarray(grad).ravel()
    sol = minimize(value,(guess-298)/100,method="L-BFGS-B",jac=True,
                   bounds=[(0,1)]*n,
                   options={"ftol":2e-15,"gtol":5e-9,"maxiter":350,"maxls":50})
    if not sol.success:
        raise RuntimeError(sol.message)
    temp = 298 + 100*sol.x
    vgrad = np.array(sol.jac)
    projected = vgrad.copy()
    projected[(sol.x < 1e-8) & (vgrad > 0)] = 0
    projected[(sol.x > 1-1e-8) & (vgrad < 0)] = 0
    return temp, -sol.fun, float(np.max(np.abs(projected)))


def batch(scenario, seed):
    rng = np.random.default_rng(seed + 100000*([*SCENARIOS,OOD].index(scenario)+1))
    initial = rng.uniform(.86,1.14)
    intervals = {"formacao_rapida":(1.08,1.34,.76,1.03),
                 "formacao_lenta":(.68,.94,1.02,1.28),
                 "perda_intensa":(.92,1.13,1.28,1.58),
                 "mudanca_intrabat":(.87,1.16,.75,.95)}
    lo,hi,lb,ub = intervals[scenario]
    m1 = np.full(N, rng.uniform(lo,hi))
    m2 = np.full(N, rng.uniform(lb,ub))
    if scenario == OOD:
        m2[N//2:] *= rng.uniform(1.55,1.9)
    return initial,m1,m2,rng.normal(0,SIG_A,N+1),rng.normal(0,SIG_B,N+1)


def nominal_states(temps):
    a,b = 1.,0.
    result = [(a,b)]
    for T in temps:
        a,b = propagate(a,b,T,1.,1.,1/len(temps),np.exp)
        result.append((a,b))
    return np.array(result)


class Observer:
    def __init__(self, kind, mult, assay_period=8):
        self.assay_period = assay_period
        self.kind = kind
        self.x = np.array([1.,0.,0.,0.])
        prior = mult if kind=="ekf_cinetico" else 0.
        self.p = np.diag(np.square([.14,.001,prior,prior]))
        process = [0.0015,0.0025,0,0] if prior == 0 else [.0004,.0006,.001,.002]
        self.q = np.diag(np.square(process))

    def measure(self, ia, y_a, y_b):
        if self.kind == "preditor":
            return
        obs = [(0,y_a,SIG_A)]
        if self.assay_period and ia % self.assay_period == 0:
            obs.append((1,y_b,SIG_B))
        for i, value, sigma in obs:
            gain = self.p[:,i] / (self.p[i,i]+sigma*sigma)
            self.x += gain * (value-self.x[i])
            joseph = np.eye(4)
            joseph[:,i] -= gain
            self.p = joseph @ self.p @ joseph.T + sigma*sigma*np.outer(gain,gain)
        self.x[:2] = np.maximum(self.x[:2],0)
        self.x[2:] = np.clip(self.x[2:],np.log(.4),np.log(2.5))

    def predict(self,temp):
        state,jac = step_fun()(self.x,temp)
        self.x = np.asarray(state).ravel()
        if self.kind != "preditor":
            j = np.asarray(jac)
            self.p = j @ self.p @ j.T + self.q


def score_shifts(x, schedule, offsets):
    # Simultaneous rollout of shifted remaining recipes at the estimated kinetics.
    T = np.clip(schedule[None,:]+offsets[:,None],298,398)
    k1 = 4000*np.exp(x[2]-2500/T)
    k2 = 620000*np.exp(x[3]-5000/T)
    cumulative = np.cumsum(k1*DT,axis=1)
    a_start = x[0]/(1+x[0]*(cumulative-k1*DT))
    back = np.cumsum((k2*DT)[:,::-1],axis=1)[:,::-1]
    y = x[1]*np.exp(-back[:,0])
    for z,w in zip(NODES,WEIGHTS):
        aq = a_start/(1+z*DT*k1*a_start)
        y += w*DT*np.sum(k1*aq**2*np.exp(-back+z*k2*DT),axis=1)
    return y


def offset_control(x,schedule):
    coarse = np.arange(-42.,43.,6.)
    ctr = coarse[np.argmax(score_shifts(x,schedule,coarse))]
    fine = np.arange(-6.,7.,1.) + ctr
    fine = np.clip(fine,-45.,45.)
    return fine[np.argmax(score_shifts(x,schedule,fine))]


def simulate(config, kind, ctl, profile, nominal, data, oracle, save_trace=False):
    a,m1,m2,noise_a,noise_b = data
    b = 0.
    filt = Observer(kind,config["prior"],config.get("assay_period",8))
    temperatures = []
    residuals, tracking, trace = [], [], []
    offset = 0.
    start = perf_counter()
    for i in range(N+1):
        filt.measure(i,a+noise_a[i],b+noise_b[i])
        residuals.append(filt.x[1]-b)
        tracking.append(abs(b-nominal[i,1]))
        if i == N:
            temp = None
        elif ctl == "receita":
            temp = profile[i]
        elif ctl == "realimenta_A":
            temp = np.clip(profile[i]+config["kp"]*(filt.x[0]-nominal[i,0]),298,398)
        else:
            if i % config["period"] == 0:
                offset = offset_control(filt.x,profile[i:])
            temp = np.clip(profile[i]+offset,298,398)
        if save_trace:
            trace.append({"i":i,"time":i*DT,"A":a,"B":b,"A_hat":filt.x[0],"B_hat":filt.x[1],
                          "eta1_hat":np.exp(filt.x[2]),"eta2_hat":np.exp(filt.x[3]),
                          "T":temp,"B_assayed":bool(filt.assay_period and i%filt.assay_period==0)})
        if i == N:
            break
        temperatures.append(temp)
        a,b = propagate(a,b,temp,m1[i],m2[i],DT,np.exp)
        filt.predict(temp)
    perf = 1e3*(perf_counter()-start)/N
    return {"rmse":float(np.sqrt(np.mean(np.square(residuals)))),
            "rmse_no_assay":float(np.sqrt(np.mean(np.square(np.array(residuals)[np.arange(N+1)%8!=0])))),
            "regret":oracle-b,"B_final":b,"B_oracle":oracle,
            "iae_nominal":float(np.trapezoid(tracking,dx=DT)),
            "TV_K":float(np.sum(np.abs(np.diff(temperatures)))),
            "T_min":float(np.min(temperatures)), "T_max":float(np.max(temperatures)),
            "ms_step":perf},trace


def scores(rows):
    result = []
    base = np.array([[r["rmse"],r["regret"]] for r in rows
                     if (r["estimator"],r["controller"])==BASE]).mean(0)
    for e in EST:
        for c in CTL:
            subset = [r for r in rows if (r["estimator"],r["controller"])==(e,c)]
            if not subset:
                continue
            me,mc = np.array([[r["rmse"],r["regret"]] for r in subset]).mean(0)/base
            result.append(dict(estimator=e,controller=c,R_E=me,R_C=mc,score=max(me,mc),tie=(me+mc)/2))
    return sorted(result,key=lambda r:(r["score"],r["tie"],r["estimator"],r["controller"]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage",choices=["dev","test","all"],default="all")
    args = parser.parse_args()
    nominal_log = []
    for n in [20,40,80,160]:
        p,v,g = optimum(1,np.ones(n),np.ones(n))
        A,B = 1.,0.
        for t in p:
            k1,k2 = 4000*np.exp(-2500/t),620000*np.exp(-5000/t)
            sol = solve_ivp(lambda s,x: [-k1*x[0]**2,k1*x[0]**2-k2*x[1]],
                            (0,1/n),[A,B],method="DOP853",rtol=1e-11,atol=1e-13)
            A,B = sol.y[:,-1]
        nominal_log.append(dict(n=n,B_final=v,B_independent_DOP853=B,source=.6108,
                                delta_source=v-.6108,proj_grad=g))
        if n == N:
            profile = p
    dump_csv(OUT / "nominal_refinement.csv",nominal_log)
    nominal = nominal_states(profile)
    dump_csv(OUT / "nominal_trajectory.csv",[dict(time=i*DT,A=ab[0],B=ab[1],
             C=1-sum(ab),T_K=profile[i] if i<N else None) for i,ab in enumerate(nominal)])
    pairs = [(e,c) for e in EST for c in CTL]
    cache = {}
    def run(name, scenarios, seeds, config, subset, variant):
        rows = []
        for s in scenarios:
            for seed in seeds:
                if (s,seed) not in cache:
                    data = batch(s,seed)
                    temp,ref,grad = optimum(data[0],data[1],data[2],profile)
                    cache[s,seed] = data,ref,grad
                data,ref,grad = cache[s,seed]
                for e,c in subset:
                    vals,_ = simulate(config,e,c,profile,nominal,data,ref)
                    rows.append(dict(phase=name,variant=variant,scenario=s,seed=seed,
                                     estimator=e,controller=c,**vals,
                                     A0=data[0],k1_multiplier=data[1][0],k2_initial=data[2][0],
                                     k2_final=data[2][-1],oracle_proj_gradient=grad))
        return rows
    base_cfg = dict(prior=.22,period=5,kp=65.)
    if args.stage in ("dev","all"):
        coarse = run("screen",SCENARIOS,range(100,106),base_cfg,pairs,"coarse")
        first = scores(coarse)[0]
        e,c = first["estimator"],first["controller"]
        # Refine only the architecture selected by screening; holdout remains unopened.
        candidates = []
        from itertools import product
        for prior,period,kp in product([.12,.22,.38] if e=="ekf_cinetico" else [base_cfg["prior"]],
                                       [2,5,8] if c=="economico" else [base_cfg["period"]],
                                       [35.,65.,100.] if c=="realimenta_A" else [base_cfg["kp"]]):
            candidates.append(dict(prior=prior,period=period,kp=kp))
        stage2 = []
        opts = []
        for i,cfg in enumerate(candidates):
            rows = run("refine",SCENARIOS,range(200,206),cfg,list(dict.fromkeys([BASE,(e,c)])),str(i))
            score = next(r for r in scores(rows) if (r["estimator"],r["controller"])==(e,c))
            opts.append(dict(**score,**cfg,variant=i))
            stage2.extend(rows)
        best = sorted(opts,key=lambda r:(r["score"], r["tie"],r["variant"]))[0]
        cfg = {k:best[k] for k in base_cfg}
        freeze = dict(estimator=e,controller=c,config=cfg,selection=best,reference=BASE)
        json_save("freeze.json",freeze)
        dump_csv(OUT / "development.csv",coarse+stage2)
        dump_csv(OUT / "screen_scores.csv",scores(coarse))
        dump_csv(OUT / "refine_scores.csv",opts)
        print("FROZEN",freeze,flush=True)
    if args.stage in ("test","all"):
        freeze = json.loads((OUT/"freeze.json").read_text())
        cfg = freeze["config"]
        rows = run("test",SCENARIOS,range(900,924),cfg,pairs,"frozen")
        rows += run("ood",[OOD],range(1900,1924),cfg,pairs,"frozen")
        dump_csv(OUT / "episodes.csv",rows)
        summary = []
        for ph in ["test","ood"]:
            subset = [r for r in rows if r["phase"]==ph]
            for score in scores(subset):
                incr = [r for r in subset if (r["estimator"],r["controller"])==(score["estimator"],score["controller"])]
                metrics = {key:float(np.mean([r[key] for r in incr])) for key in
                           ["rmse","rmse_no_assay","regret","B_final","B_oracle","TV_K","ms_step"]}
                summary.append(dict(phase=ph,**score,**metrics))
        dump_csv(OUT / "summary.csv",summary)
        data,ref,_ = cache["formacao_lenta",900]
        trace = []
        for e,c in [BASE,(freeze["estimator"],freeze["controller"])]:
            _,tr = simulate(cfg,e,c,profile,nominal,data,ref,True)
            trace.extend(dict(estimator=e,controller=c,**r) for r in tr)
        dump_csv(OUT/"example_trajectory.csv",trace)
        json_save("checks.json",dict(min_regret=min(r["regret"] for r in rows),
             min_T=min(r["T_min"] for r in rows),max_T=max(r["T_max"] for r in rows),
             max_projected_gradient=max(r["oracle_proj_gradient"] for r in rows),
             numpy=np.__version__,scipy=scipy.__version__,casadi=ca.__version__,python=platform.python_version()))
        print("SUMMARY", [r for r in summary if (r["estimator"],r["controller"]) in
                           [BASE,(freeze["estimator"],freeze["controller"])]],flush=True)
if __name__ == "__main__":
    main()
