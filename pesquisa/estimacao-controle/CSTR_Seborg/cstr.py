"""Benchmark inferential control of the exothermic CSTR from SEMD Ex. 2.5.

Run with Python 3.10+, NumPy and SciPy. All tables are written next to this file.
"""
import csv
from itertools import product
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
DT = 0.05                             # min
N = 200                               # 10 min
RATIO = 72750 / 8.314                 # K
HEAT = 50000 / (1000 * .239)
JACKET = 50000 / (100 * 1000 * .239)
T_LIMIT = 340.0                       # illustrative study limit
SIGMA_T = .20                         # K
SCENARIOS = ('nominal', 'feed_plus', 'feed_minus', 'hot_feed')
HORIZON = 16                          # constant action for 0.8 min
OFFSETS = np.array([-2., -1.5, -1., -.5, -.25, 0., .25, .5, 1., 1.5, 2.])


def rate(temp):
    return 7.2e10 * np.exp(-RATIO / temp)


def rhs(c, t, u, cf, tf, ua_factor=1.):
    r = rate(t) * c
    return cf - c - r, tf - t + HEAT * r + ua_factor * JACKET * (u - t)


def rk4(c, t, u, cf, tf, dt, ua_factor=1.):
    a, b = rhs(c, t, u, cf, tf, ua_factor)
    d, e = rhs(c + .5*dt*a, t + .5*dt*b, u, cf, tf, ua_factor)
    f, g = rhs(c + .5*dt*d, t + .5*dt*e, u, cf, tf, ua_factor)
    h, j = rhs(c + dt*f, t + dt*g, u, cf, tf, ua_factor)
    return c + dt*(a + 2*d + 2*f + h)/6, t + dt*(b + 2*e + 2*g + j)/6


def equilibrium():
    def energy(t):
        return rhs(1/(1 + rate(t)), t, 300., 1., 350.)[1]
    t = brentq(energy, 320., 328.)
    return 1/(1 + rate(t)), t


def source_check():
    # Source demonstration uses the intermediate initial state and fixed Tc=300 K.
    c, t = .5, 350.
    for _ in range(2000):
        c, t = rk4(c, t, 300., 1., 350., .005)
    sol = solve_ivp(lambda _, x: rhs(*x, 300., 1., 350.), (0, 10), (.5, 350.),
                    method='DOP853', rtol=1e-11, atol=1e-12)
    c_ref, t_ref = sol.y[:, -1]
    assert abs(c-c_ref) < 1e-6 and abs(t-t_ref) < 1e-4
    c_eq, t_eq = equilibrium()
    return dict(c_source_ic_after_10min=c, t_source_ic_after_10min=t,
                c_error_vs_dop853=abs(c-c_ref), t_error_vs_dop853=abs(t-t_ref),
                c_eq_cold=c_eq, t_eq_cold=t_eq)


class Filter:
    """Both EKFs share a thermometer. The augmented version estimates c_Af."""
    def __init__(self, count, augmented, initial_temp):
        self.augmented = augmented
        self.dim = 3 if augmented else 2
        self.eye = np.eye(self.dim)
        self.x = np.tile(np.array([.86, initial_temp, 1.])[:self.dim], (count, 1))
        self.p = np.tile(np.diag(np.array([.035, .5, .02])[:self.dim]**2),
                         (count, 1, 1))
        self.q = np.diag(np.array([.0008, .035, .0025])[:self.dim]**2)

    def cf(self):
        return self.x[:, 2] if self.augmented else np.ones(len(self.x))

    def tf(self):
        return np.full(len(self.x), 350.)

    def update(self, y):
        var = self.p[:, 1, 1] + SIGMA_T**2
        k = self.p[:, :, 1] / var[:, None]
        self.x += k*(y-self.x[:, 1])[:, None]
        ikh = np.tile(self.eye, (len(y), 1, 1))
        ikh[:, :, 1] -= k
        self.p = ikh @ self.p @ ikh.transpose(0, 2, 1) + SIGMA_T**2*k[:, :, None]*k[:, None, :]

    def jac(self, c, t):
        k = rate(t)
        drdt = c*k*RATIO/t**2
        j = np.zeros_like(self.p)
        j[:, 0, 0], j[:, 0, 1] = -1-k, -drdt
        j[:, 1, 0], j[:, 1, 1] = HEAT*k, -1-JACKET+HEAT*drdt
        if self.augmented:
            j[:, 0, 2] = 1
        return j

    def predict(self, u):
        c, t = self.x[:, 0], self.x[:, 1]
        cf = self.cf()
        a, b = rhs(c, t, u, cf, self.tf())
        cm, tm = c + DT*.5*a, t + DT*.5*b
        # Jacobian of the discrete midpoint map, including the augmented state.
        f = self.eye + DT*self.jac(cm, tm) @ (self.eye + .5*DT*self.jac(c, t))
        self.p = f @ self.p @ f.transpose(0,2,1) + self.q
        a, b = rhs(cm, tm, u, cf, self.tf())
        self.x[:, 0] += DT*a
        self.x[:, 1] += DT*b


class ModeFilter(Filter):
    """Random-jump bank with fixed, off-grid feed hypotheses; two-state mode EKF."""
    def __init__(self, count, initial_temp, cf, tf):
        super().__init__(count, False, initial_temp)
        self.feed_c = cf
        self.feed_t = tf

    def cf(self):
        return np.full(len(self.x), self.feed_c)

    def tf(self):
        return np.full(len(self.x), self.feed_t)


class Bank:
    """IMM; structured transition gives exactly equivalent O(m) mixing of moments."""
    base = np.array([.4, .15, .15, .15, .15])
    jump = .035
    feed_cs = np.array([1., 1.035, .965, 1., 1.])
    feed_ts = np.array([350., 350., 350., 352., 348.])

    def __init__(self, size, t0):
        self.models = [ModeFilter(size, t0, c, t) for c, t in zip(self.feed_cs, self.feed_ts)]
        self.w = np.tile(self.base, (size,1))
        self.x = self.models[0].x.copy()

    def cf(self):
        return self.w @ self.feed_cs

    def tf(self):
        return self.w @ self.feed_ts

    def update(self, y):
        logw = np.log(np.maximum(self.w, 1e-300))
        for j, m in enumerate(self.models):
            v = m.p[:,1,1] + SIGMA_T**2
            logw[:,j] -= .5*(np.log(v) + (y-m.x[:,1])**2/v)
            m.update(y)
        un = np.exp(logw-logw.max(axis=1, keepdims=True))
        self.w = un/un.sum(axis=1, keepdims=True)
        self.x = sum(self.w[:,j,None]*m.x for j,m in enumerate(self.models))

    def predict(self, u):
        # P_ij=(1-jump)*delta_ij+jump*base_j. Mix centered moments stably by
        # combining each mode with the global mixture. No dense m by m product.
        mean = self.x
        cov = np.zeros_like(self.models[0].p)
        for j, m in enumerate(self.models):
            d = m.x-mean
            cov += self.w[:,j,None,None]*(m.p+d[:,:,None]*d[:,None,:])
        prior = (1-self.jump)*self.w + self.jump*self.base
        for j,m in enumerate(self.models):
            keep = (1-self.jump)*self.w[:,j]/prior[:,j]
            mix = 1.-keep
            d = m.x-mean
            m.p = (keep[:,None,None]*m.p + mix[:,None,None]*cov
                   + (keep*mix)[:,None,None]*d[:,:,None]*d[:,None,:])
            m.x = keep[:,None]*m.x + mix[:,None]*mean
            m.predict(u)
        self.w = prior


def check_mixing():
    """Independent dense reference for one prediction from unequal posteriors."""
    b = Bank(3, 325.)
    rng = np.random.default_rng(7)
    b.w = rng.dirichlet(np.ones(5), size=3)
    for m in b.models:
        m.x += rng.normal(0, [.02, .8], size=(3,2))
    b.x = sum(b.w[:,j,None]*m.x for j,m in enumerate(b.models))
    transition = (1-b.jump)*np.eye(len(b.base))+b.jump*b.base
    reference = []
    weights = b.w @ transition
    for j in range(5):
        m = ModeFilter(3, 325., b.feed_cs[j], b.feed_ts[j])
        w = b.w * transition[:,j] / weights[:,j,None]
        m.x = sum(w[:,i,None]*s.x for i,s in enumerate(b.models))
        m.p[:] = 0
        for i,s in enumerate(b.models):
            d = s.x-m.x
            m.p += w[:,i,None,None]*(s.p + d[:,:,None]*d[:,None,:])
        m.predict(np.array([300.,299.,302.]))
        reference.append(m)
    b.predict(np.array([300.,299.,302.]))
    errors = [np.max(np.abs(b.w-weights))]
    for m,r in zip(b.models,reference):
        errors += [np.max(np.abs(m.x-r.x)), np.max(np.abs(m.p-r.p))]
    assert max(errors) < 1e-10
    return max(errors)


def cascade_pi(flt, u, sp, integ, gain):
    c, t = flt.x[:, 0], flt.x[:, 1]
    cf = flt.cf()
    # Inverse steady-state material balance provides temperature feedforward.
    ksp = np.maximum(cf/sp-1., .03)
    t_ff = RATIO/np.log(7.2e10/ksp)
    err = c-sp
    t_sp = t_ff + gain*err + gain*integ/1.0
    # Inner temperature loop cancels the nominal energy terms.
    thermal = rhs(c, t, t, cf, flt.tf())[1]
    u_free = t + (2.5*(t_sp-t)-thermal)/JACKET
    cmd = np.clip(u_free, np.maximum(285., u-2), np.minimum(305., u+2))
    integrate = np.isclose(cmd, u_free) | ((u_free-cmd)*err < 0.)
    integ = integ + DT*np.where(integrate, err, 0.)
    return cmd, integ


def grid_mpc(flt, u, sp, penalty, robust=False):
    # Same actuator bounds and slew rate as the cascade; one move is blocked
    # across the prediction horizon. Return only the current control action.
    actions = np.clip(u[:, None] + OFFSETS[None, :], 285., 305.)
    if robust:
        c = np.stack([m.x[:,0] for m in flt.models],axis=1)[:,:,None]
        t = np.stack([m.x[:,1] for m in flt.models],axis=1)[:,:,None]
        cf, tf = flt.feed_cs[None,:,None], flt.feed_ts[None,:,None]
    else:
        c, t = flt.x[:,0,None,None], flt.x[:,1,None,None]
        cf, tf = flt.cf()[:,None,None], flt.tf()[:,None,None]
    controls = actions[:,None,:]
    cost = penalty*((controls-u[:,None,None])/2)**2
    for _ in range(HORIZON):
        a, b = rhs(c, t, controls, cf, tf)
        a, b = rhs(c + .5*DT*a, t + .5*DT*b, controls, cf, tf)
        c, t = c + DT*a, t + DT*b
        track = ((c-sp)/.02)**2
        cost = cost + track + 100*np.maximum((t-T_LIMIT)/2, 0.)**2
    cost += 4*track
    if robust:
        # Mix posterior expected regret with worst plausible regret. Plausible
        # means >= 8% posterior probability; at least the top mode qualifies.
        regret = cost-cost.min(axis=2, keepdims=True)
        expected = np.sum(flt.w[:,:,None]*regret, axis=1)
        worst = np.max(np.where(flt.w[:,:,None]>=.08, regret, -np.inf),axis=1)
        by_action = .7*expected + .3*worst
    else:
        by_action = cost[:,0,:]
    return actions[np.arange(len(u)), np.argmin(by_action, axis=1)]


def run(seeds, est, ctl, tuning, scenarios=SCENARIOS, bank_class=Bank):
    # Identical initial perturbations and temperature innovations in every arm.
    obs_noise, initial, scenario, seed_ids = [], [], [], []
    for s, seed in product(scenarios, seeds):
        rng = np.random.default_rng(seed)
        initial.append(rng.normal(0., [.006, .25]))
        obs_noise.append(rng.normal(0, SIGMA_T, N))
        scenario.append(s)
        seed_ids.append(seed)
    scenario = np.array(scenario)
    disturbances = np.array(initial)
    noise = np.array(obs_noise).T
    c0, t0 = equilibrium()
    c, t = c0+disturbances[:, 0], t0+disturbances[:, 1]
    size = len(t)
    flt = bank_class(size, t0) if est in ('IMM','tensorIMM') else Filter(size, est=='augEKF', t0)
    u = np.full(size, 300.)
    integ = np.zeros(size)
    sae, sse, tv, viol, max_t = np.zeros((5, size))
    max_t[:] = t
    for step in range(N):
        sp = c0 if step < 20 else (.84 if step < 116 else .89)
        flt.update(t+noise[step])
        # Left-rectangle point sampling for comparable RMSE and IAE conventions.
        sae += DT*np.abs(c-sp)
        sse += (flt.x[:, 0]-c)**2
        old_u = u
        if ctl == 'PI':
            u, integ = cascade_pi(flt, u, sp, integ, tuning)
        else:
            u = grid_mpc(flt, u, sp, tuning, robust=ctl=='regretMPC')
        tv += np.abs(u-old_u)
        active = (64 <= step < 152)
        cf = 1. + .05*active*((scenario=='feed_plus').astype(float)-(scenario=='feed_minus'))
        cf += .05*active*(scenario=='combined')
        tf = 350. + 3.*active*((scenario=='hot_feed') | (scenario=='combined'))
        cf += .043*active*((scenario=='rich_cold').astype(float)-(scenario=='lean_hot'))
        tf += 2.65*active*((scenario=='lean_hot').astype(float)-(scenario=='rich_cold'))
        ua = 1.-.05*active*(scenario=='fouling')
        for _ in range(4):
            c, t = rk4(c, t, u, cf, tf, DT/4, ua)
            viol += DT/4*(t>T_LIMIT)
            max_t = np.maximum(max_t, t)
        flt.predict(u)
    return [dict(estimator=est, controller=ctl, tuning=tuning, scenario=s, seed=si,
                 rmse_c=rm, iae_c=ma, tv_jacket=mv, t_max=tm, min_above_340=vs)
            for s, si, rm, ma, mv, tm, vs in
            zip(scenario, seed_ids, np.sqrt(sse/N), sae, tv, max_t, viol)]


def csvout(name, rows):
    with (HERE/name).open('w', newline='') as out:
        w = csv.DictWriter(out, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    checks = source_check()
    checks['max_abs_error_structured_vs_dense_mixing'] = check_mixing()
    csvout('source_check.csv', [checks])
    rows, training, stress = [], [], []
    arms = list(product(('EKF', 'augEKF', 'IMM'), ('PI','gridMPC'))) + [('IMM','regretMPC')]
    for est, ctl in arms:
        options = (25., 65., 120., 220., 400.) if ctl=='PI' else (.12, .6, 2., 6., 15.)
        scores = []
        for tuning in options:
            sims = run(range(4), est, ctl, tuning)
            # Training objective minimises IAE; any over-temperature dominates.
            score = np.mean([r['iae_c'] + 100*r['min_above_340'] for r in sims])
            scores.append(score)
            training.append(dict(estimator=est, controller=ctl, tuning=tuning, score=score))
        best = options[np.argmin(scores)]
        rows.extend(run(range(100,116), est, ctl, best))
        stress.extend(run(range(100,116), est, ctl, best, ('combined','fouling')))
    csvout('training.csv', training)
    csvout('episodes.csv', rows)
    csvout('stress.csv', stress)
    summary = []
    for (est, ctl), s in product(arms, ('ALL',*SCENARIOS)):
        group = [r for r in rows if (r['estimator'],r['controller'])==(est,ctl) and
                 (s=='ALL' or r['scenario']==s)]
        summary.append(dict(estimator=est, controller=ctl, tuning=group[0]['tuning'],
                            scenario=s, n=len(group),
                            rmse_c=np.mean([r['rmse_c'] for r in group]),
                            iae_c=np.mean([r['iae_c'] for r in group]),
                            tv_jacket=np.mean([r['tv_jacket'] for r in group]),
                            t_max=max(r['t_max'] for r in group),
                            episodes_above_340=sum(r['min_above_340']>0 for r in group)))
    csvout('summary.csv', summary)
    contrasts = []
    for reference, candidate in [(('EKF','gridMPC'),('IMM','gridMPC')),
                                 (('IMM','gridMPC'),('IMM','regretMPC'))]:
        for metric in ('rmse_c','iae_c','tv_jacket'):
            per_seed = []
            for seed in range(100,116):
                values = []
                for arm in (reference,candidate):
                    group = [r[metric] for r in rows if r['seed']==seed and
                             (r['estimator'],r['controller'])==arm]
                    values.append(np.mean(group))
                per_seed.append(values[1]-values[0])
            rng = np.random.default_rng(2026)
            indices = rng.integers(len(per_seed), size=(10000,len(per_seed)))
            low, high = np.percentile(np.array(per_seed)[indices].mean(1), [2.5,97.5])
            contrasts.append(dict(reference='+'.join(reference), candidate='+'.join(candidate),
                                  metric=metric, difference=np.mean(per_seed),
                                  boot_seed_CI95_low=low, boot_seed_CI95_high=high))
    csvout('contrasts.csv', contrasts)
    print(*[r for r in summary if r['scenario']=='ALL'], sep='\n')


if __name__ == '__main__':
    main()
