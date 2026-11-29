#!/usr/bin/env python3
"""Draw standalone publication figures from the saved numerical results."""
from pathlib import Path
from math import pi
import csv
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

ROOT=Path(__file__).resolve().parent
DEST=ROOT/'figures'
NAVY='#172D40';TEAL='#007D71';BLUE='#4277A8';RUST='#B54928';MUTED='#536676'
GOLD='#BD852A';GRID='#DAE0E4';PURPLE='#7B5D9B'

mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':13,
                     'xtick.labelsize':9,'ytick.labelsize':9,'axes.labelcolor':NAVY,
                     'text.color':NAVY,'axes.edgecolor':GRID,'xtick.color':MUTED,
                     'ytick.color':MUTED,'axes.spines.top':False,'axes.spines.right':False,
                     'pdf.fonttype':42,'savefig.facecolor':'white'})


def read(name):
    with (ROOT/'results'/name).open() as f: return list(csv.DictReader(f))


def save(fig, name):
    for ext in ['png','pdf']:
        fig.savefig(DEST/(name+'.'+ext), dpi=185, bbox_inches='tight',pad_inches=.16)
    plt.close(fig)


def threshold():
    rows=read('threshold_noise_sweep.csv')
    choices=read('threshold_noise_decisions.csv')
    fig,axs=plt.subplots(1,2,figsize=(10.4,4.6))
    fig.subplots_adjust(top=.78,bottom=.20,wspace=.42)
    fig.suptitle('O mesmo custo de sonda produz decisões diferentes',x=.075,y=.99,
                 ha='left',fontsize=19,fontweight='semibold')
    fig.text(.075,.90,'Sensor quadrático  •  Variância unitária para todos os ruídos  •  Sonda com custo 4,5a²',
             fontsize=10.4,color=MUTED)
    names={'gaussian':'Gaussiano','logistic':'Logístico','student5':'Student t₅',
           'laplace':'Laplace','uniform':'Uniforme'}
    colors={'gaussian':BLUE,'logistic':PURPLE,'student5':GOLD,'laplace':TEAL,'uniform':RUST}
    ax=axs[0]
    for kind in ['gaussian','logistic','student5','laplace','uniform']:
        line=[r for r in rows if r['noise']==kind and float(r['a'])<=.287]
        a=np.array([float(r['a']) for r in line])
        j=4.5*a*a+np.array([float(r['mmse']) for r in line])
        ax.plot(a,j,label=names[kind],color=colors[kind],lw=2)
        picked=next(r for r in choices if r['noise']==kind and abs(float(r['probe_price'])-4.5)<1e-8)
        ax.plot(float(picked['amplitude']),float(picked['J']),'o',color=colors[kind],ms=5)
    ax.axhline(1.,lw=1,ls='--',color=MUTED,zorder=0)
    ax.set_title('Custo após a decisão terminal',loc='left',pad=10,fontweight='semibold')
    ax.set_xlabel('Amplitude da sonda |a|');ax.set_ylabel('Custo total esperado J')
    ax.grid(axis='y',color=GRID,alpha=.6,zorder=0)
    ax.legend(ncols=2,frameon=False,fontsize=8.6,loc='upper left')
    ax=axs[1]
    regular=['gaussian','logistic','student5','laplace']
    thresholds=[float(next(z for z in choices if z['noise']==n)['threshold']) for n in regular]
    ax.barh(np.arange(4),thresholds,color=[colors[n] for n in regular],height=.48)
    for idx,x in enumerate(thresholds):
        ax.text(x+.08,idx,f'{x:.2f}'.replace('.',','),va='center',fontsize=9)
    ax.axvline(4.5,ls='--',color=NAVY,lw=1.4)
    ax.set_yticks(range(4),[names[k] for k in regular]);ax.invert_yaxis();ax.set_xlim(0,9)
    ax.set_title('Preço crítico para o custo λa²',loc='left',pad=10,fontweight='semibold')
    ax.set_xlabel('Preço crítico 4I do ruído');ax.grid(axis='x',color=GRID,alpha=.6);ax.set_axisbelow(True)
    fig.text(.075,.016,'À esquerda, os pontos marcam o mínimo calculado. À direita, a linha indica λ = 4,5. '
             'Abaixo do preço crítico, uma sonda melhora o custo.',fontsize=9.1,color=MUTED)
    save(fig,'threshold_same_variance')


def binary():
    rows=read('binary_oracle_decomposition.csv');rows=[r for r in rows if r['split']=='validation']
    frontier=read('binary_pareto.csv')
    fig,axs=plt.subplots(1,2,figsize=(10.8,5.0))
    fig.subplots_adjust(top=.80,bottom=.23,wspace=.43)
    fig.suptitle('Perda recuperável e fronteira entre tarefas',x=.08,y=.99,ha='left',
                 fontsize=19,fontweight='semibold')
    fig.text(.08,.91,'Jogo binário de horizonte finito  •  Valores obtidos por programação dinâmica com frações exatas',
             fontsize=10.3,color=MUTED)
    ax=axs[0];x=np.arange(len(rows));low=np.zeros(len(rows))
    for key,label,col in [('residual_under_extra_channel','Residual com sensor adicional',NAVY),
                           ('removable_with_extra_channel','Ganho do sensor adicional',TEAL),
                           ('removable_with_algorithm','Ganho do algoritmo',GOLD)]:
        val=np.array([float(z[key]) for z in rows])
        ax.bar(x,val,bottom=low,color=col,label=label,width=.68)
        low+=val
    ax.set_xticks(x,[r['design'] for r in rows]);ax.set_ylabel('Perda esperada da política míope')
    ax.set_title('Oito cenários reservados',loc='left',pad=8,fontweight='semibold')
    ax.set_ylim(0,9.2);ax.set_yticks([0,2,4,6,8]);ax.grid(axis='y',color=GRID,alpha=.6);ax.set_axisbelow(True)
    ax.legend(frameon=False,fontsize=8.1,loc='upper left')
    ax=axs[1]
    e=np.array([float(z['time_averaged_est_mse']) for z in frontier]);j=np.array([float(z['cost']) for z in frontier])
    base=ax.scatter(e,j,c=[float(z['drive_energy']) for z in frontier],cmap='viridis',
                    alpha=.75,s=25,edgecolor='none')
    nd=np.array([z['nondominated_in_cost_and_mse']=='1' for z in frontier])
    hull=np.array([z['convexified_vertex']=='1' for z in frontier])
    ax.scatter(e[nd],j[nd],s=65,facecolors='none',edgecolors=RUST,lw=1.4,label='Pares não dominados')
    order=np.argsort(e[hull]);ax.plot(e[hull][order],j[hull][order],ls='--',color=RUST,
                                     lw=1.1,label='Mistura de políticas')
    ax.set_title('Políticas eficientes em D1, T = 3',loc='left',pad=8,fontweight='semibold')
    ax.set_xlabel('Erro quadrático médio da estimativa');ax.set_ylabel('Custo total esperado J')
    ax.legend(frameon=False,fontsize=8.3,loc='upper right')
    cb=fig.colorbar(base,ax=ax,fraction=.052,pad=.027);cb.set_label('Energia ∑u²',fontsize=9)
    fig.text(.08,.02,'O residual assume o sensor extra gratuito em cada decisão. A fronteira retém as 46 triplas '
             'não dominadas de custo, erro e energia.',fontsize=9.1,color=MUTED)
    save(fig,'binary_validation_frontier')


def lqg():
    rows=[r for r in read('lqg_direction.csv') if r['scaled_units']=='0' and r['coupling']=='0.0']
    data=read('gaussian_probe.csv')
    fig,axs=plt.subplots(1,2,figsize=(10.5,4.6))
    fig.subplots_adjust(top=.78,bottom=.21,wspace=.45)
    fig.suptitle('Duas falhas de métricas substitutas',x=.075,y=.99,ha='left',fontsize=19,fontweight='semibold')
    fig.text(.075,.90,'Desempenho calculado com os mesmos custos e a mesma informação disponível a cada política',
             fontsize=10.2,color=MUTED)
    ax=axs[0];ax2=ax.twinx()
    ang=[float(r['angle_deg']) for r in rows]
    ax.plot(ang,[float(r['unscaled_trace_rmse']) for r in rows],color=BLUE,lw=2.3)
    ax2.plot(ang,[float(r['advantage_trace']) for r in rows],color=RUST,lw=2.3)
    ax.grid(axis='x',color=GRID,alpha=.6);ax.set_xticks([0,30,60,90])
    ax.set_title('Sensor direcional em LQG',loc='left',pad=10,fontweight='semibold')
    ax.set_xlabel('Ângulo do sensor (graus)')
    ax.set_ylabel('RMSE global bruto',color=BLUE);ax2.set_ylabel('Perda relativa ao oráculo',color=RUST)
    ax.tick_params(axis='y',colors=BLUE);ax2.tick_params(axis='y',colors=RUST)
    ax=axs[1];rho=np.array([float(z['rho']) for z in data])
    ax.plot(rho,[float(z['gamma_bayes']) for z in data],color=TEAL,lw=2.3,label='Custo Bayesiano real')
    ax.plot(rho,[float(z['gamma_overlap_choice']) for z in data],color=GOLD,lw=1.8,ls='--',label='Custo com sobreposição')
    ax.axvline(1.,color=MUTED,ls=':',lw=1)
    ax.set_xscale('log');ax.set_ylim(-.3,7)
    ax.set_xlabel('Preço normalizado ρ');ax.set_ylabel('Intensidade ótima γ')
    ax.set_title('Sondagem com sensor quadrático',loc='left',pad=10,fontweight='semibold')
    ax.legend(frameon=False,fontsize=8.5);ax.grid(axis='y',color=GRID,alpha=.6)
    fig.text(.075,.016,'O sensor a 90° ignora o estado penalizado no LQG desacoplado. No modelo gaussiano, o custo '
             'Bayesiano desliga a sonda para ρ ≥ 1.',fontsize=9.1,color=MUTED)
    save(fig,'task_metrics')


if __name__=='__main__':
    DEST.mkdir(exist_ok=True)
    threshold();binary();lqg()
    print('Three numerical figures saved as PNG and vector PDF.')
