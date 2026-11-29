"""Draw campaign figures and a standalone scientific infographic in Portuguese."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.patches import FancyBboxPatch
BASE=Path(__file__).resolve().parents[1]
OUT=BASE/'figures';OUT.mkdir(exist_ok=True)
DARK='#182d3b';TEAL='#007665';GOLD='#a95b13';BLUE='#335e9c';PALE='#d9eae5'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.right':False,
    'axes.spines.top':False,'axes.labelcolor':DARK,'text.color':DARK,
    'xtick.color':DARK,'ytick.color':DARK,'axes.edgecolor':'#85959d',
    'savefig.facecolor':'white','figure.facecolor':'white','pdf.fonttype':42,
    'mathtext.fontset':'dejavusans'})
short=pd.read_csv(BASE/'results'/'short_horizon.csv')
floors=pd.read_csv(BASE/'results'/'pg_continuous_floor.csv')
cells=pd.read_csv(BASE/'results'/'active_cells.csv')
s=short[short.flip_prob==0].sort_values('H_s')
def plot_short(ax):
    ax.semilogx(s.H_s,s.ratio_shaped_to_leading,'o-',color=TEAL,markersize=4,label='Perfil contínuo na EDO')
    ax.semilogx(s.H_s,s.ratio_lq_to_leading,'--',color=GOLD,label='Ótimo da linearização')
    ax.semilogx(s.H_s,s.ratio_held_to_shaped_leading,'^-',color=BLUE,markersize=4,label='Válvula constante na EDO')
    ax.axhline(1,color=TEAL,alpha=.35,lw=.9);ax.axhline(5/9,color=BLUE,alpha=.4,lw=.9)
    ax.set(xlabel='Horizonte H (s, escala log)',ylabel='Ganho / previsão contínua',ylim=(.16,1.08))
    ax.grid(alpha=.15);ax.legend(frameon=False,fontsize=9,loc='lower left')
def save(fig,name):
    fig.savefig(OUT/(name+'.png'),dpi=180,bbox_inches='tight');fig.savefig(OUT/(name+'.pdf'),bbox_inches='tight')
    plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(10.2,3.7),layout='constrained')
a=axs[0];d=floors[floors.width_kmol_m3==.30]
a.plot(d.hours*60,d.ISE_thermal_exact,'o-',color=DARK,label='Ótimo térmico, analítico')
a.plot(d.hours*60,d.ISE_one_assay_feasible,'s--',color=TEAL,label='Uma análise inicial, factível')
a.plot(d.hours*60,d.ISE_full_feasible,'x:',color=GOLD,label='Estado completo, factível')
a.set(xlabel='Horizonte (min)',ylabel='ISE [(kmol/m³)² h]',title='Rastreamento na direção invisível')
a.legend(frameon=False,fontsize=8);a.grid(alpha=.15)
plot_short(axs[1]);axs[1].set_title('Com penalidade de esforço positiva');save(fig,'pg_limits')
fig,axs=plt.subplots(1,2,figsize=(10,4),layout='constrained',sharey=True)
for ax,plant in zip(axs,['PG','EB']):
    sub=cells[(cells.plant==plant)&(cells.split=='validation')].copy()
    labs=[('−' if r['shift']<0 else '+')+' / '+str(r.prior).replace('.',',') for _,r in sub.iterrows()]
    y=np.arange(len(labs));left=np.zeros(len(labs))
    for col,color,label in [('map_recoverable',BLUE,'Algoritmo'),('assay_value',TEAL,'Uma análise'),('residual_joint','#b9c0c6','Resíduo ao oráculo')]:
        width=sub[col].to_numpy();ax.barh(y,width,left=left,color=color,height=.60,label=label);left+=width
    ax.set_title(plant);ax.set_xlabel('Diferença de custo adimensional');ax.grid(axis='x',alpha=.15)
    ax.set_yticks(y,labs);ax.invert_yaxis() if plant=='PG' else None
axs[0].set_ylabel('Sinal do degrau de referência / prior')
axs[1].legend(loc='lower center',bbox_to_anchor=(.35,-.38),ncol=3,frameon=False,fontsize=8)
save(fig,'active_decomposition')
# Single-page explanatory figure: numbers reference the continuous PG floor, with a separate energy-positive limit.
fig=plt.figure(figsize=(8.3,11.6),facecolor='#f8f7f1')
def txt(x,y,s,sz=11,**kw):
    fig.text(x,y,s,size=sz,va='top',ha='left',**kw)
def rule(y):
    fig.add_artist(plt.Line2D([.085,.915],[y,y],transform=fig.transFigure,color='#b4c5be',lw=1))
txt(.085,.95,'YANKO PROCESSLAB     /     GEOMETRIA DA ESTIMAÇÃO E DO CONTROLE',9.5,weight='bold',color=TEAL)
txt(.085,.91,'Quando medir o produto\nmuda o controle?',29,weight='bold',linespacing=1.08)
txt(.085,.803,'Propilenoglicol  ·  reator agitado  ·  simulação a partir do equilíbrio',11,color='#45646a')
rule(.770)
txt(.085,.750,'Duas composições, as mesmas temperaturas',16,weight='bold')
txt(.085,.714,'Compensar a água B mantém a capacidade térmica. Os dois termômetros\ncoincidem sob qualquer ajuste comum da vazão de resfriamento.',11,linespacing=1.45)
ax=fig.add_axes([.145,.484,.72,.154],facecolor='#f8f7f1')
t=np.linspace(0,.22,100);x0=2.29576461;D=float(floors.dilution_per_h.iloc[0]);z=.30*np.exp(-D*t)
ax.fill_between(t*60,x0-z,x0+z,color=PALE);ax.plot(t*60,x0+z,color=TEAL,lw=2.5);ax.plot(t*60,x0-z,color=GOLD,lw=2.5)
ax.axhline(x0,color=DARK,ls=':',lw=1);ax.set(xlabel='Tempo (min)',ylabel='Produto (kmol/m³)',ylim=(1.95,2.65));ax.grid(alpha=.13)
ax.text(8.4,2.44,'Mistura mais rica',color=TEAL,fontsize=9);ax.text(8.4,2.14,'Mistura mais pobre',color=GOLD,fontsize=9)
txt(.085,.419,'O que uma análise compra em nove minutos',16,weight='bold')
txt(.085,.383,'0,005872',20,weight='bold',color=DARK);txt(.400,.383,'0,004537',20,weight='bold',color=TEAL);txt(.710,.383,'22,73%',20,weight='bold',color=GOLD)
txt(.086,.351,'ISE mínima\nsó com temperaturas',9.5);txt(.400,.351,'ISE atingida\ncom uma análise',9.5);txt(.710,.351,'redução\natingida',9.5)
txt(.085,.288,'Par inicial ±0,30 kmol/m³. Análise química em t = 0 com desvio 0,10 kmol/m³.\nISE em (kmol/m³)²·h, referência nominal, custo exclusivo de rastreamento.',9.0,color='#466166',linespacing=1.40)
rule(.235)
txt(.085,.216,'Por que o tempo para agir importa',16,weight='bold')
txt(.085,.177,r'$\Delta J(H)=\frac{b^2}{20\rho}\,{\rm Var}({\rm E}[\xi\mid Z])\,H^5+O(H^6)$',17,color=TEAL)
txt(.085,.120,'Com penalidade quadrática de esforço, o ganho de uma leitura inicial depende\nda composição que ela revela e de quão rápido a válvula pode alterar o produto.\nA fórmula é assintótica para este modelo. O número de nove minutos vem da EDO.',9.5,linespacing=1.42)
txt(.085,.045,'GCE Research   ·   29 nov 2026     |     ξ = desvio químico inicial; Z = leitura química.',8,color='#466166')
fig.savefig(OUT/'Infografico_GCE_PG.png',dpi=185,facecolor=fig.get_facecolor())
fig.savefig(OUT/'Infografico_GCE_PG.pdf',facecolor=fig.get_facecolor());plt.close(fig)
