"""Two-factor IMM, separating hypothesis coverage from dense matrix arithmetic."""
from itertools import product

import numpy as np

from cstr import Bank, ModeFilter, SCENARIOS, csvout, run


class FactorBank(Bank):
    marginal = np.array([.7,.15,.15])
    base = np.outer(marginal,marginal).ravel()
    feed_cs = np.repeat([1.,1.035,.965],3)
    feed_ts = np.tile([350.,352.,348.],3)

    def forward(self, mass):
        # Contract the two latent axes separately. Each lazy-reset kernel is
        # diagonal plus rank one; no dense 9 by 9 transition is materialized.
        size = mass.shape[0]
        x = mass.reshape((size,3,3)+mass.shape[2:])
        trailing = (1,)*(x.ndim-3)
        for axis, shape in ((1,(1,3,1)),(2,(1,1,3))):
            shape = shape+trailing
            x = (1-self.jump)*x + self.jump*self.marginal.reshape(shape)*x.sum(axis=axis,keepdims=True)
        return x.reshape(mass.shape)

    def predict(self, u):
        offset = self.x
        weights = self.forward(self.w)
        centered = np.stack([m.x-offset for m in self.models], axis=1)
        first = self.forward(self.w[:,:,None]*centered)/weights[:,:,None]
        covs = np.stack([m.p for m in self.models], axis=1)
        noncentral = covs + centered[:,:,:,None]*centered[:,:,None,:]
        second = self.forward(self.w[:,:,None,None]*noncentral)/weights[:,:,None,None]
        mixed_cov = second-first[:,:,:,None]*first[:,:,None,:]
        for j, m in enumerate(self.models):
            m.x = offset+first[:,j]
            m.p = mixed_cov[:,j]
            m.predict(u)
        self.w = weights


def check():
    b = FactorBank(3,325.)
    rng = np.random.default_rng(9)
    b.w = rng.dirichlet(np.ones(9),size=3)
    p = (1-b.jump)*np.eye(3)+b.jump*b.marginal
    trans = np.kron(p,p)
    for m in b.models:
        m.x += rng.normal(0.,[.025,.8],(3,2))
    b.x = sum(b.w[:,j,None]*m.x for j,m in enumerate(b.models))
    w = b.w @ trans
    oracle = []
    u = np.array([298.,300.,302.])
    for j in range(9):
        frac = b.w*trans[:,j]/w[:,j,None]
        m = ModeFilter(3, 325., b.feed_cs[j], b.feed_ts[j])
        m.x = sum(frac[:,i,None]*s.x for i,s in enumerate(b.models))
        m.p[:] = 0.
        for i,s in enumerate(b.models):
            delta = s.x-m.x
            m.p += frac[:,i,None,None]*(s.p + delta[:,:,None]*delta[:,None,:])
        m.predict(u)
        oracle.append(m)
    b.predict(u)
    err = [np.max(np.abs(w-b.w))]
    for m,r in zip(b.models,oracle):
        err += [np.max(np.abs(m.x-r.x)), np.max(np.abs(m.p-r.p))]
    assert max(err)<1.e-10
    return max(err)


def main():
    csvout('factor_check.csv',[dict(max_abs_error_structured_vs_dense=check())])
    sims = []
    # Frozen controller tuning: same MPC, penalty, grid and horizon for all arms.
    for est,bank in [('EKF',Bank),('IMM',Bank),('tensorIMM',FactorBank)]:
        for label,seeds,scenarios in [
            ('main',range(100,116),SCENARIOS),
            ('stress',range(100,116),('fouling','combined')),
            ('new_mixed',range(300,316),('lean_hot','rich_cold'))]:
            result = run(seeds,est,'gridMPC',2.,scenarios,bank_class=bank)
            for r in result:
                r['block'] = label
            sims.extend(result)
    csvout('factor_episodes.csv',sims)
    summary=[]
    for est, block in product(['EKF','IMM','tensorIMM'],['main','stress','new_mixed']):
        g = [r for r in sims if r['estimator']==est and r['block']==block]
        for sc in ['ALL',*dict.fromkeys(r['scenario'] for r in g)]:
            sel = [r for r in g if sc=='ALL' or r['scenario']==sc]
            summary.append(dict(estimator=est, block=block,scenario=sc,n=len(sel),
                                rmse_c=np.mean([r['rmse_c'] for r in sel]),
                                iae_c=np.mean([r['iae_c'] for r in sel]),
                                tv_jacket=np.mean([r['tv_jacket'] for r in sel]),
                                t_max=max(r['t_max'] for r in sel),
                                episodes_above_340=sum(r['min_above_340']>0 for r in sel)))
    csvout('factor_summary.csv',summary)
    print([r for r in summary if r['scenario']=='ALL'])


if __name__=='__main__':
    main()
