"""Optional digitization: python figure_source.py Sharma2005.pdf. Then python source_closed_loop.py.
PDF coordinates in the University-author copy, not rendered pixels.
"""
import sys
import hashlib
from pathlib import Path
import fitz
import numpy as np
import pandas as pd
D=Path(__file__).resolve().parent
path=Path(sys.argv[1])
assert hashlib.sha256(path.read_bytes()).hexdigest()=='afb4b3855b36bd0089f1053f687a062b82ad90cf0d493c1352c1342742813e41'
doc=fitz.open(path)
figure=doc[8].get_drawings()
dots=[s['rect'] for s in figure[596:1051]]
def to_ph(pos):return 3+(204.043-pos)*7/(204.043-52.546)
def time(pos):return (pos-68.817)*950/(260.412-68.817)
setpoints=[round(2*to_ph(seg[1].y))/2 for seg in figure[1051]['items'] if abs(seg[1].y-seg[2].y)<.3]
time_values=np.array([time((b.x0+b.x1)/2) for b in dots])
ph_values=np.array([to_ph((b.y0+b.y1)/2) for b in dots])
order=np.argsort(time_values)
t=np.arange(len(setpoints))*50+47.5
pd.DataFrame({'time_min':t,'ref':setpoints,'source_pH_approx':np.interp(t,time_values[order],ph_values[order])}).to_csv(D/'source_plateaux.csv',index=False)
path8=doc[3].get_drawings()[59]
print('Figure 8 lower, initial and upper graphical steady states',*[6+(637.024-y)*3.5/(637.024-549.083) for y in [path8['rect'].y1,path8['items'][0][1].y,path8['rect'].y0]])
