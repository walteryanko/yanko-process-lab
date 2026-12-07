"""Avalia sob o teste somente a grade inicial, sem emprestar hiperparâmetros do refinamento."""
import csv
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
BATCH = HERE.parent / "batelada"
spec = importlib.util.spec_from_file_location("estudo_lote", BATCH / "run.py")
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


def main():
    import numpy as np
    with (BATCH / "nominal_trajectory.csv").open() as stream:
        recipe = np.array([float(r["T_K"]) for r in csv.DictReader(stream) if r["T_K"]])
    config = dict(prior=.22, period=5, kp=65.)
    nominal = study.nominal_states(recipe)
    with (BATCH / "episodes.csv").open() as stream:
        anchors = {(r["scenario"], int(r["seed"])): r for r in csv.DictReader(stream)
                   if r["phase"] == "test" and (r["estimator"], r["controller"]) == study.BASE}
    assert len(anchors) == 72
    out = []
    for (scenario, seed), base in anchors.items():
        data = study.batch(scenario, seed)
        for e in study.EST:
            for c in study.CTL:
                metrics, _ = study.simulate(config, e, c, recipe, nominal, data, float(base["B_oracle"]))
                if (e,c) == study.BASE:
                    assert abs(metrics["rmse"] - float(base["rmse"])) < 1e-11
                    assert abs(metrics["regret"] - float(base["regret"])) < 1e-11
                out.append(dict(scenario=scenario, seed=seed, estimator=e, controller=c,
                                rmse=metrics["rmse"], regret=metrics["regret"]))
    study.dump_csv(HERE / "batelada_holdout_grade_inicial.csv", out)


if __name__ == "__main__":
    main()
