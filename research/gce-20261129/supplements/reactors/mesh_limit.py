"""A weak Gaussian signal and a finite actuator mesh have noncommuting limits."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.integrate import quad
from scipy.special import expit, logit, ndtr
from scipy.stats import norm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from binary_risk import envelope
from reactor_pairs import CFG,HERE,concentration,initial_pair,integrate,write_table


def kinks(cost):
    cells=sorted(envelope(cost),key=lambda z:z[1])
    s=cost[:,1]-cost[:,0]
    result=[]
    for (i,_,up),(j,lo,_) in zip(cells,cells[1:]):
        if abs(lo-up)>1e-8:
            raise ArithmeticError("gap between cells")
        w=s[i]-s[j]
        if w < -1e-12:
            raise ArithmeticError("nonconcave Bayes risk")
        if w>0:
            result.append((.5*(lo+up),w))
    return result


def marginal(d,pir,k):
    if not k:
        return 0.
    b,jump=np.array(k).T
    distance=logit(b)-logit(pir)
    return norm.pdf(d/2)*np.sqrt(pir*(1-pir))*np.sum(jump*np.sqrt(b*(1-b))*np.exp(-.5*(distance/d)**2))


def cumulative(d,p0,k):
    if not k or d==0:
        return 0.
    return quad(lambda s:marginal(s,p0,k),0,d,epsrel=3e-10,epsabs=1e-16,limit=160)[0]


def mesh_scalar(out):
    def expec(func,d):
        # The integrands are even. The marginal density of Y is (N(-d/2,1)+N(d/2,1))/2.
        return quad(lambda z:func(z)* (norm.pdf(z-d/2)+norm.pdf(z+d/2)),
                    0,11+d/2,epsrel=2e-9,epsabs=1e-13,limit=1000)[0]
    rows=[]
    for d in [.004,.008,.016,.032,.064,.128,.256]:
        cont=expec(lambda y:(np.tanh(d*y/2)/d)**2,d)
        for delta in [.5,.25,.125,.0625,.03125,.015625,.0078125]:
            # Integer grids include x=0 and both endpoints.
            g=np.arange(-1,1+delta/2,delta)
            loss=np.column_stack([(g+1)**2,(g-1)**2])
            kk=kinks(loss)
            v=cumulative(d,.5,kk)/d**2
            lam=d/delta
            def limit_integrand(z):
                w=lam*z/2
                err=w-np.rint(w)
                return z*z/4-(err/lam)**2
            # The switching points of the limiting rounded normal are known.
            points=np.arange(1/lam,12,2/lam)
            limit=quad(lambda z:2*norm.pdf(z)*limit_integrand(z),0,12,points=points,limit=1000,epsabs=1e-13)[0]
            rows.append(dict(d=d,grid_spacing=delta,signal_over_mesh=lam,bounded_value_over_d2=v,
                continuous_value_over_d2=cont,crossover_limit=limit))
    write_table(out/"mesh_analytic_example.csv",rows)
    return pd.DataFrame(rows)


def reactors(out):
    rows=[]
    breakpoints=[]
    for plant,law,pair in [("PG","M0","null"),("EB","constant_Q","thermal_tangent"),("EB","gradient_Q","thermal_tangent")]:
        case=[x for x in CFG["cases"] if x[0]=="central"][0]
        base,xx,_=initial_pair(plant,pair,case[3] if plant=="PG" else case[4])
        _,pre=integrate(plant,law,case[5],xx,[1],case[2],1)
        size=385
        hw=CFG["action_relative_half_width"][plant]
        a=np.linspace(1-hw,1+hw,size)
        _,paths=integrate(plant,law,case[5],pre[-1,0],a,CFG["terminal_samples"],CFG["dense_subdivisions"])
        trk=CFG["tracking_scale"][plant]
        cost=(((concentration(plant,paths[CFG["dense_subdivisions"]::CFG["dense_subdivisions"]])-concentration(plant,base))/trk)**2).mean(axis=0)
        cost += CFG["effort_weight"]*((a-1)/hw)[:,None]**2
        safe=(np.max(paths[...,4],axis=(0,2))<=CFG["temperature_study_limits"][plant]+1e-10)
        for n in [13,25,49,97,193,385]:
            indices=np.arange(0,size,(size-1)//(n-1))
            indices=indices[safe[indices]]
            k=kinks(cost[indices])
            p0=.5
            for b,j in k:
                breakpoints.append(dict(plant=plant,law=law,pair=pair,mesh=n,b=b,slope_jump=j,absolute_log_odds_distance=abs(logit(b)-logit(p0))))
            for d in [.005,.01,.02,.05,.1,.25,.5,1,2,4]:
                rows.append(dict(plant=plant,law=law,pair=pair,mesh=n,feasible=len(indices),d=d,
                                  num_switches=len(k),closest_log_odds_boundary=min(abs(logit(b)-logit(p0)) for b,j in k),
                                  value=cumulative(d,p0,k),marginal_value=marginal(d,p0,k)))
    write_table(out/"mesh_reactors.csv",rows)
    write_table(out/"mesh_decision_boundaries.csv",breakpoints)
    return pd.DataFrame(rows)


def main():
    out=HERE/"results"
    f=mesh_scalar(out)
    r=reactors(out)
    base=pd.read_csv(out/"decisions.csv",keep_default_na=False)
    checks=[]
    for (plant,law,pair),q in r.groupby(["plant","law","pair"]):
        g=base[(base.plant==plant)&(base.law==law)&(base.pair==pair)&(base.case=="central")&
               (base.grid_size==49)&(base.guard=="screened_temperature")]
        bk=pd.read_csv(out/"mesh_decision_boundaries.csv",keep_default_na=False)
        bk=bk[(bk.plant==plant)&(bk.law==law)&(bk.pair==pair)&(bk.mesh==49)]
        k=list(zip(bk.b,bk.slope_jump))
        for row in g.itertuples():
            checks.append(dict(plant=plant,law=law,pair=pair,design=row.design,analytic_gain=cumulative(row.d_mahalanobis,.5,k),
                               integrated_gain=row.no_data_J-row.Bayes_J))
    w=pd.DataFrame(checks)
    err=np.max(abs(w.analytic_gain-w.integrated_gain))
    if err>5e-9:
        raise ArithmeticError(err)
    w.to_csv(out/"mesh_value_checks.csv",index=False)
    plt.rcParams.update({"font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42})
    fig,ax=plt.subplots(figsize=(7.25,4.7))
    for delta,col in zip([.5,.125,.03125,.0078125],["#b35e35","#d9963d","#39927c","#24577d"]):
        g=f[f.grid_spacing==delta]
        ax.semilogx(g.d,g.bounded_value_over_d2,'o-',color=col,ms=4,label=f"Passo de ação = {delta:g}".replace(".",","))
    g=f[f.grid_spacing==.5]
    ax.semilogx(g.d,g.continuous_value_over_d2,"k--",lw=1.8,label="Ação contínua")
    ax.set(xlabel="Separação gaussiana d",ylabel="Valor da medição dividido por d²",ylim=(-.012,.278))
    ax.legend(frameon=False,ncol=2,fontsize=9,loc="upper center",bbox_to_anchor=(.5,-.22))
    ax.grid(alpha=.2)
    ax.set_title("Uma grade de comando pode esconder o valor de um sensor",loc="left",fontweight="bold",fontsize=13)
    fig.subplots_adjust(left=.105,right=.98,top=.87,bottom=.30)
    for ext in ["pdf","png"]:
        fig.savefig(HERE/"figures"/f"mesh_weak_signal.{ext}",dpi=170)
    print(json.dumps({"kink_reactor_check_max_abs":err,"reactor_rows":len(r),"scalar_rows":len(f)}))


if __name__=="__main__":
    main()
