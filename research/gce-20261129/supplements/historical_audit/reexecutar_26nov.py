"""Re-execute frozen historical code in a private temporary directory; never overwrite its inputs.

 python reexecutar_26nov.py [PG|EB|EB-completo] EXTRACTED_26_NOV_PACKAGE OUTPUT_DIR
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from itertools import product
from pathlib import Path
from time import perf_counter

os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
import numpy as np
import pandas as pd
import scipy


def compare(a,b,keys,metrics):
    a=a.set_index(keys).sort_index(); b=b.set_index(keys).loc[a.index].sort_index()
    if not a.index.is_unique or not b.index.is_unique: raise ValueError('Nonunique episode identifier')
    records=[]
    for m in metrics:
        left=a[m].astype(float);right=b[m].astype(float)
        err=np.abs(left-right)
        if (m in ('complete','steps','excesso_160F')):
            checked=bool((err==0).all())
        else:
            checked=bool(np.isclose(left,right,atol=2e-8,rtol=2e-8).all())
        records.append(dict(metric=m,episodes=len(a),mean_archived=right.mean(),mean_new=left.mean(),max_abs_difference=err.max(),match_with_tolerances=checked))
    return records


def pg_run(pkg,tmp):
    p=pkg/'PG_dissertacao'; names=['pg_banco.py','pg_blocos.py']
    for n in names:shutil.copy2(p/n,tmp/n)
    completed=subprocess.run([sys.executable,str(tmp/'pg_banco.py'),'--confirmacao'],cwd=tmp,capture_output=True,text=True)
    if completed.returncode:raise RuntimeError(completed.stderr)
    a=pd.read_csv(tmp/'banco_confirmacao_episodios.csv');b=pd.read_csv(p/'banco_confirmacao_episodios.csv')
    if len(a)!=2048:raise ValueError('Incomplete PG confirmation')
    keys=['cenario','semente','metodo','supervisor'];ms=['IAE','RMSE','TV','pico_F','excesso_160F','probabilidade_adaptativo_final']
    return compare(a,b,keys,ms),[p/n for n in names],len(a),'8 fixed scenarios × all 32 seeds (1901–1932) × 4 algorithms × 2 safety supervisor settings'


def eb_run(pkg,tmp,full=False):
    p=pkg/'EB_R1';names=['model.py','campaign.py','kernel.c']
    for n in names:shutil.copy2(p/n,tmp/n)
    subprocess.run(['cc','-O3','-fPIC','-shared',str(tmp/'kernel.c'),'-lm','-o',str(tmp/'kernel.so')],check=True,capture_output=True)
    sys.path.insert(0,str(tmp))
    import campaign
    campaign.initialize();campaign.check()
    scenarios = campaign.SCENARIOS if full else ['nominal','benzeno','reciclo','cinetica']
    seeds = range(3987715,3987739) if full else [3987715,3987738]
    configs = [('informado','PI'),('posto2','regime'),('posto2','regime_modelo')] if full else [('informado','PI'),('posto2','regime_modelo')]
    tasks=[(law,s,seed,o,c) for law,s,seed,(o,c) in product(range(2),scenarios,seeds,configs)]
    a=pd.DataFrame([campaign.episode(t) for t in tasks]);b=pd.read_csv(p/'final.csv')
    keys=['law','scenario','seed','observer','controller'];ms=['iae','rmse','iae_post','rmse_post','valve_tv','tmin','tmax','steps','complete']
    setting = 'full confirmation, two thermal laws × six scenarios × 24 seeds × three architectures' if full else 'first and last frozen seeds (3987715/3987738), two thermal laws, four scenarios including kinetic stress, final competitor and informed reference'
    return compare(a,b,keys,ms),[p/n for n in names],len(a),setting


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('reactor',choices=['PG','EB','EB-completo']);parser.add_argument('pkg',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    start=perf_counter()
    with tempfile.TemporaryDirectory() as td:
        if args.reactor=='PG':
            records,files,n,setting=pg_run(args.pkg.resolve(),Path(td))
        else:
            records,files,n,setting=eb_run(args.pkg.resolve(),Path(td),full=args.reactor=='EB-completo')
    elapsed=perf_counter()-start;pd.DataFrame(records).to_csv(args.output/f'reexec_{args.reactor}.csv',index=False,float_format='%.15g')
    report={'reactor':args.reactor,'setting':setting,'episodes':n,'elapsed_s':elapsed,'cpu_budget':'single worker, BLAS/OMP=1','runtime':{'platform':platform.platform(),'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'scipy':scipy.__version__},'source_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files},'all_compared_metrics_within_tolerance':all(r['match_with_tolerances'] for r in records),'atol':2e-8,'rtol':2e-8}
    (args.output/f'reexec_{args.reactor}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False))
    if not report['all_compared_metrics_within_tolerance']:sys.exit(1)

if __name__=='__main__':main()
