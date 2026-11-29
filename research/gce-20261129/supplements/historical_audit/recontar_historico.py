"""Independent paired audit. Run python recontar_historico.py INPUT_DIR OUTPUT_DIR.

INPUT_DIR contains the extracted 26-Nov bundle as ProcessLab_Codigo_e_Resultados/
and the original November workbooks. It can also contain just the bundle or just
the workbooks. Only metadata and group statistics are written to OUTPUT_DIR.
"""
import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook


METRICS = ('iae', 'rmse', 'tv')


def emit(rows, out):
    if not rows:
        return
    pd.DataFrame(rows).to_csv(out, index=False, float_format='%.10g')


def stats(group):
    keys = [m for m in METRICS if f'{m}_a' in group]
    joint = (group.iae_a < group.iae_b) & (group.rmse_a < group.rmse_b)
    result = {'n': len(group), 'joint_strict': int(joint.sum())}
    for m in keys:
        cand, base = group[m + '_a'], group[m + '_b']
        assert cand.notna().all() and base.notna().all() and (base >= 0).all()
        result[f'{m}_candidate_mean'] = cand.mean()
        result[f'{m}_reference_mean'] = base.mean()
        result[f'{m}_pct_ratio_means'] = 100 * (cand.mean() / base.mean() - 1)
        if (base > 0).all():
            result[f'{m}_pct_median_paired_ratio'] = 100 * ((cand / base).median() - 1)
    if 'tv' in keys:
        result['joint_strict_tv_no_higher'] = int((joint & (group.tv_a <= group.tv_b)).sum())
    return result


def sheet(path, name, header_index):
    wb = load_workbook(path, read_only=True, data_only=True)
    values = list(wb[name].values)
    wb.close()
    return values[header_index], [row for row in values[header_index + 1:] if row[0] is not None]


def pg22(path, output):
    result = []
    for sh in ('Pares NMPC nominal', 'Pares NMPC adaptativo'):
        h, rec = sheet(path, sh, 5)
        assert h[5].startswith('IAE candidato') and h[18].startswith('Razão')
        fr = pd.DataFrame(rec, columns=['origin','scene','condition','seed','cap','iae_a','iae_b','rmse_a','rmse_b', 'ri','rr','iexcel','rexcel','jexcel','tpeak_a','tpeak_b','tv_a','tv_b','rt','viol_a','viol_b'])
        assert len(fr) == 576 and not fr.duplicated(['scene', 'condition', 'seed']).any()
        assert ((fr.iae_a < fr.iae_b) & (fr.rmse_a < fr.rmse_b) == fr.jexcel).all()
        for label, group in [('todos',fr), ('com_teto',fr.loc[fr.cap=='Sim'])]:
            result.append(dict(reference=sh, sample=label, **stats(group), cap_viol_candidate=int(group.viol_a.sum()), cap_viol_reference=int(group.viol_b.sum())))
    emit(result, output/'pg22_recontagem.csv')


def eb22(path, output):
    h, rec = sheet(path, 'Episódios', 4)
    assert h[4].startswith('IAE base') and h[6].startswith('RMSE xEB base')
    df = pd.DataFrame(rec, columns=range(len(h)))
    df=df.loc[df[2]=='Banco_projecao_L100_blend16'].copy()
    df = df.rename(columns={0:'condition', 1:'scenario', 3:'seed', 4:'iae_b', 5:'iae_a', 6:'rmse_b', 7:'rmse_a', 10:'excel_joint'})
    assert not df.duplicated(['condition','scenario','seed']).any()
    assert ((df.iae_a<df.iae_b) & (df.rmse_a<df.rmse_b) == df.excel_joint).all()
    result = [dict(condition=c, scenario=s, **stats(g)) for (c,s),g in df.groupby(['condition','scenario'])]
    assert all(r['n']==48 for r in result)
    emit(result,output/'eb22_recontagem.csv')
    h, rec = sheet(path,'Duas leis térmicas',106)
    assert 'NMPC' in h[3] and 'H16' in h[4]
    out=[]
    for row in rec:
        if isinstance(row[2],int):
            assert np.isclose(row[5],1-row[4]/row[3]) and np.isclose(row[8],1-row[7]/row[6]);
            out.append(dict(law=row[0],scenario=row[1],n=row[2],H16_pct_iae_change=-100*row[5],H16_pct_rmse_change=-100*row[8],H16_joint=row[9]))
    assert len(out)==4 and sum(r['n'] for r in out)==192
    emit(out,output/'eb22_comparacao_NMPC40_agregados.csv')


def pair(df, candidate, comparator, keys, metric_cols):
    assert not df[candidate].duplicated(keys).any() and not df[comparator].duplicated(keys).any()
    keep=keys+list(metric_cols)
    a=df.loc[candidate,keep].rename(columns=metric_cols)
    b=df.loc[comparator,keep].rename(columns=metric_cols)
    out=a.merge(b,on=keys,validate='one_to_one',suffixes=('_a','_b'))
    assert len(out)==len(a)==len(b)
    return out


def audit26(bund, output):
    pg=pd.read_csv(bund/'PG_dissertacao/banco_confirmacao_episodios.csv')
    pg=pg.loc[pg.supervisor].copy()
    pgp=pair(pg,pg.metodo=='banco_media',pg.metodo=='adaptativo',['cenario','semente'], {'IAE':'iae','RMSE':'rmse','TV':'tv','excesso_160F':'viol'})
    assert len(pgp)==256
    emit([dict(group=name, **stats(g), cap_candidate=int(g.viol_a.sum()), cap_baseline=int(g.viol_b.sum())) for name,g in [('todos',pgp),*list(pgp.groupby('cenario'))]],output/'pg26_recontagem.csv')
    # Paired block bootstrap conditional on the eight specified scenarios; one draw keeps every scenario from a seed.
    seed_av=pgp.groupby('semente')[[f'{k}_{s}' for k in METRICS for s in ('a','b')]].mean()
    rng=np.random.default_rng(20261129); idx=rng.integers(0,len(seed_av),(10000,len(seed_av)))
    intervals=[]
    for m in METRICS:
        ratios=seed_av[m+'_a'].to_numpy()[idx].sum(axis=1)/seed_av[m+'_b'].to_numpy()[idx].sum(axis=1)
        low,high=np.quantile(ratios,[0.025,0.975]);intervals.append(dict(metric=m,low_95=low,high_95=high,blocks=len(seed_av),bootstrap_draws=len(idx)))
    emit(intervals,output/'pg26_ic_em_blocos.csv')
    eb=pd.read_csv(bund/'EB_R1/final.csv'); assert (eb.complete==1).all() and (eb.steps==400).all()
    ebp=pair(eb,(eb.observer=='posto2') & (eb.controller=='regime_modelo'),(eb.observer=='informado') & (eb.controller=='PI'),['law','scenario','seed'],{'iae':'iae','rmse':'rmse','valve_tv':'tv','iae_post':'iae_post','rmse_post':'rmse_post','tmin':'tmin','tmax':'tmax'})
    assert len(ebp)==288
    out=[]
    for (law,sc),g in ebp.groupby(['law','scenario']):
        r=stats(g)
        for m in ['iae_post','rmse_post']:
            r[m+'_pct_ratio_means']=100*(g[m+'_a'].mean()/g[m+'_b'].mean()-1)
        r.update(law=law,scenario=sc,minimum_candidate_T_C=g.tmin_a.min(),maximum_candidate_T_C=g.tmax_a.max(),below_coolant_140_85_C=int((g.tmin_a<140.85).sum()))
        out.append(r)
    emit(out,output/'eb26_recontagem.csv')
    reg=ebp[ebp.scenario.isin(['benzeno','reciclo'])]; assert len(reg)==96
    cells=sorted(set(zip(reg.law,reg.scenario))); mats=[]
    for law,sc in cells:
        g=reg[(reg.law==law)&(reg.scenario==sc)].sort_values('seed')
        assert len(g)==24
        mats.append(g[['iae_a','iae_b','rmse_a','rmse_b']].to_numpy())
    mats=np.array(mats); idx=rng.integers(0,24,(10000,24)); summed=mats[:,idx,:].sum(axis=2)
    maxrat=np.concatenate([summed[:,:,0]/summed[:,:,1],summed[:,:,2]/summed[:,:,3]],axis=0).max(axis=0)
    lo,hi=np.quantile(maxrat,[.025,.975]); obs=mats.mean(axis=1);r=max((obs[:,0]/obs[:,1]).max(),(obs[:,2]/obs[:,3]).max())
    emit([dict(primarios=96,seed_blocks=24,max_ratio_eight=r,low_95=lo,high_95=hi,joint=int(((reg.iae_a<reg.iae_b)&(reg.rmse_a<reg.rmse_b)).sum()),triple=int(((reg.iae_a<reg.iae_b)&(reg.rmse_a<reg.rmse_b)&(reg.tv_a<=reg.tv_b)).sum()))],output/'eb26_maximo_oito.csv')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    pg=a.input/'PG_Controle_Estimacao_Dados.xlsx';eb=a.input/'04_Dados_e_comparacoes.xlsx'; pk=a.input/'ProcessLab_Codigo_e_Resultados'
    if not any(f.exists() for f in (pg,eb,pk)): p.error('Expected at least one historical workbook or the extracted 26-Nov bundle')
    files=[]
    if pg.exists(): pg22(pg,a.output);files.append(pg)
    if eb.exists(): eb22(eb,a.output);files.append(eb)
    if pk.exists(): audit26(pk,a.output);files.extend([pk/'EB_R1/final.csv',pk/'PG_dissertacao/banco_confirmacao_episodios.csv'])
    emit([dict(source=f.name,bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in files],a.output/'hashes_entradas.csv')

if __name__ == '__main__':
    main()
