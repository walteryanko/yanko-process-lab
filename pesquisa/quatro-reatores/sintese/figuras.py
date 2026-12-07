from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
out=Path(__file__).resolve().parent
root=out.parent
navy,teal,gold,gray='#233E57','#08786E','#B06A32','#747D86'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':navy,'axes.edgecolor':'#B5BFC1','text.color':navy,'xtick.color':navy,'ytick.color':navy,'pdf.fonttype':42})
def finish(fig,name):
 fig.tight_layout(pad=.6);fig.savefig(out/(name+'.pdf'),bbox_inches='tight',pad_inches=.04);plt.close(fig)
def axis(a,y):
 a.set_ylabel(y);a.grid(axis='y',alpha=.24)
def legend(a,n=3):a.legend(frameon=False,loc='lower center',bbox_to_anchor=(.5,1.01),ncol=n,fontsize=8.4,handlelength=1.8,columnspacing=1.2)
d=pd.read_csv(root/'validacao/holdout_summary.csv').set_index('case').loc[['Exotérmico','Van de Vusse','Batelada','Neutralização']].iloc[::-1]
fig,ax=plt.subplots(figsize=(7,2.25))
for col,off,color,leg,shape in [('est',.12,teal,'Estimação','o'),('ctrl',-.12,gold,'Controle','s')]:
 x=d['gain_'+col+'_pct']; y=np.arange(4)+off
 ax.errorbar(x,y,xerr=[x-d['gain_'+col+'_lo95'],d['gain_'+col+'_hi95']-x],fmt=shape,color=color,label=leg,capsize=3,ms=5,lw=1.7)
ax.axvline(0,color=gray,lw=.65);ax.set_yticks(np.arange(4),d.index);ax.set_xlim(-1,90);ax.grid(axis='x',alpha=.25);ax.set_xlabel('Redução da perda média frente à referência pareada (%)');legend(ax);finish(fig,'ganhos')
fig,axs=plt.subplots(2,1,figsize=(7,2.9),sharex=True)
for k,name,co in [('reference','PI da fonte, Kc = 4',gray),('selected','PI selecionado, Kc = 8',teal)]:
 d=pd.read_csv(root/f'exotermico/trace_combined_{k}.csv');axs[0].plot(d.t,d['T'],c=co,label=name,lw=1.45);axs[1].plot(d.t,d.jacket,c=co,lw=1)
axs[0].step(d.t,d.reference,where='post',color=gold,ls='--',label='Referência',lw=1)
legend(axs[0]);axis(axs[0],'Reator (K)');axis(axs[1],'Jaqueta (K)');axs[1].set_xlabel('Tempo (min)');finish(fig,'termico')
fig,axs=plt.subplots(1,2,figsize=(7,2.38),sharey=True)
a=axs[0]
s=pd.read_csv(root/'serie/fonte_fig2.csv'); z=pd.read_csv(root/'serie/nominal_EKF3_q07_traj_move_rk4.csv')
a.plot(s.time_h,s.b_global,c=gray,label='Fonte, global',lw=1.2);a.plot(z.time_h,z.Cb,c=teal,label='Selecionado',lw=1.5);a.step(s.time_h,s.reference,where='post',c=gold,ls='--',label='Referência',lw=1)
a.set_title('Sequência da figura 2',fontsize=10);a.set_xlabel('Tempo (h)');axis(a,'Produto B (mol/L)')
a=axs[1]
for tag,col in [('OL_terminal',gray),('EKF3_q07_traj_move',teal)]:
 z=pd.read_csv(root/f'serie/patamar_longo_{tag}.csv');a.plot(z.time_h,z.Cb,c=col,lw=1.4)
a.step(z.time_h,z.ref,where='post',c=gold,ls='--',lw=1);a.set_title('Alimentação fixa e patamar longo',fontsize=10);a.set_xlabel('Tempo (h)');a.grid(axis='y',alpha=.24)
fig.legend(*axs[0].get_legend_handles_labels(),ncol=3,loc='lower center',bbox_to_anchor=(.5,-.12),frameon=False,fontsize=8);finish(fig,'vusse')
f=pd.read_csv(root/'batelada/secondary_test_summary.csv')
fig,ax=plt.subplots(figsize=(7,2.38));y=np.arange(3)
for alpha,col,name,off in [(1.,gray,'Correção integral',-.17),(.35,teal,'Correção de 35% com limiar',.17)]:
 row=f[f.alpha==alpha].iloc[0]
 vals=[100*(1-row['R_C_'+s]) for s in ['formacao_rapida','formacao_lenta','perda_intensa']]
 ax.barh(y+off,vals,.30,color=col,label=name)
 for yy,v in zip(y+off,vals):ax.text(v+(1.5 if v>=0 else -1.5),yy,('%+.1f'%v).replace('.',',')+'%',va='center',ha='left' if v>=0 else 'right',fontsize=8)
ax.set_yticks(y,['Formação rápida','Formação lenta','Perda intensa']);ax.invert_yaxis();ax.set_xlim(-42,88);ax.axvline(0,c=navy,lw=.8);ax.grid(axis='x',alpha=.15);ax.set_xlabel('Redução do arrependimento frente à receita nominal (%)');legend(ax);finish(fig,'lotes')
fig,axs=plt.subplots(2,1,figsize=(7,2.92),sharex=True)
for tag,c,l in [('baseline',gray,'Referência pareada'),('winner',teal,'Par selecionado')]:
 z=pd.read_csv(root/f'neutralizacao/trace_{tag}.csv');axs[0].plot(z.time_min,z.pH_true,color=c,label=l,lw=1.3);axs[1].plot(z.time_min,z.Wb_hat-z.Wb_true,color=c,lw=1.3)
axs[0].step(z.time_min,z.setpoint,where='post',color=gold,ls='--',label='Setpoint',lw=.95);axs[1].axhline(0,color=gold,lw=.7,ls='--')
legend(axs[0]);axis(axs[0],'pH real');axis(axs[1],'Erro em Wb\n(mmol/L)');axs[1].set_xlabel('Tempo (min)');finish(fig,'ph')
