"""Post-primary challenge with exactly conserved chemical inventories in each twin pair."""
import json
import sys
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from reactor_pairs import CFG,pg,eb,concentration,integrate,write_table
from binary_risk import bayes_probabilities,map_probabilities,overlap,posterior_variance_factor


def run():
    rows,checks,empty,trace_path=[],[],[],HERE/"traces"
    trace_path.mkdir(exist_ok=True)
    for plant,law in [("PG","M0"),("EB","constant_Q"),("EB","gradient_Q")]:
        if plant=="PG":
            direction=np.array([-1.,-1.,1.,0.,0.,0.])
            inventory=np.array([[1.,0.,1.,0.,0.,0.],[0.,1.,1.,0.,0.,0.],[0.,0.,0.,1.,0.,0.]])
            base=pg.steady()["x"]
        else:
            direction=np.r_[eb.NU[:,2]/2.,0.]
            inventory=np.array([[0.,1.,1.,1.,0.],[1.,0.,1.,2.,0.]])
            base=eb.BASE
        assert np.max(abs(inventory@direction))==0
        for case in CFG["cases"]:
            label,split,n,dpg,deb,feed,shift=case
            key=dict(plant=plant,law=law,case=label,split=split)
            delta=dpg if plant=="PG" else deb
            x=base+np.array([-1.,1.])[:,None]*delta*direction
            sub=CFG["dense_subdivisions"]
            _,pre=integrate(plant,law,feed,x,[1],n,sub)
            pre=pre[:,0]
            samp=pre[::sub]
            a=np.linspace(1-CFG["action_relative_half_width"][plant],1+CFG["action_relative_half_width"][plant],49)
            _,z=integrate(plant,law,feed,pre[-1],a,CFG["terminal_samples"],sub)
            err=concentration(plant,z)-(concentration(plant,base)+shift*CFG["tracking_scale"][plant])
            costs=((err[sub::sub]/CFG["tracking_scale"][plant])**2).mean(axis=0)
            costs+=CFG["effort_weight"]*((a-1)/CFG["action_relative_half_width"][plant])[:,None]**2
            ti=z[...,4].max(axis=(0,2))
            limit=CFG["temperature_study_limits"][plant]
            valid=np.flatnonzero(ti<=limit+1e-10) if np.max(pre[...,4])<=limit+1e-10 else np.array([],dtype=int)
            dtherm=np.linalg.norm((samp[:,1,4:]-samp[:,0,4:])/np.array(CFG["temperature_sd"][plant]))
            cs=concentration(plant,samp)
            dz=cs[-1,1]-cs[-1,0]
            pre_cons=np.max(np.abs((pre[:,1]-pre[:,0])@inventory.T))
            post_cons=np.max(np.abs((z[:,:,1]-z[:,:,0])@inventory.T))
            checks.append(dict(**key,thermal_d=dtherm,max_inventory_difference=max(pre_cons,post_cons),
                               max_prefix_temperature=pre[...,4].max(), feasible=len(valid)))
            np.savez_compressed(trace_path/f"{plant}_{law}_{label}.npz",initial=x,
                direction=direction,inventory=inventory,prefix=samp,actions=a,states=z[::sub],J=costs,allowed=valid)
            for guard,ind in [("unrestricted_temperature",np.arange(49)),("screened_temperature",valid)]:
                if not len(ind):
                    empty.append(dict(**key,guard=guard,detail="prefix violates temperature limit or all actions violate it"))
                    continue
                cost=costs[ind]
                oracle=float(np.min(cost,axis=0).mean()); blind=float(cost.mean(axis=1).min())
                for design,d in [("thermal",dtherm),("thermal_plus_fresh",np.hypot(dtherm,dz/CFG["chemical_assay_sd"][plant])),
                                 ("thermal_plus_early",np.hypot(dtherm,(cs[0,1]-cs[0,0])/CFG["chemical_assay_sd"][plant]))]:
                    pr=bayes_probabilities(cost,d)
                    risk=float(np.sum(pr*cost)/2)
                    gains=cost-cost.min(axis=0)
                    gap=float(np.sum(pr*gains)/2)
                    upper=float(np.sum(map_probabilities(cost,d)*gains)/2)
                    rows.append(dict(**key,guard=guard,design=design,d=d,actions=len(ind),oracle_J=oracle,
                            Bayes_J=risk,oracle_gap=gap,MAP_gap_upper=upper,no_data_gap=blind-oracle,
                            overlap_LB=overlap(d)*(blind-oracle),Bayes_task_RMSE=abs(dz)*np.sqrt(posterior_variance_factor(d)),
                            first_world_best=float(a[ind[np.argmin(cost[:,0])]]),second_world_best=float(a[ind[np.argmin(cost[:,1])]])))
    write_table(HERE/"results.csv",rows);write_table(HERE/"inventories.csv",checks);write_table(HERE/"empty.csv",empty)
    report=dict(configurations=len(checks),score_rows=len(rows),empty_screened=len(empty),
                max_inventory_residual=float(max(r["max_inventory_difference"] for r in checks)))
    (HERE/"run.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))


if __name__=="__main__":
    run()
