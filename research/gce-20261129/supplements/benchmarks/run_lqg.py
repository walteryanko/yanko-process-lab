#!/usr/bin/env python3
"""Independent Riccati/Kalman and closed-loop-moment computations for 2D LQG."""
import csv
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
R=ROOT/'results'
T=8


def linear_case(angle, coupling, scaled=False):
    D=np.diag([1000.,.1]) if scaled else np.eye(2)
    Di=np.linalg.inv(D)
    A=D@np.array([[1.,0.],[coupling,.9]])@Di
    B=D@np.array([[.6],[.1]])
    Q=Di.T@np.diag([1.,0.])@Di
    Qf=2*Q
    Rinput=np.array([[.2]])
    Qw=D@np.diag([.03,.3])@D.T
    P0=D@np.diag([1.,9.])@D.T
    H=np.array([[np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))]])@Di
    if angle==90:
        H=np.array([[0.,1.]])@Di
    sensor_var=.25
    S=[None]*(T+1); K=[None]*T; curvature=[None]*T;S[T]=Qf
    for t in reversed(range(T)):
        curvature[t]=Rinput+B.T@S[t+1]@B
        K[t]=np.linalg.solve(curvature[t],B.T@S[t+1]@A)
        S[t]=Q+A.T@S[t+1]@A-A.T@S[t+1]@B@K[t]
    oracle=np.trace(S[0]@P0)+sum(np.trace(S[t+1]@Qw) for t in range(T))
    x_cov=P0.copy(); p_minus=P0.copy(); direct_cost=0.; info_gap=0.; energy=0.
    same_state_error=0.; normalized_mse=0.; naive_mse=0.;mse1=0.;mse2=0.
    norm_cov=np.diag([1.,1/9])
    for t in range(T):
        gain=p_minus@H.T/(H@p_minus@H.T+sensor_var).item()
        post=(np.eye(2)-gain@H)@p_minus@(np.eye(2)-gain@H).T+sensor_var*gain@gain.T
        p_minus=A@post@A.T+Qw
        W=K[t].T@curvature[t]@K[t]
        info_gap+=np.trace(W@post)
        same_state_error+=(K[t]@post@K[t].T).item()
        local_energy=(K[t]@(x_cov-post)@K[t].T).item()
        direct_cost+=np.trace(Q@x_cov)+Rinput.item()*local_energy
        energy+=local_energy
        naive_mse+=np.trace(post)
        phys=Di@post@Di.T
        mse1+=phys[0,0];mse2+=phys[1,1]
        normalized_mse+=np.trace(norm_cov@phys)
        A_fb=A-B@K[t]
        x_cov=A_fb@(x_cov-post)@A_fb.T+A@post@A.T+Qw
    direct_cost+=np.trace(Qf@x_cov)
    assert abs(direct_cost-(oracle+info_gap))<2e-11
    return dict(angle_deg=angle,coupling=coupling,scaled_units=int(scaled),
                oracle_cost=oracle,partial_cost=direct_cost,advantage_trace=info_gap,
                direct_minus_oracle=direct_cost-oracle,
                rmse_x1=np.sqrt(mse1/T),rmse_x2=np.sqrt(mse2/T),
                unscaled_trace_rmse=np.sqrt(naive_mse/(2*T)),
                dimensionless_equal_prior_rmse=np.sqrt(normalized_mse/(2*T)),
                energy=energy,action_rmse_on_identical_state=np.sqrt(same_state_error/T))


if __name__=='__main__':
    R.mkdir(exist_ok=True)
    rows=[]
    for coupling in [0.,.25]:
        for angle in np.linspace(0.,90.,19):
            plain=linear_case(angle,coupling)
            converted=linear_case(angle,coupling,True)
            assert abs(converted['advantage_trace']-plain['advantage_trace'])<2e-11
            rows.extend([plain,converted])
    with (R/'lqg_direction.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    print(f'{len(rows)} Riccati/moment comparisons with coordinate congruence passed.')
