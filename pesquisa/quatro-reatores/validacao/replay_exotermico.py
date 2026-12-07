"""Reprocess raw T measurement and plant input of both fixed closed loops, open loop."""
from pathlib import Path
import importlib.util
import json
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
d = ROOT/"exotermico"
spec = importlib.util.spec_from_file_location("cstr", d/"campaign.py")
sim = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sim)


def replay(est,trace):
    mix = sim.Mixture(est) if est.startswith("MIX") else None
    state,aux = sim.est_init(est) if mix is None else (None,None)
    sqerr = 0.
    for t,ref,c,online,t_actual,y,act,tf,cf,g in trace:
        if mix is not None:
            state = mix.correct(y)
        elif est.startswith("LKF"):
            A,B,G=aux
            state += G*(y-state[1])
        else:
            gain=aux[:,1]/(aux[1,1]+sim.R)
            state += gain*(y-state[1])
            aux=aux-np.outer(gain,aux[1,:])
        sqerr += (state[0]-c)**2
        if mix is not None:
            mix.forecast(act)
        elif est.startswith("LKF"):
            origin=np.array([sim.CS,340.,0.])
            state=origin+A@(state-origin)+B*(act-sim.US)
        else:
            aux=sim.ekf_forecast(state,aux,est,act)
    return np.sqrt(sqerr/len(trace))


def run():
    finalist = tuple(json.loads((d/"frozen.json").read_text())["winner"])
    rows=[]
    for gen_label,pair in [("baseline",sim.BASE),("finalist",finalist)]:
        for sc in sim.SCEN:
            for seed in sim.TEST:
                met,trace=sim.episode(*pair,sc,seed,trace=True)
                for e_lab,est in [("baseline",sim.BASE[0]),("finalist",finalist[0])]:
                    off = replay(est,trace)
                    if e_lab==gen_label and not np.isclose(met[0],off,rtol=1e-10,atol=1e-13):
                        raise AssertionError(f"Online vs replay mismatch in {est} / {sc} / {seed}")
                    rows.append(dict(generator=gen_label,estimator=e_lab,scenario=sc,seed=seed,rmse_C=off))
    df=pd.DataFrame(rows)
    df.to_csv(ROOT/"validacao"/"replay_exotermico.csv",index=False)
    print(df.groupby(["generator","estimator"]).rmse_C.mean())
if __name__ == "__main__":
    run()
