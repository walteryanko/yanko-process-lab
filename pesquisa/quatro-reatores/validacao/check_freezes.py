"""Independent check of candidate choice using development rows only and split independence."""
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
ROOT = D.parent


def rank(data, cols, base):
    keys=["estimator","controller"]
    means=data.groupby(keys)[cols].mean()
    ratios=means.div(means.loc[base])
    summary=pd.DataFrame({"max":ratios.max(axis=1),"tie":ratios.mean(axis=1)})
    return summary.sort_values(["max","tie"],kind="stable")


def main():
    result=[]
    cfg=json.loads((D/"config.json").read_text())
    items={
        "Exotérmico":("exotermico",["development.csv","refinement.csv"],"frozen.json",["rmse","iae"]),
        "Neutralização":("neutralizacao",["episodes.csv"],"selection.json",["rmse","control"]),
        "Batelada":("batelada",["development.csv"],"freeze.json",["rmse","regret"]),
        "Van de Vusse":("serie",["refine.csv"],"selecao.json",["RMSE","IAE"])}
    for label,(prefix,inputs,freeze_file,cols) in items.items():
        sub=ROOT/prefix
        files=[sub/i for i in inputs]
        fpath=sub/freeze_file
        testpath=ROOT/cfg[label]["csv"]
        df=pd.concat([pd.read_csv(p) for p in files],ignore_index=True)
        holdout=pd.read_csv(testpath)
        if "split" in df:
            df=df[df.split=='train']
        if "split" in holdout:
            holdout=holdout[holdout.split.isin(cfg[label]["splits"])]
        if "phase" in holdout:
            holdout=holdout[holdout.phase.isin(cfg[label]["splits"])]
        if "phase" in df:
            seeds=set(df.seed)
        else:
            seeds=set(df.seed)
        if label=="Van de Vusse":
            seeds.update(pd.read_csv(sub/"train.csv").seed)
        assert not seeds.intersection(set(holdout.seed)), label
        freeze=json.loads(fpath.read_text())
        base=tuple(cfg[label]["baseline"].split("|"))
        expected=tuple(cfg[label]["winner"].split("|"))
        if label=="Batelada":
            screen=df[df.phase=="screen"]
            coarse=rank(screen,cols,base).index[0]
            data=df[df.phase=="refine"]
            scores=[]
            for variant,episode in data.groupby("variant"):
                z=rank(episode,cols,base).loc[coarse]
                scores.append((z["max"],z["tie"],int(variant),coarse))
            v,t,variant,selected=min(scores)
            assert variant==int(freeze["selection"]["variant"])
            assert min(rank(screen,cols,base)["max"])<=1
        else:
            ranked=rank(df,cols,base)
            selected=ranked.index[0]
            v=ranked.iloc[0]["max"]
        assert selected==expected, (label,selected,expected)
        lock=freeze.get("winner",(freeze.get("estimator"),freeze.get("controller")))
        assert tuple(lock)==expected
        result.append(dict(case=label,chosen="|".join(selected),development_score=v,
                           n_development_seed_labels=len(seeds),n_holdout_seed_labels=holdout.seed.nunique(),
                           intersection=0,freeze_sha256=sha256(fpath.read_bytes()).hexdigest(),
                           result_sha256=sha256(testpath.read_bytes()).hexdigest()))
    pd.DataFrame(result).to_csv(D/"freeze_checks.csv",index=False)

if __name__=="__main__":
    main()
