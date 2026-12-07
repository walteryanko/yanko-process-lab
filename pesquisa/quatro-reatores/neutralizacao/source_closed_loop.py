"""Reproduz os patamares da Fig. 21 com parâmetros e saturação da campanha."""
from campaign import *
def main():
    source=pd.read_csv(D/'source_plateaux.csv')
    ref=np.repeat(source.ref.to_numpy(),200)[:,None]
    data=np.array([0]),np.full_like(ref,QN),ref,np.zeros_like(ref)
    lock=json.loads((D/'selection.json').read_text());EST.update(lock['estimators']);CTL.update(lock['controllers'])
    for label in ['baseline','winner']:
        _,rows=simulate(*lock[label],data,trace=True)
        frame=pd.DataFrame(rows,columns='time_min seed setpoint pH_true y Wb_true Wb_hat qb qbhat u'.split())
        source[label]=np.interp(source.time_min,frame.time_min,frame.pH_true)
        print(label,'IAE',np.abs(frame.pH_true-frame.setpoint).sum()*.25,'last plateau max deviation',abs(source[label]-source.ref).max())
    print('source endpoint max error',abs(source.source_pH_approx-source.ref).max())
    source.to_csv(D/'source_comparison.csv',index=False)
if __name__=='__main__':main()
