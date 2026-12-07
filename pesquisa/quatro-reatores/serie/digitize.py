"""Optional regeneration of figure data. Usage: python digitize.py path/to/93.pdf."""
import hashlib
import sys
from pathlib import Path
import fitz
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parent
pdf = Path(sys.argv[1])
assert hashlib.sha256(pdf.read_bytes()).hexdigest() == "9554d320cbe652432e9ce4e3e02b38efe247d2c8b789e1f61f50865567eb7d75"
paths = fitz.open(pdf)[3].get_drawings()
t = np.arange(351)*.002

def extract(indices, y0, y1, v0, v1):
    coords = []
    for index in indices:
        for shape, start, end in paths[index]["items"]:
            assert shape == "l"
            coords.extend([tuple(start), tuple(end)])
    xx, yy = np.unique(np.round(sorted(coords), 5), axis=0).T
    # Axis ticks at t=0 and 0.7 h. Snap to the sample period (vector simplification).
    sample = np.rint((xx-359.506)/(525.654-359.506)*350)
    vals = v0+(yy-y0)*(v1-v0)/(y1-y0)
    samples = pd.Series(vals, index=sample).groupby(level=0).mean()
    return np.interp(np.arange(351), samples.index, samples)

df = pd.DataFrame(dict(time_h=t, reference=np.where(t<.1,1.1,np.where(t<.5,1.,.8))))
for group, ids in [('local',range(107,111)),('global',range(111,115))]:
    df['b_'+group]=extract(ids,297.093,245.060,.8,1.4)
for group, ids in [('local',range(152,156)),('global',range(156,160))]:
    df['u_'+group]=extract(ids,386.207,330.689,0.,200.)
df.to_csv(root/'fonte_fig2.csv',index=False)
