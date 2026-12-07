"""Diagnóstico exploratório da condição suficiente para busca por coordenadas."""
import csv
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
with (HERE / "grade_inicial_harmonizada.csv").open() as stream:
    data = defaultdict(dict)
    for row in csv.DictReader(stream):
        data[row["reactor"]][row["estimator"], row["controller"]] = row

columns, starts = [], []
for case, matrix in data.items():
    def key(pair, phase):
        row = matrix[pair]
        e, c = float(row["R_E_" + phase]), float(row["R_C_" + phase])
        return max(e, c), (e + c)/2, pair

    def best(available, phase="dev"):
        return min(available, key=lambda pair: key(pair, phase))

    def from_column(c, phase="dev"):
        return best((p for p in matrix if p[1] == c), phase)

    def from_row(e):
        return best(p for p in matrix if p[0] == e)

    overall = best(matrix)
    for c in sorted({p[1] for p in matrix}):
        dev = from_column(c)
        test = from_column(c, "test")
        columns.append(dict(reactor=case, controller=c, estimator_dev=dev[0], estimator_test=test[0],
                            same=dev[0]==test[0], test_S_estimator_dev=key(dev, "test")[0],
                            test_S_estimator_test=key(test,"test")[0]))
    for e,c in matrix:
        ec = from_row(from_column(c)[0])
        ce = from_column(from_row(e)[1])
        starts.append(dict(reactor=case, e_start=e, c_start=c, E_then_C_is_dev_best=ec==overall,
                           C_then_E_is_dev_best=ce==overall, test_S_EC=key(ec,"test")[0],
                           test_S_CE=key(ce,"test")[0]))

for filename, rows in [("condicao_colunas.csv", columns), ("sensibilidade_inicio.csv", starts)]:
    with (HERE / filename).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
