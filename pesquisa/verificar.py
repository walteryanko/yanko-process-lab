"""Confere medidas de holdout e uma previsão do modelo de decisão."""
from pathlib import Path
import csv
import math
from importlib.util import spec_from_file_location, module_from_spec

base = Path(__file__).resolve().parent
def linhas(nome):
    with (base / nome).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))

for tabela in ("holdout_summary", "stress_holdout_summary"):
    rows = linhas(f"quatro-reatores/validacao/{tabela}.csv")
    assert len({r["case"] for r in rows}) == (4 if tabela == "holdout_summary" else 3)
    for r in rows:
        for k in ("est", "ctrl"):
            initial, final = float(r[k+"_base"]), float(r[k+"_final"])
            assert math.isclose(100*(1-final/initial), float(r[f"gain_{k}_pct"]), abs_tol=1e-6)
assert linhas("estimacao-controle/EB_R1/final_summary.csv")
spec = spec_from_file_location("gaussian_menu", base/"gce/experiments/gaussian_menu.py")
g = module_from_spec(spec); spec.loader.exec_module(g)
cost = [[0,1],[1,0]]
assert math.isclose(g.risk(cost,.5,2), .5*math.erfc(1/math.sqrt(2)), abs_tol=1e-10)
print("OK: ganhos dos quatro reatores no teste ordinário e de três no estresse; tabela EB presente; risco gaussiano conferido.")
