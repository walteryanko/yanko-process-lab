from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from campaign import OUT,episode
palette=['#343b53','#c55835','#00766d']
pairs=[('LKF-load','PI-source'),('EKF-heat:0.20','PI-fast'),('EKF-heat','INV-12')]
names=['PI de referência','Minimax','Regra com tolerância']
fig,axes=plt.subplots(3,1,figsize=(8.2,7.3),sharex=True,layout='constrained')
for i,(est,c) in enumerate(pairs):
    _,t=episode(est,c,'combined',0,source=True,trace=True)
    t=np.array(t)
    axes[0].plot(t[:,0],t[:,4],label=names[i],color=palette[i],lw=1.6)
    axes[1].plot(t[:,0],1000*(t[:,3]-t[:,2]),color=palette[i],lw=1.3)
    axes[2].plot(t[:,0],t[:,6],color=palette[i],lw=1)
axes[0].step(t[:,0],t[:,1],where='post',label='Setpoint',color='#111111',ls='--',lw=1)
axes[0].legend(ncol=2,fontsize=8,loc='lower right')
for ax,y in zip(axes,['Temperatura (K)','Erro em Cₐ (mmol/m³)','Jaqueta (K)']):
    ax.set_ylabel(y)
    for ev in [1,5]:
        ax.axvline(ev,color='#9099a5',ls=':',lw=.9)
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y',alpha=.22)
axes[2].set_xlabel('Tempo (min)')
fig.suptitle('CSTR exotérmico · degrau de referência em 1 min e carga térmica em 5 min\nCaso 9 da APMonitor, ruído da semente 0',fontsize=13)
fig.savefig(OUT/'apmonitor_resposta.png',dpi=180)
