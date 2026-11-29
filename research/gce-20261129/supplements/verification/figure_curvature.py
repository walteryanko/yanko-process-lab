"""Plot the exact finite-menu counterexample; run from any working directory."""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq


def main():
    directory = Path(__file__).resolve().parent
    coefficient = 64 * np.exp(-3.5)
    radii = np.array([1.0, 8.0])
    weights = np.array([1.0, coefficient])
    maximum_loss = np.e + coefficient * np.exp(8.0)

    def derivatives(value):
        log_odds_ratio = -radii
        density = np.exp(-0.5 * (log_odds_ratio / np.sqrt(value) + np.sqrt(value) / 2)**2)
        density /= np.sqrt(2 * np.pi)
        first_terms = weights * density / (4 * np.sqrt(value) * maximum_loss)
        signs = (4 * radii**2 - 4 * value - value**2) / (8 * value**2)
        return sum(first_terms), sum(first_terms * signs)

    roots = [brentq(lambda value: derivatives(value)[1], left, right)
             for left, right in [(0.5, 2), (2, 8), (8, 16)]]
    grid = np.geomspace(0.12, 50, 620)
    curve = np.array([derivatives(value) for value in grid])
    with (directory / "curvatura_multiplas_acoes.csv").open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["I", "d_gain_dI_normalized_cost_0_to_1", "d2_gain_dI2"])
        writer.writerows(np.column_stack((grid, curve)))

    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(7.8, 5.7),
                             gridspec_kw={"height_ratios": [1.3, 1]})
    color = "#164e63"
    factor = 100000
    for ax in axes:
        ax.set_xscale("log")
        ax.grid(True, color="#dbe4e8", linewidth=0.7)
        ax.spines[["top", "right"]].set_visible(False)
        for root in roots:
            ax.axvline(root, color="#aa522b", ls="--", lw=0.9)
    axes[0].plot(grid, curve[:, 0] * factor, lw=2.2, color=color)
    axes[0].scatter(roots, [derivatives(r)[0] * factor for r in roots], s=26,
                    color="#aa522b", zorder=4)
    axes[0].set_ylabel("Ganho marginal G′(I)\n(× 10⁻⁵)")
    axes[1].axhline(0, lw=1.0, color="#475569")
    axes[1].plot(grid, curve[:, 1] * factor, lw=2, color=color)
    axes[1].set_ylabel("Curvatura G″(I)\n(× 10⁻⁵)")
    axes[1].set_xlabel("Separação gaussiana I  ·  escala logarítmica")
    axes[0].set_title("Duas fronteiras de decisão permitem três inflexões",
                      loc="left", weight="bold", fontsize=14, pad=10)
    inflections = "  ·  ".join(f"{root:.3f}".replace(".", ",") for root in roots)
    fig.subplots_adjust(hspace=0.2, bottom=0.19, left=0.14, right=0.97, top=0.9)
    fig.text(.14, .055, "Linhas verticais: raízes numéricas de G″(I) em " + inflections + ".",
             size=9, color="#344755")
    fig.text(.14, .025, "Perdas terminais em [0,1]. A prova analítica garante ao menos três mudanças de sinal.",
             size=8.5, color="#344755")
    fig.savefig(directory / "curvatura_multiplas_acoes.png", dpi=230, facecolor="white")
    plt.close(fig)
    print(", ".join(f"{root:.10f}" for root in roots))


if __name__ == "__main__":
    main()
