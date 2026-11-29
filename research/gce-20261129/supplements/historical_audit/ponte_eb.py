"""Cross-campaign EB comparison on a common nonlinear plant.

python ponte_eb.py EB22_DIRECTORY EB26_DIRECTORY OUTPUT_DIR [--workers 2]
Uses unmodified source from both bundles in a temporary directory. Seeding,
reference, plant noise, clipping, sampling clock and scoring follow 26 Nov.
"""
import argparse
import csv
import hashlib
import itertools
import json
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter, process_time

os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
sys.dont_write_bytecode=True
import numpy as np
import pandas as pd

ARMS=('PI_informado26','Regime26','H16_22','NMPC40_22')
REGULATORY=('benzeno','reciclo')
SCENES={'benzeno':'benzene_50','reciclo':'recycle_minus50','cinetica':'kinetics_noise'}


def load_benches(p22,p26):
    global campaign,trial,dualnmpc
    sys.path.insert(0,str(p26));import campaign
    subprocess.run(['cc','-O3','-fPIC','-shared',str(p26/'kernel.c'),'-lm','-o',str(p26/'kernel.so')],check=True)
    campaign.initialize();campaign.check()
    sys.path.insert(0,str(p22/'dupla_termica'));import run_dual as trial
    import nmpc_dual as dualnmpc
    dualnmpc.evaluator();dualnmpc.evaluator(True)
    assert np.allclose(campaign.BASE,trial.common.X0,rtol=1e-10,atol=1e-10)
    assert np.allclose(campaign.model.U0,trial.common.U0,rtol=1e-10,atol=1e-10)
    assert np.allclose(trial.common.OFF,[.006,.22,-.12,.04,1.5])
    assert abs(campaign.REF-trial.common.REF)<1e-12 and trial.common.DT==campaign.model.DT


def archived26_tape(typ,seed):
    rng=np.random.default_rng(seed+campaign.SCENARIOS.index(typ)*100000)
    noise=rng.standard_normal((400,8))
    for i,n in enumerate(noise):
        nom=campaign.model.U0.copy();kin=np.ones(3);amp=1
        if i>=200:
            if typ=='reciclo':nom[2]*=.5
            elif typ=='benzeno':nom[1]*=1.5
            elif typ=='cinetica':kin=np.array([1.25,.9,1.1]);amp=3
        yield i*campaign.model.DT,nom,campaign.REF,kin,1.+.01*amp*n[:4],.2*amp*n[4:7],1.5*n[7],(typ=='cinetica' and 220<=i<240)


def historical_on_common(law,typ,seed,arm,native22=False):
    # Historical finite horizon controllers use their entire original estimators and initial covariances.
    bank=trial.ModelBank('bank','wash_project',1.)
    ctl=dualnmpc.DualNMPC(bank) if arm=='NMPC40_22' else trial.make_control('blend16',trial.TSTEP,trial.thermal_step)
    tape=trial.common.tape(SCENES[typ],seed) if native22 else archived26_tape(typ,seed)
    truth=campaign.BASE.copy();previous=1.; records=[]; tmin=truth[4]; tmax=truth[4]
    for t,u,ref,kin,fac,tn,yn,miss in tape:
        flow=ctl.command(bank.x,u,ref) if arm=='NMPC40_22' else ctl.decide(bank.x,u,ref,bank.pg)
        if not (.04-2e-5<=flow<=2.+2e-5 and abs(flow-previous)<=.12002):
            raise ArithmeticError('common actuator bounds violated')
        du=abs(flow-previous);previous=flow
        cmd=u.copy();cmd[0]=campaign.model.U0[0]*flow
        applied=cmd.copy();applied[:4]*=fac;applied[4:]+=tn
        applied[0]=np.clip(applied[0],.04*campaign.model.F0[0],2*campaign.model.F0[0]);applied[3]=max(0.,applied[3])
        if native22:
            mid,nxt,tpeak=(trial.thermal_truth if law else trial.TTRUTH)(truth,applied,kin)
            st=abs(trial.common.fraction(truth)-ref); mi=abs(trial.common.fraction(mid)-ref)
            end=abs(trial.common.fraction(nxt)-ref); iae_inc=campaign.model.DT*(st+2*mi+end)/4
        else:
            nxt=campaign.plant_step(truth,applied,law,kin);tpeak=nxt[4]
            iae_inc=campaign.model.DT*abs(trial.common.fraction(nxt)-ref)
        if not np.isfinite(nxt).all() or not (0<nxt[4]<220):return dict(complete=0,steps=len(records),reason='true state outside the simulation domain')
        bank.update(cmd,np.nan if miss else nxt[4]+yn)
        if not np.isfinite(bank.x).all() or not (0<bank.x[4]<300):return dict(complete=0,steps=len(records),reason='estimated state outside the simulation domain')
        err=trial.common.fraction(bank.x)-trial.common.fraction(nxt)
        records.append((iae_inc,err*err,du));tmin=min(tmin,nxt[4]);tmax=max(tmax,tpeak);truth=nxt
    rec=np.array(records);return dict(complete=1,steps=len(rec),iae=rec[:,0].sum(),rmse=np.sqrt(rec[:,1].mean()),iae_post=rec[200:,0].sum(),rmse_post=np.sqrt(rec[200:,1].mean()),valve_tv=rec[:,2].sum(),tmin=tmin,tmax=tmax,optimizer_fallbacks=getattr(ctl,'fallbacks',0),optimizer_nonconverged=getattr(ctl,'nonconverged',0),reason='')


def endpoint26(task):
    law,typ,seed,arm=task
    w0=perf_counter();c0=process_time()
    try:
        if arm in ARMS[:2]:
            ob,ct=('informado','PI') if arm==ARMS[0] else ('posto2','regime_modelo')
            r=campaign.episode((law,typ,seed,ob,ct));r['optimizer_fallbacks']=0;r['optimizer_nonconverged']=0;r['reason']='' if r['complete'] else 'native 26-Nov termination'
        else:r=historical_on_common(law,typ,seed,arm)
    except Exception as e:
        r=dict(complete=0,steps=0,reason=f'{type(e).__name__}: {e}')
    r.update(law=campaign.LAW_NAMES[law],scenario=typ,seed=seed,arm=arm,cpu_ms_per_step=1000*(process_time()-c0)/max(1,r['steps']),wall_ms_per_step=1000*(perf_counter()-w0)/max(1,r['steps']))
    return r


def verify22(src22):
    # Independent replays on the old tape, including midpoint quadrature, check the port against native scores.
    old=src22/'dupla_termica'/'confirmacao_final';hs=pd.read_csv(old/'confirmation.csv');nm=pd.read_csv(old/'nmpc_dual_confirmation.csv')
    out=[]
    for (law,sc),arm in itertools.product([(0,'benzeno'),(1,'reciclo')],ARMS[2:]):
        rows=nm if arm=='NMPC40_22' else hs[hs.config=='Banco_projecao_L100_blend16'];cn=SCENES[sc]; dom='gradient' if law else 'constant';rec=rows[(rows['case']==cn)&(rows.plant_law==dom)&(rows.seed==970101)].iloc[0]
        test=historical_on_common(law,sc,970101,arm,native22=True)
        for a,b in [('iae','iae'),('rmse','rmse_xeb'),('valve_tv','tv_flow')]:
            discrepancy=abs(test[a]-rec[b]); passed=np.isclose(test[a],rec[b],rtol=2e-6,atol=1e-8)
            out.append(dict(arm=arm,law=dom,scenario=cn,metric=a,new=test[a],reference=rec[b],abs_difference=discrepancy,passed=passed))
    return pd.DataFrame(out)


def summarize(df):
    out=[]
    for (law,scenario),g in df.groupby(['law','scenario']):
        a=g[g.arm=='Regime26'].set_index('seed').sort_index()
        for name in ARMS:
            if name=='Regime26':continue
            b=g[g.arm==name].set_index('seed').sort_index();assert a.index.equals(b.index)
            ok=(a.complete==1)&(b.complete==1);aa=a[ok];bb=b[ok]
            r=dict(law=law,scenario=scenario,comparison=name,n_scheduled=len(a),n_complete=int(ok.sum()),n_joint=int(((aa.iae<bb.iae)&(aa.rmse<bb.rmse)).sum()),n_double_tv=int(((aa.iae<bb.iae)&(aa.rmse<bb.rmse)&(aa.valve_tv<=bb.valve_tv)).sum()))
            for m in ['iae','rmse','iae_post','rmse_post','valve_tv']:
                r[m+'_pct_change']=100*(aa[m].mean()/bb[m].mean()-1)
            out.append(r)
    return pd.DataFrame(out)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pkg22',type=Path);p.add_argument('pkg26',type=Path);p.add_argument('output',type=Path);p.add_argument('--workers',type=int,default=2);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    original=json.loads(Path(__file__).with_name('protocolo_ponte_eb.json').read_text());start=perf_counter();utc=datetime.now(timezone.utc).isoformat()
    with tempfile.TemporaryDirectory(prefix='gce-historical-') as tmp:
        base=Path(tmp);pkg22=base/'nov22';pkg26=base/'nov26';pkg26.mkdir()
        shutil.copytree(a.pkg22,pkg22,ignore=shutil.ignore_patterns('*.zip','*.pdf','*.xlsx','*.png','*.gz','*.html'))
        for f in ('kernel.c','model.py','campaign.py'):shutil.copy2(a.pkg26/f,pkg26/f)
        load_benches(pkg22,pkg26);checks=verify22(pkg22);checks.to_csv(a.output/'ponte_eb_verificacao_port.csv',index=False,float_format='%.15g')
        if not checks.passed.all():print(checks.to_string(index=False));raise RuntimeError('Native historical endpoint mismatch')
        cases=original['primary_scenarios']+original['stress_scenarios'];tasks=list(itertools.product(range(2),cases,original['seeds'],ARMS));t1=perf_counter()
        with mp.get_context('fork').Pool(processes=a.workers) as pool:rows=pool.map(endpoint26,tasks,chunksize=1)
        df=pd.DataFrame(rows).sort_values(['law','scenario','seed','arm']);df.to_csv(a.output/'ponte_eb_episodios.csv',index=False,float_format='%.15g')
        summarize(df).to_csv(a.output/'ponte_eb_contrastes.csv',index=False,float_format='%.10g')
        out={'utc_start':utc,'utc_finish':datetime.now(timezone.utc).isoformat(),'elapsed_s_including_replay_and_initialization':perf_counter()-start,'elapsed_s_common_new_episodes':perf_counter()-t1,'cpu_workers':a.workers,'openblas_omp_workers_per_process':1,'scheduled':len(tasks),'complete':int(df.complete.sum()),'sampling_interval_h':float(campaign.model.DT),'full_horizon_h':10,'disturbance_start_h':5,'regulation_target_R1_EB_mole_fraction':float(campaign.REF),'compilation_and_verification_before_timing':True,'port_checks_passed':bool(checks.passed.all()),'sha256_protocol':hashlib.sha256(Path(__file__).with_name('protocolo_ponte_eb.json').read_bytes()).hexdigest()}
        (a.output/'ponte_eb_execucao.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out,flush=True)

if __name__=='__main__':main()
