#!/usr/bin/env python3
"""Independent raw-history checks. Enumerate all 6^7 decision trees of depth three."""
import csv
import json
from fractions import Fraction as F
from importlib.metadata import version
from itertools import product
from pathlib import Path
import platform
from gcebench.decision import Design

ROOT=Path(__file__).resolve().parent
ACTIONS=tuple(product((-1,0,1),(0,1)))


def moves(design,action):
    u,d=action
    return design.probe if d else (design.drive if u!=0 else design.idle)


def conditional(prior, quality, positive):
    pp=quality if positive else 1-quality
    w=prior*pp+(1-prior)*(1-pp)
    return w, prior*pp/w if w else prior


def immediate(prior,action,price):
    u,d=action
    m=2*prior-1
    j=prior*(1-u)**2+(1-prior)*(-1-u)**2+price*d
    estimation=prior*(1-m)**2+(1-prior)*(-1-m)**2
    return (j,estimation,F(u*u))


def exhaustive_set(design, prior, h):
    if h==1:
        return {immediate(prior,a,design.price) for a in ACTIONS}
    outcomes=set()
    for a in ACTIONS:
        q=moves(design,a); immediate_vec=immediate(prior,a,design.price)
        wn,pn=conditional(prior,q,False);wp,pp=conditional(prior,q,True)
        neg=exhaustive_set(design,pn,h-1);pos=exhaustive_set(design,pp,h-1)
        for low,high in product(neg,pos):
            outcomes.add(tuple(base+wn*l+wp*r for base,l,r in zip(immediate_vec,low,high)))
    return outcomes


def weakly_leq(p,q):
    return all(a<=b for a,b in zip(p,q))


def main():
    s=Design.from_row(json.loads((ROOT/'scenarios.json').read_text())['scenarios'][0])
    all_triples=exhaustive_set(s,s.prior,3)
    with (ROOT/'results/binary_pareto.csv').open() as f:
        front={(F(r['exact_j']),3*F(r['exact_mse']),F(r['exact_drive_energy']))
               for r in csv.DictReader(f)}
    assert front<=all_triples
    assert all(any(weakly_leq(opt,row) for opt in front) for row in all_triples)
    assert all(not weakly_leq(a,b) for a in front for b in front if a!=b)
    with (ROOT/'results/binary_exact_rationals.csv').open() as f:
        rational=list(csv.DictReader(f))
    assert len(rational)==96
    for r in rational:
        get=lambda k:F(r[k])
        assert get('j')==get('bayes_envelope')+get('probe_cost')+get('immediate_action_premium')
        assert get('j')>=get('bayes_envelope')>=get('overlap_bound')
        assert get('j')>=get('policy_optimum')>=get('universal_floor')
    with (ROOT/'results/binary_validation_episodes.npz').open('rb') as f:
        import numpy as np
        raw=np.load(f)
        assert len(raw.files)==24 and all(raw[k].shape==(8192,2) for k in raw.files)
    report=dict(independent_history_policies_represented=6**7,
                distinct_achievable_three_objective_values=len(all_triples),
                verified_exact_nondominated_values=len(front),
                exact_policy_design_sensor_totals_checked=len(rational),
                mc_independent_design_episodes=8*8192,
                paired_policy_realizations=3*8*8192,
                python=platform.python_version(),numpy=version('numpy'),
                scipy=version('scipy'),matplotlib=version('matplotlib'))
    (ROOT/'results/audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,sort_keys=True))


if __name__=='__main__':main()
