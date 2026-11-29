"""python recontar_outubro.py /path/to/yanko-process-lab OUTPUT_DIRECTORY"""
import argparse
import hashlib
import io
import subprocess
from pathlib import Path

import pandas as pd

COMMIT='165690cb13a5c4f903193bc2e8e5b1967594d916'
PREFIX='research/pg_information_control_frontier/results/'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('repository',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    rows=[]
    for filename,shape in [('episodes.csv',5320),('confirmation.csv',400)]:
        src=subprocess.check_output(['git','-C',str(a.repository),'show',COMMIT+':'+PREFIX+filename]);f=pd.read_csv(io.BytesIO(src));assert len(f)==shape and not f.duplicated(['scenario','method','seed']).any()
        keys=['scenario','seed']; baseline=f[f.method=='B1_ukf'].set_index(keys).sort_index()
        for method,group in f.groupby('method'):
            g=group.set_index(keys).sort_index();assert baseline.index.equals(g.index)
            win=(g.IAE<baseline.IAE)&(g.RMSE_CC<baseline.RMSE_CC)
            rows.append(dict(source=filename,source_sha256=hashlib.sha256(src).hexdigest(),method=method,n=len(g),seed_clusters=len(set(g.index.get_level_values('seed'))),mean_iae=g.IAE.mean(),mean_rmse_cc=g.RMSE_CC.mean(),mean_ISE=g.ISE.mean(),mean_ITAE=g.ITAE.mean(),mean_TV=g.total_variation.mean(),mean_samples=g.samples.mean(),mean_estimator_ms=g.estimator_ms.mean(),mean_decision_ms=g.decision_ms.mean(),n_both_vs_B1=int(win.sum()),n_both_TV_vs_B1=int((win&(g.total_variation<=baseline.total_variation)).sum())))
    pd.DataFrame(rows).to_csv(a.output/'outubro_metricas.csv',index=False,float_format='%.10g')

if __name__=='__main__':main()
