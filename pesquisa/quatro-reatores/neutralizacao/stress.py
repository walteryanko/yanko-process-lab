"""Post-selection identification stress, discretization check and covariance sensitivity."""
import json
import pandas as pd
from scipy.integrate import solve_ivp
from campaign import *

def main():
    lock=json.loads((D/'selection.json').read_text())
    EST.update(lock['estimators']);CTL.update(lock['controllers'])
    original=episodes('holdout')
    # Paired sensitivity only: same forty test episodes, same pH noise, new acid steps.
    acid=np.full_like(original[1],Q1)
    for j,s in enumerate(original[0]):
        g=np.random.default_rng(10000+int(s))
        for t in (20,70,110):
            acid[t:,j]=Q1+g.uniform(-1.8,1.8)
    out=[]
    for scenario in ('ordinary','covariance','acid_uncertain'):
        for key in ('baseline','winner'):
            e,c=lock[key]
            df,_=simulate(e,c,original,acid_steps=acid if scenario=='acid_uncertain' else None,
                          covariance=scenario=='covariance')
            df['pair']=key;df['case']=scenario
            out.append(df)
    df=pd.concat(out);df.to_csv(D/'sensitivity.csv',index=False)
    print(df.groupby(['case','pair'])[['rmse','control','actuator_TV']].mean())
    states=[]
    for factor in (.9,1.1):
        plant=eq(np.array([QN]),np.array([UN]))
        u=factor*UN
        def rhs(t,x):
            h,a,b=x;total=Q1+QN+u
            return ((total-CV*np.sqrt(h))/A,(Q1*(WA[0]-a)+QN*(WA[1]-a)+u*(WA[2]-a))/(A*h),
                    (Q1*(WB[0]-b)+QN*(WB[1]-b)+u*(WB[2]-b))/(A*h))
        ref=solve_ivp(rhs,[0,3000],plant[0],method='DOP853',rtol=1e-11,atol=1e-13,dense_output=True)
        for k in range(201):
            alt=ref.sol(k*DT)
            states.append(dict(step=factor,time_s=k*DT,ph_rk4=float(ph(plant)[0]),ph_dop853=float(ph(alt))))
            plant=advance(plant,QN,u)
    n=pd.DataFrame(states);n.to_csv(D/'nominal_step.csv',index=False)
    print('Max pH integration discrepancy',abs(n.ph_rk4-n.ph_dop853).max())
if __name__=='__main__': main()
