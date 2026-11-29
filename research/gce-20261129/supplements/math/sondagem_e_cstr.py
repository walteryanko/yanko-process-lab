"""Reproduce the binary sensing and linear first-order CSTR experiments.

Usage: python sondagem_e_cstr.py [--output DIR] [--replicates N]
Requires NumPy, SciPy and Matplotlib. All artifacts are written under DIR.
"""
import argparse
import csv
import itertools
import json
import math
from functools import lru_cache
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy
from scipy.integrate import quad
from scipy.optimize import brentq


def sech(x):
    value = np.exp(-np.abs(x))
    return 2 * value / (1 + value * value)


@lru_cache(maxsize=None)
def mmse(clock, p=0.5):
    """1-D Gaussian quadrature for any two-point prior; absolute tails < 4e-33."""
    offset = 0.5 * math.log(p / (1-p))
    def integral(sign):
        return quad(
            lambda z: math.exp(-0.5*z*z) / math.sqrt(2*math.pi)
            * float(sech(offset + sign*clock + math.sqrt(clock)*z))**2,
            -12, 12, epsabs=2e-13, epsrel=2e-12, limit=140
        )[0]
    if p == 0.5:
        return integral(1)
    return p*integral(1) + (1-p)*integral(-1)


def spectral(clock):
    return quad(
        lambda w: float(sech(math.pi*w/2))*math.exp(-0.5*(1+w*w)*clock),
        0, np.inf, epsabs=2e-13, epsrel=2e-12, limit=140
    )[0]


def phi(v):
    if v == 0:
        return 0.0
    root = math.sqrt(v)
    return root * math.atanh(root)


def write_csv(filename, rows):
    with filename.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def calculations():
    horizon = 8
    q_by_v, reaction_constant, step = 0.12, 0.08, 1.0
    rate = q_by_v + reaction_constant
    A = math.exp(-rate*step)
    B = q_by_v/rate * (1-A)
    d0, state_cost, input_cost, terminal_cost = 0.25, 1.0, 0.15, 3.0
    sigma = np.array([.4, .14, .22, .12, .17, .1, .14, .09])
    t = np.arange(horizon)
    d = d0*A**t
    information = (d/sigma)**2
    P = np.empty(horizon+1)
    P[-1] = terminal_cost
    K, curvature = np.empty(horizon), np.empty(horizon)
    for j in reversed(t):
        curvature[j] = input_cost + B*B*P[j+1]
        K[j] = A*B*P[j+1]/curvature[j]
        P[j] = state_cost + A*A*P[j+1] - curvature[j]*K[j]**2
    alpha = curvature*(K*d)**2
    return A, B, K, P, curvature, d, information, sigma, alpha


def schedule_results(data):
    A, B, K, P, curvature, d, information, sigma, alpha = data
    values, rows = {}, []
    for size in range(len(d)+1):
        for schedule in itertools.combinations(range(len(d)), size):
            active = np.isin(np.arange(len(d)), schedule)
            clock = np.cumsum(information * active)
            risk = np.array([mmse(float(item)) for item in clock])
            gap = float(alpha @ risk)
            values[frozenset(schedule)] = gap
            rows.append(dict(times=" ".join(map(str,schedule)), count=size,
                oracle_gap=gap, min_partial_cost=gap+P[0]*d[0]**2,
                mse_state_time_mean=float(np.mean(d*d*risk))))
    # Check all one-element extensions, sufficient for all nested-set comparisons.
    full = frozenset(range(len(d)))
    min_slack, count = math.inf, 0
    for subset, cost in values.items():
        for j,k in itertools.combinations(sorted(full-subset),2):
            slack = cost - values[subset|{j}] - values[subset|{k}] + values[subset|{j,k}]
            min_slack = min(min_slack,slack)
            count += 1
    return values, rows, min_slack, count


def mc_validation(data, schedules, n, seed):
    rng = np.random.default_rng(seed)
    A, B, K, P, curvature, d, information, sigma, alpha = data
    theta = rng.choice([-1.,1.],size=n)
    sensor_z = rng.normal(size=(len(d),n))
    results = []
    for schedule in schedules:
        z = np.zeros(n)
        control_component = np.zeros(n)
        x = d[0]*theta
        stage_cost, squared_estimation = np.zeros(n), np.zeros(n)
        clock = 0.0
        clock_history = []
        upper_center = 0.0
        lower_feed = np.inf
        for t, gain in enumerate(K):
            if t in schedule:
                y = x + sigma[t]*sensor_z[t]
                z += d[t]*(y-control_component)/sigma[t]**2
                clock += information[t]
            clock_history.append(clock)
            est = control_component + d[t]*np.tanh(z)
            u = -gain*est
            upper_u = abs(gain)*(upper_center + d[t])
            lower_feed = min(lower_feed,1.0*(0.12+0.08)/0.12-upper_u)
            upper_center = abs(A-B*gain)*upper_center + abs(B*gain*d[t])
            stage_cost += x*x + .15*u*u
            squared_estimation += (x-est)**2/len(d)
            x = A*x + B*u
            control_component = A*control_component + B*u
        stage_cost += P[-1]*x*x
        regret = stage_cost - P[0]*d[0]**2
        risk=np.array([mmse(float(z)) for z in clock_history])
        row=dict(
            times=" ".join(map(str,sorted(schedule))), n=n, seed=seed,
            expected_gap=float(alpha @ risk), mc_gap=float(np.mean(regret)),
            gap_se=float(np.std(regret,ddof=1)/np.sqrt(n)),
            expected_mse_state=float(np.mean(d*d*risk)),
            mc_mse_state=float(np.mean(squared_estimation)),
            mse_state_se=float(np.std(squared_estimation,ddof=1)/np.sqrt(n)),
            feed_lower_bound=float(lower_feed),
        )
        for measure in ("gap","mse_state"):
            error = row["mc_"+measure]-row["expected_"+measure]
            se = row[measure+"_se"]
            row[measure+"_ci95_low"] = row["mc_"+measure]-1.96*se
            row[measure+"_ci95_high"] = row["mc_"+measure]+1.96*se
            if abs(error) > 6*se + 2e-12:
                raise AssertionError(f"Independent trajectories disagree with analytic {measure}")
        results.append(row)
    return results


def figure(out, rows, data, schedule_values):
    fig,axes=plt.subplots(1,3,figsize=(12.8,4.25))
    ax=axes[0]
    x=np.linspace(0,3,121)
    fixed=np.array([mmse(float(t)) for t in x])
    adaptive=np.array([1-brentq(lambda v: phi(v)-t,0,1-1e-12) if t else 1 for t in x])
    ax.plot(x,fixed,label="Orçamento por trajetória",color="#205581")
    ax.plot(x,adaptive,label="Orçamento em média",color="#bf582c",ls="--")
    ax.set(xlabel="Orçamento de informação",ylabel="MSE mínima de Θ",title="A. Sondagem binária")
    ax.legend(frameon=False,fontsize=8)
    ax=axes[1]
    labels=["1ª amostra","2ª amostra"]
    x=np.arange(2)
    for shift,p,color in ((-.17,.5,"#205581"),(.17,.1,"#bf582c")):
        rel=np.array([mmse(0.,p)-mmse(.05,p),mmse(.05,p)-mmse(.1,p)])
        ax.bar(x+shift,rel/rel[0],width=.32,label=f"p = {p:.1f}".replace(".",","),color=color)
    ax.axhline(1,ls=":",lw=.7,color="#555")
    ax.set(xticks=x,xticklabels=labels,ylabel="Ganho / ganho da 1ª",title="B. Efeito do prior")
    ax.legend(frameon=False,fontsize=8)
    ax=axes[2]
    q=np.arange(len(data[5])+1)
    best=np.array([min(v for s,v in schedule_values.items() if len(s)==k) for k in q])
    worst=np.array([max(v for s,v in schedule_values.items() if len(s)==k) for k in q])
    full_cost=schedule_values[frozenset()]
    ax.fill_between(q,100*best/full_cost,100*worst/full_cost,color="#aac0cf",alpha=.6,label="Agendas admissíveis")
    ax.plot(q,100*best/full_cost,"o-",color="#205581",ms=3,label="Melhor agenda fixa")
    ax.set(xlabel="Amostras químicas disponíveis",ylabel="Gap / gap só térmico (%)",title="C. CSTR de primeira ordem")
    ax.legend(frameon=False,fontsize=8)
    for ax in axes:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.17)
    fig.tight_layout(pad=1.3)
    fig.savefig(out/"frontiers.png",dpi=185)
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path(__file__).parent/"resultados")
    parser.add_argument("--replicates",type=int,default=60000)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    data=calculations()
    values, rows, slack, count=schedule_results(data)
    write_csv(args.output/"cstr_schedules.csv",rows)
    best_two=min((s for s in values if len(s)==2),key=values.get)
    validation=mc_validation(data,[frozenset(),frozenset({0}),best_two,frozenset(range(len(data[5])))],
                             args.replicates,2026112907)
    write_csv(args.output/"cstr_independent_validation.csv",validation)
    priors=[]
    for p in (.1,.2,.25,.5,.8,.9):
        m=2*p-1
        for h in (.005,.05,.2):
            first,second=mmse(0.,p)-mmse(h,p),mmse(h,p)-mmse(2*h,p)
            priors.append(dict(p=p,increment=h,first_gain=first,second_gain=second,
                second_minus_first=second-first,second_derivative_zero=2*(1-m*m)**2*(1-3*m*m)))
    write_csv(args.output/"prior_complementarity.csv",priors)
    clock_grid=np.linspace(0,4,81)
    envelope=[dict(clock=float(clock),fixed_path_mmse=mmse(float(clock)),
            expected_budget_mmse=(1-brentq(lambda v: phi(v)-clock,0,1-1e-12) if clock else 1),
            triangular_tv_floor=math.erfc(math.sqrt(clock/2)),
            spectral_mmse=spectral(float(clock)))
              for clock in clock_grid]
    write_csv(args.output/"gaussian_envelopes.csv",envelope)
    consistency=max(abs(row["fixed_path_mmse"]-row["spectral_mmse"]) for row in envelope)
    if consistency>2e-10 or slack < -1e-12:
        raise AssertionError("Failure of spectral or submodular check")
    info=dict(scipy=scipy.__version__,numpy=np.__version__,replicates=args.replicates,
              independent_seed=2026112907,schedules=len(values),
              submodular_checks=count,min_submodular_slack=slack,
              max_quadrature_disagreement=consistency,
              oracle_cost=float(data[3][0]*data[5][0]**2),
              baseline_gap=values[frozenset()],best_one=sorted(min((s for s in values if len(s)==1),key=values.get)),
              best_two=sorted(best_two),best_two_gap=values[best_two],
              all_gap=values[frozenset(range(len(data[5])))],reactor="synthetic isothermal first-order CSTR",
              reference_feed_mol_per_m3=5/3)
    (args.output/"summary.json").write_text(json.dumps(info,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    figure(args.output,priors,data,values)
    print(json.dumps(info,indent=2,ensure_ascii=False))


if __name__=="__main__":
    main()
