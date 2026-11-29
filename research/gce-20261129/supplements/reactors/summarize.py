"""Mechanical reporting and publication plots for all declared scenario groups."""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from reactor_pairs import HERE


def main():
    out = HERE/"results"
    figs = HERE/"figures"
    figs.mkdir(exist_ok=True)
    d = pd.read_csv(out/"decisions.csv",keep_default_na=False)
    states = pd.read_csv(out/"state_estimation.csv",keep_default_na=False)
    obs = pd.read_csv(out/"observer_comparison.csv",keep_default_na=False)
    s = d.query("grid_size==49 and guard=='screened_temperature'").copy()
    sr = states.query("state=='task_output'")
    idk = ["plant","law","pair","case","split","design"]
    s = s.merge(sr[idk+["RMSE","normalized_RMSE"]],on=idk,validate="one_to_one")
    def divide(a,b):
        return a / b if b>1e-12 else np.nan
    records=[]
    for keys,g in s.groupby(idk[:-1]):
        t=g.set_index("design")
        therm=t.loc["thermal"]
        rows=dict(zip(idk[:-1],keys))
        rows.update(thermal_gap=therm.oracle_gap,thermal_d=therm.d_mahalanobis,
                    thermal_LB=therm.overlap_bound,thermal_U0=therm.u0_star,thermal_U1=therm.u1_star,
                    algorithm_fraction_from_nominal=divide(therm.nominal_J-therm.Bayes_J,therm.nominal_J-therm.oracle_J),
                    algorithm_fraction_from_MAP=divide(therm.MAP_J-therm.Bayes_J,therm.MAP_J-therm.oracle_J),
                    Bayes_RMSE_thermal=therm.RMSE)
        for when in ["fresh","mid","early"]:
            r=t.loc["thermal_plus_"+when]
            rows["gap_"+when]=r.oracle_gap
            rows["Bayes_RMSE_"+when]=r.RMSE
            rows["recovered_"+when]=divide(therm.oracle_gap-r.oracle_gap,therm.oracle_gap)
        records.append(rows)
    summary=pd.DataFrame(records)
    summary.to_csv(out/"scenario_summary.csv",index=False)
    val=summary.query("split=='validation'")
    strict=1e-10
    rows=[]
    for key,v in val.groupby(["plant","law","pair"]):
        rows.append(dict(zip(["plant","law","pair"],key),n=len(v),
            early_strictly_better_than_fresh=int(sum(v.gap_early+strict<v.gap_fresh)),
            fresh_strictly_better_than_early=int(sum(v.gap_fresh+strict<v.gap_early)),
            early_simultaneous_vs_thermal=int(sum((v.gap_early+strict<v.thermal_gap)&
                                                (v.Bayes_RMSE_early+strict<v.Bayes_RMSE_thermal))),
            thermal_gap_min=v.thermal_gap.min(),thermal_gap_max=v.thermal_gap.max(),
            fresh_recovered_fraction_min=v.recovered_fresh.min(),fresh_recovered_fraction_max=v.recovered_fresh.max(),
            early_recovered_fraction_min=v.recovered_early.min(),early_recovered_fraction_max=v.recovered_early.max()))
    pd.DataFrame(rows).to_csv(out/"validation_groups.csv",index=False)
    fix=["plant","law","pair","case","design","guard"]
    dense=d.query("grid_size==49")
    coarse=d.query("grid_size==25")
    cmp=dense.merge(coarse,on=fix,suffixes=("_49","_25"),validate="one_to_one")
    check=dict(max_abs_grid_J_change=float(np.max(abs(cmp.Bayes_J_49-cmp.Bayes_J_25))),
               max_abs_grid_oracle_gap_change=float(np.max(abs(cmp.oracle_gap_49-cmp.oracle_gap_25))),
               central_max_abs_grid_gap_change=float(np.max(abs(cmp.query("case=='central'").oracle_gap_49-cmp.query("case=='central'").oracle_gap_25))),
               method_samples_per_world=int(obs.N.iloc[0]//2))
    (out/"sensitivity.json").write_text(json.dumps(check,indent=2)+"\n")

    plt.rcParams.update({"font.size":10,"font.family":"DejaVu Sans","axes.spines.top":False,
                         "axes.spines.right":False,"axes.titlelocation":"left","pdf.fonttype":42})
    colors=["#335779","#d98531","#2d8d7f"]
    selected=[("PG","M0","null","PG · modo invisível"),("EB","constant_Q","thermal_tangent","EB · retirada fixa"),
              ("EB","gradient_Q","thermal_tangent","EB · retirada com gradiente")]
    fig,axes=plt.subplots(1,3,figsize=(10.3,4.1),sharey=True)
    for ax,(p,l,f,title) in zip(axes,selected):
        x=s[(s.plant==p)&(s.law==l)&(s.pair==f)&(s.case=="central")].set_index("design")
        q=x.loc[["thermal","thermal_plus_fresh","thermal_plus_early"]]
        ax.bar(range(3),q.oracle_gap,color=colors,width=.60)
        for k,(_,z) in enumerate(q.iterrows()):
            ax.plot([k-.31,k+.31],[z.overlap_bound]*2,color="#15242a",lw=2.0)
            ax.text(k,z.oracle_gap+.0019,f"{z.oracle_gap:.4f}".replace(".",","),ha="center",fontsize=9)
        ax.set_xticks(range(3),["Térmica","+ química\nrecente","+ química\ninicial"])
        ax.set_title(title,fontsize=11,pad=10)
        ax.grid(axis="y",alpha=.18)
        ax.set_axisbelow(True)
        ax.set_ylim(0,.074)
    axes[0].set_ylabel("Perda esperada acima do oráculo")
    fig.suptitle("Quanto custa a informação que falta?",x=.065,ha="left",fontsize=17,fontweight="bold")
    fig.text(.065,.90,"Decisão terminal do cenário central, grade de 49 comandos sujeita ao mesmo limite térmico.",fontsize=10)
    fig.text(.065,.045,"As barras mostram o ótimo com cada medição. Os traços marcam o limite inferior por sobreposição. O prazo da decisão é o mesmo.",fontsize=9)
    fig.subplots_adjust(top=.77,bottom=.22,left=.08,right=.985,wspace=.17)
    for ext in ["png","pdf"]:
        fig.savefig(figs/f"reactor_oracle_loss.{ext}",dpi=170)
    plt.close(fig)

    noise=pd.read_csv(out/"assay_process_noise.csv")
    fig,ax=plt.subplots(figsize=(6.9,4.15))
    ax.plot(noise.q/noise.qstar,noise.old_variance,label="Coleta inicial",color=colors[2],lw=2.4)
    ax.plot(noise.q/noise.qstar,noise.fresh_variance,label="Coleta recente",color=colors[1],lw=2.4)
    ax.axvline(1,color="#344b56",ls="--",lw=1.2)
    ax.set(xlabel="Variância da inovação acumulada / limiar analítico",ylabel="Variância posterior  ·  (kmol/m³)²")
    ax.set_title("Quando a medição mais antiga perde a vantagem",fontsize=15,fontweight="bold",pad=16)
    ax.grid(alpha=.2)
    ax.legend(frameon=False)
    fig.text(.13,.015,"Modo escalar gaussiano auxiliar, calibrado à contração do PG. O nível de ruído da planta é desconhecido.",fontsize=8)
    fig.subplots_adjust(bottom=.22,top=.84,left=.14,right=.95)
    for ext in ["png","pdf"]:
        fig.savefig(figs/f"assay_noise_crossover.{ext}",dpi=170)
    plt.close(fig)


if __name__=="__main__":
    main()
