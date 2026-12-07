"""Decision crossover from paired means of the H16 / NMPC40 comparison, 22 November.
Input is the original xlsx or the extracted means in historical_means.csv.
Weights multiply IAE and 1-weight multiplies RMSE, each divided by a matched-model PI/FKE mean.
"""
from pathlib import Path
import csv
import numpy as np
import pandas as pd
DIR=Path(__file__).resolve().parent
if (DIR/'comparacoes.xlsx').exists():
    import openpyxl
    book=openpyxl.load_workbook(DIR/'comparacoes.xlsx',data_only=True,read_only=True)
    data=list(book['Duas leis térmicas'].values)
    rows=[]
    for r in data[107:111]:
        law,condition=r[:2]
        pi_index=5 if law=='Q fixo' else 17
        if condition.startswith('Reciclo'):pi_index+=1
        pi=data[pi_index]
        assert pi[1]==condition
        if law=='Por gradiente':assert pi[0]=='Gradiente · ref. gradiente'
        rows.append([law,condition,pi[5],pi[8],r[4],r[7],r[3],r[6],r[9]])
    pd.DataFrame(rows,columns=['law','scenario','PI_iae','PI_rmse','H16_iae','H16_rmse','N40_iae','N40_rmse','H16_joint_wins_of_48']).to_csv(DIR/'historical_means.csv',index=False)
df=pd.read_csv(DIR/'historical_means.csv')
# Delta of both dimensionless metrics between the finalists. Positive -> H16 worse.
di=(df.H16_iae-df.N40_iae)/df.PI_iae
dr=(df.H16_rmse-df.N40_rmse)/df.PI_rmse
assert (di>0).all() and (dr<0).all()
df['control_weight_crossover']=-dr/(di-dr)
df['H16_IAE_reduction_pct_vs_matched_PI']=100*(1-df.H16_iae/df.PI_iae)
df['H16_RMSE_reduction_pct_vs_matched_PI']=100*(1-df.H16_rmse/df.PI_rmse)
df['N40_IAE_reduction_pct_vs_matched_PI']=100*(1-df.N40_iae/df.PI_iae)
df['N40_RMSE_reduction_pct_vs_matched_PI']=100*(1-df.N40_rmse/df.PI_rmse)
df.to_csv(DIR/'historical_decision.csv',index=False)
print(df[['law','scenario','control_weight_crossover','N40_RMSE_reduction_pct_vs_matched_PI']].to_string(index=False))
print('balanced condition-weight average crossover:',-dr.mean()/(di.mean()-dr.mean()))
print('max ratio matched PI over 4 conditions:')
for method in ['H16','N40']:
    print(method, max((df[method+'_iae']/df.PI_iae).max(),(df[method+'_rmse']/df.PI_rmse).max()))
