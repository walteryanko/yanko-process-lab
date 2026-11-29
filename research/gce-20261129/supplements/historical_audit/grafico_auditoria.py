"""python grafico_auditoria.py RESULT_DIR — produces two stand-alone figures."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def historical(out):
    data=pd.read_csv(out/'pg22_recontagem.csv'); pg26=pd.read_csv(out/'pg26_recontagem.csv'); eb26=pd.read_csv(out/'eb26_maximo_oito.csv').iloc[0]
    nominal,adaptive=(data[(data.reference==name)&(data['sample']=='todos')].iloc[0] for name in ['Pares NMPC nominal','Pares NMPC adaptativo']);p=pg26[pg26.group=='todos'].iloc[0]
    N=np.array([nominal.n,adaptive.n,p.n,eb26.primarios]);two=np.array([nominal.joint_strict,adaptive.joint_strict,p.joint_strict,eb26.joint]);three=np.array([nominal.joint_strict_tv_no_higher,adaptive.joint_strict_tv_no_higher,p.joint_strict_tv_no_higher,eb26.triple]);labels=['PG, 22 nov.\nNMPC nominal','PG, 22 nov.\nNMPC adaptativo','PG, 26 nov.\nEKF adaptativo','EB, 26 nov.\nPI informado'];ys=np.arange(4)[::-1]
    fig,ax=plt.subplots(figsize=(8.5,4.6));h=.28
    for counts,dy,c,label in [(two,h/2,'#027D7D','IAE e RMSE menores'),(three,-h/2,'#394B67','IAE e RMSE menores, TV sem aumento')]:
        xs=100*counts/N; ax.barh(ys+dy,xs,h*.90,color=c,label=label); 
        for y,x,num,tot in zip(ys+dy,xs,counts,N):ax.text(x+1,y,f'{int(num)}/{int(tot)}',va='center',fontsize=9,color='#24384A')
    ax.set_yticks(ys,labels);ax.set_xlim(0,118);ax.set_xticks([0,20,40,60,80,100]);ax.set_xlabel('Proporção de episódios emparelhados (%)');ax.legend(frameon=False,loc='lower center',bbox_to_anchor=(.53,-.35),ncol=2,fontsize=9);ax.spines[['top','right','left']].set_visible(False);ax.grid(axis='x',alpha=.17);ax.set_axisbelow(True);fig.subplots_adjust(bottom=.27,left=.22,right=.98,top=.88);fig.suptitle('Redução dos dois erros sob um teto de movimento da válvula',fontweight='bold',y=.96,fontsize=14)
    fig.savefig(out/'historico_comparadores.png',dpi=190,bbox_inches='tight');plt.close(fig)


def aliquot(out):
    cases=pd.read_csv(out/'aliquota_estagios.csv');sub=cases[(cases.d0==.15)&(cases.reference_shift==.06)].sort_values('k'); c=sub[sub.k==8].iloc[0]; xs=np.linspace(0,c.decision_h,100);dilution=-np.log(c.delta_half_at_decision/c.d0)/c.decision_h;info=np.minimum(1,c.d0*np.exp(-dilution*xs)/.15)
    fig,(l,r)=plt.subplots(1,2,figsize=(8.6,4.6));l.plot(sub.decision_h*60,sub.thermal_only_regret*1000,'o-',color='#027D7D',lw=2);l.set_xlabel('Instante da decisão (min)');l.set_ylabel('Perda esperada × 1.000\n[(kmol/m³)²]');l.set_title('Custo de decidir só com temperatura',fontsize=10.5);l.grid(alpha=.20);r.plot(xs*60,100*info,color='#394B67',lw=2.5);r.scatter([0,3.6,7.2],100*np.exp(-dilution*np.array([0,.06,.12])),c='#394B67',s=25);r.set_xlabel('Instante da coleta (min)');r.set_ylabel('Arrependimento evitado (%)');r.set_ylim(0,104);r.set_title('Decisão fixa aos 7,2 min',fontsize=10.5);r.grid(alpha=.2);fig.subplots_adjust(wspace=.46,top=.77,bottom=.26,left=.11,right=.98);fig.suptitle('Uma alíquota de composição no PG em SI',fontsize=15,fontweight='bold',y=.96);fig.text(.11,.07,'Duas composições equiprováveis; d₀ = 0,15 kmol/m³. Ensaio químico com erro uniforme ±0,15 kmol/m³.\nA segunda curva supõe que o laudo já chegou no instante da decisão. Cada plano dura 7,2 min.',fontsize=8.3,color='#37465A');fig.savefig(out/'pg_aliquota.png',dpi=190,bbox_inches='tight');plt.close(fig)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('result_dir',type=Path);out=parser.parse_args().result_dir;historical(out);aliquot(out)
