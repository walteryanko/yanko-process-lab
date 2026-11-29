"""Two-world posterior geometry on immutable PG and EB reactor RHS files.

Run with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python reactor_pairs.py.
Every validation setting is fixed in protocol.json. No training or tuning.
"""
import argparse
import csv
import hashlib
import json
import os
import platform
from pathlib import Path
import sys
import time

import numpy as np
import scipy
from scipy.integrate import solve_ivp

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "inputs"))
import pg_source as pg
import eb_source as eb
from binary_risk import bayes_probabilities, envelope, map_probabilities, overlap, posterior_variance_factor

CFG = json.loads((HERE / "protocol.json").read_text())
SHA = {
    "pg_source.py": "0bd4c320d2ef6d164b6348a1e7f5ccaafe55ee4bfefda53c136d75053add9aae",
    "eb_source.py": "6126af707269a656430108c008d4fc619c09b81d53ad914200da192afa5e326f",
    "eb_nov26.c": "306a24bc74c2024fe1aa328cdec2297bb8b2ad7d366c9909a6bc5abce9e7f0bb",
}


def simulation_clock(plant):
    return pg.DT if plant == "PG" else eb.DT


def concentration(plant, states):
    return states[..., 2] if plant == "PG" else eb.fraction(states)


def initial_pair(plant, family, delta):
    if plant == "PG":
        base = pg.steady()["x"]
        ratio = pg.Parameters().cpC / pg.Parameters().cpB
        v = np.array([0, -ratio, 1, 0, 0, 0]) if family == "null" else np.array([.25, 0, 1, 0, 0, 0])
    else:
        base = eb.BASE
        if family == "exchange":
            v = np.array([0, 0, 1, -1, 0])
        else:
            # For symmetric perturbations, heat-rate differences of these
            # degree-two kinetics are exactly linear in the radius at fixed T.
            h = 1e-5
            jac = []
            for j in range(4):
                step = h * np.eye(5)[j]
                jac.append((eb.rhs(base + step, eb.U0)[4] - eb.rhs(base - step, eb.U0)[4]) / (2 * h))
            b, d = np.linalg.solve([[1, 1], [jac[1], jac[3]]], [-1, -jac[2]])
            v = np.array([0, b, 1, d, 0])
    pair = base + np.array([-1, 1])[:, None] * delta * v
    if np.min(pair[:, :4]) <= 0:
        raise ArithmeticError("initial concentrations must be positive")
    return base, pair, v


def derivative(plant, law, feed_factor, factors, state):
    # axes = constant action, hidden world, physical state.
    if plant == "PG":
        inputs = (pg.U0[0] * feed_factor, pg.U0[1] * factors[:, None], pg.U0[2])
        return pg.rhs(0, state, inputs)
    inputs = np.broadcast_to(eb.U0, (*state.shape[:-1], 7)).copy()
    inputs[..., 0] *= factors[:, None]
    inputs[..., 1] *= feed_factor
    if law == "gradient_Q":
        # The alternative duty closure is verbatim physics from the archived
        # November kernel; its trajectories are checked against that C file.
        inputs[..., 3] *= np.maximum(0, (state[..., 4] - 140.85) / (eb.TNOM - 140.85))
    return eb.rhs(state, inputs)


def integrate(plant, law, feed_factor, starts, factors, steps, subdivisions):
    factors = np.asarray(factors)
    states = np.broadcast_to(starts, (len(factors), *starts.shape)).copy()
    shape = states.shape
    if not steps:
        return np.array([0.0]), states[None, ...]
    dt = simulation_clock(plant)
    t = np.arange(steps * subdivisions + 1) * dt / subdivisions

    def fun(_, flat):
        return derivative(plant, law, feed_factor, factors, flat.reshape(shape)).ravel()

    out = solve_ivp(fun, (0, t[-1]), states.ravel(), t_eval=t,
                    method="DOP853", rtol=2e-10, atol=1e-11, max_step=dt / 2)
    if not out.success:
        raise ArithmeticError(out.message)
    paths = out.y.T.reshape((len(t), *shape))
    if not np.all(np.isfinite(paths)) or paths[..., :4].min() <= 0:
        raise ArithmeticError("nonphysical integration")
    return t, paths


def expected(prob, val):
    return float((prob * val).sum() / 2)


def make_directory(path):
    path.mkdir(exist_ok=True, parents=True)
    return path


def run_case(plant, law, family, case, outputs, out):
    case_name, split, steps, dpg, deb, feed_factor, shift = case
    base, starts, direction = initial_pair(plant, family, dpg if plant == "PG" else deb)
    sub = CFG["dense_subdivisions"]
    pt, prefix = integrate(plant, law, feed_factor, starts, [1.0], steps, sub)
    prefix = prefix[:, 0]
    observed = prefix[::sub]
    terminal_start = prefix[-1]
    half_width = CFG["action_relative_half_width"][plant]
    grid = np.linspace(1 - half_width, 1 + half_width, CFG["action_grid"])
    t, paths = integrate(plant, law, feed_factor, terminal_start, grid, CFG["terminal_samples"], sub)
    names = pg.STATE_NAMES if plant == "PG" else eb.STATE_NAMES
    scale = CFG["tracking_scale"][plant]
    target = concentration(plant, base) + shift * scale
    limit = CFG["temperature_study_limits"][plant]
    temp = paths[..., 4]
    error = concentration(plant, paths) - target
    effort = ((grid - 1) / half_width) ** 2
    cost = np.mean((error[sub::sub] / scale) ** 2, axis=0) + CFG["effort_weight"] * effort[:, None]
    iae = np.trapezoid(np.abs(error), t, axis=0)
    ise = np.trapezoid(error * error, t, axis=0)
    itae = np.trapezoid(np.abs(error) * t[:, None, None], t, axis=0)
    thermal_area = np.trapezoid(np.maximum(0, temp - limit), t, axis=0)
    common = dict(plant=plant, law=law, pair=family, case=case_name, split=split)
    # Every primary decision is reproducible from sample-node states and public model code.
    suffix = f"{plant}_{law}_{family}_{case_name}"
    np.savez_compressed(out / "traces" / f"{suffix}.npz", prefix_t=pt[::sub], prefix=observed,
                        time=t[::sub], action=grid, state=paths[::sub], ref=target, direction=direction)

    for j, a in enumerate(grid):
        for w in range(2):
            outputs["objective_grid"].append(dict(**common, action_factor=a, world=w, target=target,
                cost=cost[j, w], IAE=iae[j, w], ISE=ise[j, w], ITAE=itae[j, w],
                thermal_degree_h=thermal_area[j, w], Tmax=temp[:, j, w].max(), Tmin=temp[:, j, w].min(),
                min_concentration=paths[:, j, w, :4].min()))
    for k in range(len(observed)):
        for w in range(2):
            row = dict(**common, world=w, sample=k, hours=pt[k * sub], z=concentration(plant, observed[k, w]))
            row.update({f"x{j}": float(v) for j, v in enumerate(observed[k, w])})
            outputs["history"].append(row)
    diff_t = observed[:, 1, 4:] - observed[:, 0, 4:]
    dthermal = float(np.linalg.norm(diff_t / np.array(CFG["temperature_sd"][plant])))
    chem = concentration(plant, observed)
    assayed_diff = (chem[:, 1] - chem[:, 0]) / CFG["chemical_assay_sd"][plant]
    dists = dict(no_measurement=0.0, thermal=dthermal)
    for label, age in (("early", 0), ("mid", steps // 2), ("fresh", steps)):
        dists["thermal_plus_" + label] = float(np.hypot(dthermal, assayed_diff[age]))
    if plant == "PG" and family == "null":
        par = pg.Parameters()
        inputs = (pg.U0[0] * feed_factor, pg.U0[1], pg.U0[2])
        flow = pg.feed(inputs, par)[0]
        diff_pred = (chem[0, 1] - chem[0, 0]) * np.exp(-flow * pt[::sub] / par.V)
        outputs["pg_symmetry_checks"].append(dict(**common, d_thermal=dthermal,
            max_temperature_gap=float(np.max(abs(diff_t))), max_decay_residual=np.max(abs(diff_pred - (chem[:, 1] - chem[:, 0]))),
            decay_per_hour=flow / par.V, t_decision=pt[-1]))
    sizes = [CFG["action_grid"], CFG["nested_grid"]]
    for size in sizes:
        stride = (len(grid) - 1) // (size - 1)
        for guard in ("unrestricted_temperature", "screened_temperature"):
            valid = np.arange(0, len(grid), stride)
            if guard == "screened_temperature":
                if prefix[..., 4].max() > limit + 1e-10:
                    valid = np.array([], dtype=int)
                else:
                    valid = valid[np.max(temp[:, valid], axis=(0, 2)) <= limit + 1e-10]
            if not len(valid):
                outputs["infeasible"].append(dict(**common, grid_size=size, guard=guard, reason="empty common screened grid"))
                continue
            loss = cost[valid]
            cells = envelope(loss)
            opt = np.argmin(loss, axis=0)
            nominal = int(np.argmin(abs(grid[valid] - 1)))
            oracle = loss[opt, [0, 1]].mean()
            blind_best = np.min(loss.mean(axis=1))
            for design, d in dists.items():
                bprob = bayes_probabilities(loss, d, cells)
                mprob = map_probabilities(loss, d)
                risk = expected(bprob, loss)
                # Sum advantages directly to preserve signal at a 1e-90 oracle
                # gap when the order-one expected costs coincide in double precision.
                regret = expected(bprob, loss - loss[opt, [0, 1]])
                bound = overlap(d) * (blind_best - oracle)
                if regret + 2e-10 < bound or risk > blind_best + 2e-10:
                    raise ArithmeticError("decision bound violated")
                row = dict(**common, guard=guard, grid_size=size, feasible_actions=len(valid), design=design,
                    prefix_h=pt[-1], terminal_h=t[-1], d_mahalanobis=d, overlap=overlap(d),
                    thermal_d=dthermal, oracle_J=oracle, Bayes_J=risk, oracle_gap=regret,
                    overlap_bound=bound, no_data_J=blind_best, nominal_J=float(loss[nominal].mean()),
                    MAP_J=expected(mprob, loss), u0_star=grid[valid[opt[0]]], u1_star=grid[valid[opt[1]]],
                    Bayes_IAE=expected(bprob, iae[valid]), Bayes_ISE=expected(bprob, ise[valid]),
                    Bayes_ITAE=expected(bprob, itae[valid]), Bayes_thermal_degree_h=expected(bprob, thermal_area[valid]),
                    Bayes_abs_move_factor=expected(bprob, abs(grid[valid, None] - 1)),
                    Bayes_boundary_probability=float(bprob[[0,-1]].sum() / 2) if len(bprob)>1 else 1.0,
                    Bayes_oracle_abs_action_error_factor=expected(bprob, abs(grid[valid,None] - grid[valid[opt]][None,:])),
                    Bayes_mean_duty_factor=expected(bprob, grid[valid,None]) if plant == "PG" else 1.)
                outputs["decisions"].append(row)
                if size == CFG["action_grid"] and guard == "unrestricted_temperature":
                    for j in np.flatnonzero(np.max(bprob, axis=1)>1e-10):
                        outputs["action_probabilities"].append(dict(**common, design=design, action_factor=grid[valid[j]],
                            pr_given_world0=bprob[j,0], pr_given_world1=bprob[j,1]))
        # State risk is independent of the terminal control/action grid.
        if size == sizes[0]:
            norm = pg.XS if plant == "PG" else eb.XS
            for design, d in dists.items():
                f = np.sqrt(posterior_variance_factor(d))
                delta = terminal_start[1] - terminal_start[0]
                for j, name in enumerate(names):
                    outputs["state_estimation"].append(dict(**common, design=design, state=name, 
                        RMSE=abs(delta[j]) * f, normalization=norm[j], normalized_RMSE=abs(delta[j]) * f / norm[j]))
                z_gap = np.diff(concentration(plant, terminal_start))[0]
                outputs["state_estimation"].append(dict(**common, design=design, state="task_output",
                    RMSE=abs(z_gap)*f, normalization=scale, normalized_RMSE=abs(z_gap)*f/scale))


def write_table(path, rows):
    if not rows:
        path.write_text("")
        return
    # Some tables contain both five- and six-dimensional states.
    keys = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--case", choices=[r[0] for r in CFG["cases"]])
    args = parser.parse_args()
    out = make_directory(args.out)
    make_directory(out / "traces")
    for name, declared in SHA.items():
        if hashlib.sha256((HERE / "inputs" / name).read_bytes()).hexdigest() != declared:
            raise RuntimeError(f"model bytes changed: {name}")
    keys = ["decisions", "objective_grid", "history", "pg_symmetry_checks", "action_probabilities", "state_estimation", "infeasible"]
    records = {k: [] for k in keys}
    times = []
    for plant in CFG["families"]:
        for law in CFG["thermal_laws"][plant]:
            for family in CFG["families"][plant]:
                for case in CFG["cases"]:
                    if args.case and case[0] != args.case:
                        continue
                    started=time.perf_counter()
                    run_case(plant, law, family, case, records, out)
                    times.append(dict(plant=plant, law=law, pair=family, case=case[0], seconds=time.perf_counter()-started))
    for k, rows in records.items():
        write_table(out / f"{k}.csv", rows)
    write_table(out / "runtime.csv", times)
    meta=dict(python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__, platform=platform.platform(),
              OMP_NUM_THREADS=os.environ.get("OMP_NUM_THREADS"), OPENBLAS_NUM_THREADS=os.environ.get("OPENBLAS_NUM_THREADS"),
              protocol_sha256=hashlib.sha256((HERE / "protocol.json").read_bytes()).hexdigest(), input_sha256=SHA,
              rows={k: len(rows) for k, rows in records.items()}, seconds=sum(z["seconds"] for z in times))
    (out / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
