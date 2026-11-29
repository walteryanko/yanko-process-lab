"""Paired reduced-coordinate EKF, UKF and full-window MHE vs exact binary Bayes."""
import json
from pathlib import Path
import time

import numpy as np
import pandas as pd
from scipy.interpolate import CubicSpline
from scipy.special import expit

from reactor_pairs import (CFG, HERE, concentration, eb, initial_pair, integrate, pg,
                          write_table)

PRO = json.loads((HERE / "observer_protocol.json").read_text())


def terminal_map(plant, law, case, midpoint, v, valid, grid):
    nodes = np.linspace(-1, 1, 81)
    states = midpoint + nodes[:, None] * v
    _, prefix = integrate(plant, law, case[5], states, [1], case[2], 1)
    _, paths = integrate(plant, law, case[5], prefix[-1, 0], grid[valid], CFG["terminal_samples"], 1)
    scale = CFG["tracking_scale"][plant]
    target = concentration(plant, midpoint) + case[6] * scale
    cost = np.mean(((concentration(plant, paths[1:]) - target)/scale)**2, axis=0).T
    cost += CFG["effort_weight"] * ((grid[valid] - 1) / CFG["action_relative_half_width"][plant])**2
    return CubicSpline(nodes, cost, axis=0)


def linearized_update(kind, obs, functions):
    mu = np.zeros(len(obs))
    variance = np.ones(len(obs))
    for k, h in enumerate(functions):
        if kind == "EKF_scalar":
            predicted = h(mu)
            jac = h(mu, 1)
            innovation_var = jac * jac * variance + 1
            cross = variance * jac
        else:
            # Scalar scaled UKF: lambda=0, mean center weight zero,
            # covariance center weight 2, each outer point weight 1/2.
            spread = np.sqrt(variance)
            left, right = h(mu-spread), h(mu+spread)
            predicted = .5*(left+right)
            innovation_var = .25*(right-left)**2 + 2*(h(mu)-predicted)**2 + 1
            cross = .5 * spread * (right-left)
        mu = np.clip(mu + cross / innovation_var * (obs[:, k]-predicted), -1., 1.)
        variance = np.maximum(variance - cross*cross / innovation_var, 0.)
    return mu


def stratified(x):
    a, b = np.split(x, 2)
    estimate = .5*(a.mean()+b.mean())
    se = .5*np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    return float(estimate), float(se)


def suite(root=HERE/"results"):
    scales = CFG["tracking_scale"]
    rows, checks = [], []
    table = pd.read_csv(root/"objective_grid.csv", keep_default_na=False)
    count = 0
    tic = time.perf_counter()
    for plant in CFG["families"]:
        for law in CFG["thermal_laws"][plant]:
            for family in CFG["families"][plant]:
                for case in CFG["cases"]:
                    if case[0] not in PRO["cases"]:
                        continue
                    count += 1
                    key = dict(plant=plant, law=law, pair=family, case=case[0])
                    seed = PRO["seed_base"] + count
                    rng = np.random.default_rng(seed)
                    z = np.load(root / "traces" / f"{plant}_{law}_{family}_{case[0]}.npz")
                    grid, state = z["action"], z["state"]
                    # The first experiment stores the dense, two-world safety screen.
                    select = (table.plant==plant) & (table.law==law) & (table.pair==family) & (table.case==case[0])
                    subset = table[select].sort_values(["action_factor","world"])
                    costs = subset.cost.to_numpy().reshape(-1,2)
                    tmax = subset.Tmax.to_numpy().reshape(-1,2)
                    valid = np.where(np.max(tmax,axis=1) <= CFG["temperature_study_limits"][plant]+1e-10)[0]
                    if not len(valid) or np.max(z["prefix"][...,4]) > CFG["temperature_study_limits"][plant]:
                        continue
                    loss = costs[valid]
                    # Distribution-free finite-support interval. It remains meaningful
                    # when all Monte Carlo draws miss a rare change of command.
                    radii = np.ptp(loss,axis=0)
                    h_risk=np.sqrt(np.sum(radii*radii)*np.log(40)/(8*PRO["n_per_world"]))
                    opt = np.argmin(loss,axis=0)
                    blind = np.argmin(loss.mean(axis=1))
                    worlds = np.repeat([0,1],PRO["n_per_world"])
                    midpoint, pair, _ = initial_pair(plant,family,case[3] if plant=="PG" else case[4])
                    v = (pair[1]-pair[0])/2
                    nodes = np.linspace(-2,2,PRO["theta_nodes_forward"])
                    theta = np.linspace(-1,1,PRO["theta_nodes_MHE"])
                    _, pre = integrate(plant,law,case[5],midpoint+nodes[:,None]*v,[1],case[2],1)
                    pre = pre[:,0]
                    thermal = pre[...,4:] / np.array(CFG["temperature_sd"][plant])
                    h = [CubicSpline(nodes,thermal[k,:,j]) for k in range(len(pre)) for j in range(thermal.shape[2])]
                    task = CubicSpline(nodes,concentration(plant,pre[-1]))
                    ztrue = concentration(plant,z["prefix"][-1])
                    c = terminal_map(plant,law,case,midpoint,v,valid,grid)
                    error = np.max(np.abs(c(np.array([-1.,1.])).T-loss))
                    if error > 5e-8:
                        raise ArithmeticError("endpoint cost mismatch")
                    checks.append(dict(**key,max_endpoint_cost_error=error))
                    histories = z["prefix"][...,4:] / np.array(CFG["temperature_sd"][plant])
                    u = histories.transpose(1,0,2).reshape(2,-1)
                    ythermal = u[worlds]+rng.normal(size=(len(worlds),u.shape[1]))
                    eps_assay = rng.normal(size=len(worlds))
                    tie_world = rng.integers(0, 2, size=len(worlds))
                    for design in PRO["designs"]:
                        hf = h.copy()
                        mat = u
                        obs=ythermal
                        if design != "thermal":
                            at = 0 if design == "thermal_plus_early" else -1
                            sig = CFG["chemical_assay_sd"][plant]
                            assay = concentration(plant,z["prefix"][at])/sig
                            hf.append(CubicSpline(nodes,concentration(plant,pre[at])/sig))
                            mat = np.column_stack([u, assay])
                            obs = np.column_stack([ythermal,assay[worlds]+eps_assay])
                        diff = mat[1]-mat[0]
                        log_lr = (obs-.5*(mat[1]+mat[0]))@diff
                        post = expit(log_lr)
                        posterior_task = ztrue[0] + post*(ztrue[1]-ztrue[0])
                        decisions = {}
                        predictions = {}
                        decisions["Bayes_binary"] = np.argmin((1-post[:,None])*loss[:,0]+post[:,None]*loss[:,1],axis=1)
                        predictions["Bayes_binary"] = posterior_task
                        map_world=np.where(log_lr==0,tie_world,(log_lr>0).astype(int))
                        decisions["MAP_binary"] = opt[map_world]
                        predictions["MAP_binary"] = ztrue[map_world]
                        decisions["no_data"] = np.full(len(worlds),blind)
                        predictions["no_data"] = np.full(len(worlds),ztrue.mean())
                        for method in ("EKF_scalar","UKF_scalar","MHE_scalar"):
                            if method == "MHE_scalar":
                                # Unweighted whitened least squares plus Gaussian arrival, all measurements in window.
                                curves = np.array([f(theta) for f in hf])
                                centered = curves-curves[:,len(theta)//2, None]
                                obs_cent = obs-curves[:,len(theta)//2]
                                score = (centered*centered).sum(axis=0)+theta*theta-2*obs_cent@centered
                                est=theta[np.argmin(score,axis=1)]
                            else:
                                est=linearized_update(method,obs,hf)
                            decisions[method] = np.argmin(c(est),axis=1)
                            predictions[method] = task(est)
                        oracle = loss[opt[worlds],worlds]
                        bayes = loss[decisions["Bayes_binary"],worlds]
                        for method, action in decisions.items():
                            perf = loss[action,worlds]
                            rmse = np.sqrt(stratified((predictions[method]-ztrue[worlds])**2)[0])
                            risk, riskse=stratified(perf)
                            rg, rgse=stratified(perf-oracle)
                            dg, dgse=stratified(perf-bayes)
                            h_excess = 0. if method=="Bayes_binary" else 2*h_risk
                            rows.append(dict(**key,design=design,method=method,seed=seed,N=len(worlds),
                                task_RMSE=rmse,normalized_task_RMSE=rmse/scales[plant],
                                J=risk,J_se=riskse,oracle_gap_mean=rg,oracle_gap_se=rgse,
                                excess_over_Bayes=dg,excess_paired_se=dgse,
                                excess_CI95_lo=dg-1.96*dgse,excess_CI95_hi=dg+1.96*dgse,
                                J_Hoeffding95_lo=risk-h_risk,J_Hoeffding95_hi=risk+h_risk,
                                excess_Hoeffding95_lo=dg-h_excess,excess_Hoeffding95_hi=dg+h_excess))
    write_table(root/"observer_comparison.csv",rows)
    write_table(root/"observer_model_checks.csv",checks)
    print(json.dumps(dict(cohorts=count,rows=len(rows),seconds=time.perf_counter()-tic,
                          max_endpoint_error=max(r["max_endpoint_cost_error"] for r in checks))))


if __name__=="__main__":
    suite()
