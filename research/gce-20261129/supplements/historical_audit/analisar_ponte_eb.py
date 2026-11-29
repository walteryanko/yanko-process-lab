"""Analyze completed, matched EB episodes without repeating any simulation.

For each contrast, sample the same eight seed identifiers in all six cells.
Percentile intervals quantify variation conditional on the fixed six scenarios.
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

COMPARATORS = ("PI_informado26", "H16_22", "NMPC40_22")
PILOT = "Regime26"
COLORS = {"PI_informado26":"#637487", "H16_22":"#138679", "NMPC40_22":"#bd600e"}
LABELS = {"PI_informado26":"PI informado", "H16_22":"H16", "NMPC40_22":"NMPC40"}
METRICS = ("iae", "rmse", "iae_post", "rmse_post", "valve_tv")


def bootstrap_contrasts(data):
    data = data.set_index(["arm", "law", "scenario", "seed"]).sort_index()
    seeds = data.index.get_level_values("seed").unique()
    if len(seeds) != 8 or not data.complete.eq(1).all():
        raise ValueError("Unexpected complete matched sample")
    rng = np.random.default_rng(20261129)
    selection = rng.integers(0, len(seeds), size=(10000, len(seeds)))
    stats = []
    for (law, scenario), sample in data.groupby(level=["law", "scenario"]):
        for other in COMPARATORS:
            candidate = sample.xs(PILOT).sort_index()
            comparison = sample.xs(other).sort_index()
            assert candidate.index.equals(comparison.index)
            for metric in METRICS:
                a = candidate[metric].to_numpy()
                b = comparison[metric].to_numpy()
                ratio = 100 * (np.mean(a)/np.mean(b) - 1)
                boot = 100 * (a[selection].mean(axis=1) / b[selection].mean(axis=1) - 1)
                lo, hi = np.quantile(boot, [0.025, 0.975])
                stats.append(dict(law=law, scenario=scenario, comparator=other,
                                  metric=metric, delta_pct=ratio, ci95_lower_pct=lo, ci95_upper_pct=hi))
    return pd.DataFrame(stats)


def make_plot(stats, path):
    panels = (("iae", "IAE de rastreamento"), ("rmse", "RMSE da estimação de produto"))
    conditions = (("fixo","benzeno"), ("gradiente","benzeno"), ("fixo","reciclo"), ("gradiente","reciclo"))
    labels = ("Q fixo · benzeno", "Gradiente · benzeno", "Q fixo · reciclo", "Gradiente · reciclo")
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.2), sharey=True)
    stats = stats.set_index(["metric","law","scenario","comparator"])
    for ax, (metric, title) in zip(axes, panels):
        for level, (law, scenario) in enumerate(conditions):
            for offset, ref in enumerate(COMPARATORS):
                row = stats.loc[metric, law, scenario, ref]
                x = row.delta_pct
                y = level + (offset - 1) * .21
                # Use a signed logarithmic axis for large percentage differences in IAE.
                ax.plot([row.ci95_lower_pct, row.ci95_upper_pct], [y, y], color=COLORS[ref], linewidth=1.8)
                ax.scatter(x, y, c=COLORS[ref], s=26, zorder=3,
                           label=LABELS[ref] if level == 0 else None)
        ax.set_title(title, fontsize=13, loc="left")
        ax.set_xlabel("Variação do candidato 26/11 (%)")
        ax.axvline(0, color="#343b43", linewidth=.9)
        ax.grid(axis="x", linewidth=.55, color="#d4dadd")
        ax.tick_params(axis="y", length=0)
        ax.spines[["left","right","top"]].set_visible(False)
    axes[0].set_xscale("symlog", linthresh=2)
    tick_positions=[-100,-25,-5,-1,0,1,5,15]
    axes[0].set_xticks(tick_positions, labels=[str(t) for t in tick_positions])
    axes[0].set_yticks(range(4), labels=labels)
    axes[0].invert_yaxis()
    axes[1].legend(frameon=False, loc="lower right")
    fig.suptitle("Etilbenzeno | Comparação no mesmo experimento", fontsize=16, x=.063, ha="left")
    fig.text(.063, .04,
             "Médias de 8 sementes por lei e perturbação, 0–10 h. Segmentos: IC bootstrap pareado de 95%.\n"
             "Valores negativos indicam erro menor do candidato de 26/11. O eixo de IAE usa escala logarítmica simétrica.",
             fontsize=9, color="#3e4650")
    fig.subplots_adjust(left=.18, right=.98, top=.84, bottom=.23, wspace=.16)
    fig.savefig(path, dpi=180)
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args=parser.parse_args()
    path=args.directory
    data=pd.read_csv(path/"ponte_eb_episodios.csv")
    assert not data.duplicated(["arm", "law", "scenario", "seed"]).any()
    ci=bootstrap_contrasts(data)
    ci.to_csv(path/"ponte_eb_ic.csv", index=False, float_format="%.10g")
    resource=data.groupby("arm").agg(
        episodes=("steps","size"), steps=("steps","sum"),
        cpu_median_ms_per_step=("cpu_ms_per_step","median"),
        cpu_max_ms_per_step=("cpu_ms_per_step","max"),
        wall_median_ms_per_step=("wall_ms_per_step","median"),
        fallback_count=("optimizer_fallbacks","sum"),
        nonconverged_count=("optimizer_nonconverged","sum"),
        smallest_sampled_T_C=("tmin","min"), largest_sampled_T_C=("tmax","max"),
        episodes_below_140_85C=("tmin",lambda x: int((x<140.85).sum())))
    resource.to_csv(path/"ponte_eb_recursos.csv", float_format="%.10g")
    make_plot(ci, path/"ponte_eb.png")


if __name__=="__main__":
    main()
