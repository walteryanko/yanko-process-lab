"""Reanálise de políticas ProcessLab de PG. Execute nesta pasta com Python 3.10+, numpy e pandas.
Entrada padrão: arquivo público ao proprietário com métricas fornecido neste pacote.
Opcional: python selecionar.py --xlsx ../campaign.xlsx extrai as planilhas originais (openpyxl).
"""
from pathlib import Path
import argparse
import hashlib
import numpy as np
import pandas as pd

FILES = Path(__file__).resolve().parent
METHODS = ["nominal","adaptativo","inversao"]
METRICS = ["iae","rmse","tv"]
KEY = ["fonte","ensaio","condicao","semente","teto"]

def extract(path):
    import openpyxl
    if hashlib.sha256(path.read_bytes()).hexdigest() != "19fa8f46ca29ff6b9957c6a3a946f21ac40f7810cb9d4250af077be3f300daaf":
        raise ValueError("A planilha difere da edição analisada.")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    sample = {}
    for sheet, baseline in [("Pares NMPC nominal", "nominal"), ("Pares NMPC adaptativo", "adaptativo")]:
        for row in list(wb[sheet].values)[6:]:
            source, scenario, condition, seed, cap = row[:5]
            key = (source, scenario, condition, seed, int(cap=="Sim"))
            for method, offset in [(baseline,1),("inversao",0)]:
                values = tuple(row[n+offset] for n in [5,7,16,14,19])
                full_key = (*key,method)
                if full_key in sample and sample[full_key]!=values:
                    raise ValueError(f"Candidato diferente de uma aba para outra em {key}")
                sample[full_key]=values
    cols = KEY+["metodo","iae","rmse","tv","pico_K","excedeu"]
    frame=pd.DataFrame([(*key,*vals) for key,vals in sample.items()],columns=cols)
    frame.sort_values(KEY+["metodo"]).to_csv(FILES/"episodios_pg.csv",index=False)

def fit_policy(train, weight):
    """Choose a controller before an episode using only the cap-active flag."""
    choices={}
    train=train.copy()
    train["score"]=np.maximum(train["r_iae"],train["r_rmse"])+weight*train["r_tv"]
    for cap, block in train.groupby("teto"):
        ranking=block.groupby("metodo").agg(excess=("excedeu","mean"), loss=("score","mean"))
        # All three candidates in each episode always share the same operating constraints.
        cols=["excess","loss"] if cap else ["loss"]
        choices[cap]=ranking.sort_values(cols,kind="stable").index[0]
    return choices

def analyze():
    df=pd.read_csv(FILES/"episodios_pg.csv")
    assert len(df)==1728 and df[KEY+["metodo"]].duplicated().sum()==0
    for c in METRICS:
        baselines=df[df.metodo=="nominal"][KEY+[c]].rename(columns={c:f"base_{c}"})
        df=df.merge(baselines,on=KEY,validate="many_to_one")
        df["r_"+c]=df[c]/df["base_"+c]
    # No chemical state, enthalpy, plant disturbance or future noise is a policy input.
    # Cross-validation is retrospective, not a fresh confirmatory simulation.
    seeds=sorted(df.semente.unique())
    results=[]
    choices=[]
    for protocol in ["semente","ensaio_e_semente"]:
        for w in [0,.1,.25,.5,1.]:
            parts=[]
            for seed in seeds:
                held=df[df.semente==seed]
                for source, test in held.groupby("fonte"):
                    train=df[df.semente!=seed]
                    if protocol=="ensaio_e_semente":
                        train=train[train.fonte!=source]
                    chosen=fit_policy(train,w)
                    sel=test[test.metodo==test.teto.map(chosen)].copy()
                    assert len(sel)==6 and sel[KEY].duplicated().sum()==0
                    parts.append(sel)
                    choices.append((protocol,w,seed,source,int(sel.teto.iloc[0]),sel.metodo.iloc[0]))
            combined=pd.concat(parts)
            assert len(combined)==576
            results.append((protocol,w,"selecionada",combined))
    for method,block in df.groupby("metodo"):
        results.append(("fixo",np.nan,method,block))
    rows=[]
    for protocol,w,method,block in results:
        ratios=block[["r_"+m for m in METRICS]]
        mi, mr, mt = ratios.median()
        cand=block[block.teto==1]
        dual=(ratios.r_iae.lt(1)&ratios.r_rmse.lt(1)).sum()
        row=[protocol,w,method,len(block),dual,mi,mr,mt,int(cand.excedeu.sum()),len(cand)]
        row += [sum(block.metodo==m) for m in METHODS]
        row += [ratios.r_iae.max(),ratios.r_rmse.max(),ratios.r_tv.max()]
        rows.append(row)
    out=pd.DataFrame(rows,columns=["protocolo","lambda","politica","episodios","melhorou_ambos_vs_nominal","mediana_IAE_rel","mediana_RMSE_rel","mediana_TV_rel","excessos","episodios_limitados",*METHODS,"max_IAE_rel","max_RMSE_rel","max_TV_rel"])
    out.to_csv(FILES/"selecao_pg.csv",index=False)
    pd.DataFrame(choices,columns=["protocolo","lambda","semente_teste","ensaio_teste","teto","metodo_escolhido"]).to_csv(FILES/"decisoes_pg.csv",index=False)
    # Independently check all three pairwise comparisons and optional movement in the Pareto definition.
    wide=df.set_index(KEY+["metodo"])[METRICS+["excedeu"]].unstack("metodo")
    pairs=[]
    for a in METHODS:
        for b in METHODS:
            if a==b:continue
            ax=wide.xs(a,axis=1,level=1)
            bx=wide.xs(b,axis=1,level=1)
            rel=ax[METRICS]/bx[METRICS]
            pareto2=(ax[METRICS[:2]]<bx[METRICS[:2]]).all(axis=1)
            pareto3=(ax[METRICS]<bx[METRICS]).all(axis=1)
            pairs.append((a,b,len(ax),sum(pareto2),sum(pareto3),*rel.median()))
    pd.DataFrame(pairs,columns=["politica","comparador","episodios","reduziu_IAE_e_RMSE","reduziu_IAE_RMSE_TV","mediana_IAE_rel","mediana_RMSE_rel","mediana_TV_rel"]).to_csv(FILES/"comparacoes_pg.csv",index=False)
    print(out.to_string(index=False))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--xlsx",type=Path)
    args=parser.parse_args()
    if args.xlsx:
        extract(args.xlsx)
    analyze()
