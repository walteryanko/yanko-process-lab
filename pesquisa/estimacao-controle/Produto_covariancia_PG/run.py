"""Run from any directory with gcc and numpy. Writes checks/benchmark to stdout."""
import ctypes
import json
import os
import platform
from pathlib import Path
import subprocess
import tempfile
import time

import numpy as np

ROOT = Path(__file__).resolve().parent
DT = 0.001
N = 512
REPEATS = 240
P_CP = np.array([146.5, 75.4, 192.6, 81.6])
V = 1.89
E_OVER_R = 75362.4 / 8.314
HEAT = 91556.9
K0 = 16.96e12


def build_model(x, u, derivative=False):
    ca, cb, cc, cm, t, tj = x
    fa, fb, fm, mw, t0, ta = u
    volflow = fa / 14.8 + fb / 55.3 + fm / 24.7
    dilution = volflow / V
    k = K0 * np.exp(-E_OVER_R / t)
    r = k * ca
    ua = mw * P_CP[1] * (-np.expm1(-30385.6 / (mw * P_CP[1])))
    sensible = fa * P_CP[0] + fb * P_CP[1] + fm * P_CP[3]
    q = ua * (ta - t)
    cap = V * (P_CP @ x[:4])
    dt = (q - sensible * (t - t0) + HEAT * V * r) / cap
    jacket_capacity = 55.3 * 1.1 * P_CP[1]
    if derivative:
        return np.array([(fa - volflow * ca) / V - r, (fb - volflow * cb) / V - r,
                         r - dilution * cc, (fm - volflow * cm) / V, dt,
                         (mw * P_CP[1] * (ta - tj) - q) / jacket_capacity])
    j = np.zeros((6, 6))
    j[:4, :4] = -dilution * np.eye(4)
    dr_dt = r * E_OVER_R / t**2
    for col, value in [(0, k), (4, dr_dt)]:
        j[:3, col] += np.array([-value, -value, value])
    j[4, :4] = -dt * V * P_CP / cap
    j[4, 0] += HEAT * V * k / cap
    j[4, 4] = (-ua - sensible + HEAT * V * dr_dt) / cap
    j[5, 4] = ua / jacket_capacity
    j[5, 5] = -mw * P_CP[1] / jacket_capacity
    return np.eye(6) + DT * j


def generate():
    rng = np.random.default_rng(1327)
    x = rng.uniform([0.05, 20, 0.5, 2, 300, 280], [2.5, 48, 3.3, 4.2, 350, 325], size=(N, 6))
    u = rng.uniform([30, 400, 38, 70, 294, 287], [42, 495, 51, 800, 300, 295], size=(N, 6))
    f = np.stack([build_model(s, a) for s, a in zip(x, u)])
    unit = np.eye(6)
    jac_error = 0.0
    for i in range(20):
        steps = 1e-5 * np.maximum(np.abs(x[i]), 1.0)
        cols = [(build_model(x[i] + dl * step, u[i], True)
                 - build_model(x[i] - dl * step, u[i], True)) / (2 * step)
                for dl, step in zip(unit, steps)]
        numeric = unit + DT * np.array(cols).T
        jac_error = max(jac_error, float(np.max(np.abs(numeric - f[i]))))
    l = rng.standard_normal((N, 6, 6))
    return f, l @ l.transpose(0, 2, 1) + 0.001 * unit, jac_error


def benchmark():
    f, p, jac_error = generate()
    reference = f @ p @ f.transpose(0, 2, 1)
    results = {"samples": N, "repeats": REPEATS, "max_jacobian_absolute_error": jac_error,
               "gcc": subprocess.check_output(["gcc", "-dumpfullversion"], text=True).strip(),
               "numpy": np.__version__, "cpu": platform.machine(),
               "threads_inside_C_kernel": 1}
    for line in Path('/proc/cpuinfo').read_text().splitlines():
        if line.startswith('model name'):
            results['cpu'] = line.split(':', 1)[1].strip()
            break
    with tempfile.TemporaryDirectory() as td:
        so = Path(td) / "kernel.so"
        subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", str(ROOT/"pg_covariance.c"),
                        "-o", str(so)], check=True)
        lib = ctypes.CDLL(os.fspath(so))
        arr = np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS")
        names = ["dense", "sparse", "restricted"]
        stats = {name: [] for name in names}
        fixed_out = {name: np.empty_like(p) for name in names}
        for name in names:
            func = getattr(lib, name)
            func.argtypes = [ctypes.c_size_t, arr, arr, arr]
            func.restype = None
            func(N, f, p, fixed_out[name])
        for i in range(REPEATS):
            for name in names[i % 3:] + names[:i % 3]:
                func = getattr(lib, name)
                out = fixed_out[name]
                start = time.perf_counter_ns()
                func(N, f, p, out)
                stats[name].append((time.perf_counter_ns() - start) / N)
        for name in names:
            delta = np.linalg.norm(fixed_out[name] - reference, axis=(1, 2))
            rel = delta / np.linalg.norm(reference, axis=(1, 2))
            results[name] = {"p50_ns_per_matrix": float(np.median(stats[name])),
                             "p95_ns_per_matrix": float(np.quantile(stats[name], .95)),
                             "max_relative_frobenius_error": float(np.max(rel))}
        assert jac_error < 1e-7
        assert all(results[name]["max_relative_frobenius_error"] < 1e-13 for name in names)
    return results


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
