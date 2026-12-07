"""Draw subgroup performance on the new, independent 96-batch evaluation."""
from pathlib import Path
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

p=Path(__file__).resolve().parent
rows=list(csv.DictReader((p/"secondary_intervals.csv").open()))
fig, ax=plt.subplots(figsize=(8.9,4.3))
fig.patch.set_facecolor("white")
for alpha,dx,col,lab in [(1.,-.09,"#7d3e78","Correção integral"),(.35,.09,"#007367","Correção parcial com limiar")]:
    group=[r for r in rows if float(r["alpha"])==alpha]
    y=np.array([float(r["gain_C"]) for r in group])
    lo=np.array([float(r["C_low"]) for r in group])
    hi=np.array([float(r["C_high"]) for r in group])
    ax.errorbar(np.arange(4)+dx,y,yerr=[y-lo,hi-y],color=col,elinewidth=2,
                fmt="o",capthick=1,capsize=4,markersize=7,label=lab)
ax.axhline(0,color="#455b63",linewidth=1)
ax.set_xticks(np.arange(4),["Formação\nrápida","Formação\nlenta","Perda\nintensa","Conjunto\ndos 96 lotes"])
ax.set_xlim(-.48,3.48)
ax.set_ylabel("Redução do arrependimento terminal (%)")
ax.grid(axis="y",alpha=.20)
ax.spines[["right","top"]].set_visible(False)
ax.legend(ncol=2,loc="lower center",bbox_to_anchor=(.5,-.31),frameon=False)
fig.subplots_adjust(left=.12,right=.98,bottom=.24,top=.94)
fig.savefig(p/"controle_por_regime.png",dpi=180)
plt.close(fig)
