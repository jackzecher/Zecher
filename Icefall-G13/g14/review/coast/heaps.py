"""Heaps left by sediment that could not reach the sea.  heaps.py RUN...
Per run: single loads over 50,000 m3 that were left inside the square, from the observer's own record, and the largest places where more than 8 m of loose ground arrived in the last 2,000 years on today's land."""
import sys,json,numpy as np,where
from scipy.spatial import cKDTree
for n in sys.argv[1:]:
    d=where.WORK/f'runs/{n}';L=[json.loads(x) for x in open(d/'steps.jsonl')];z=np.load(d/'square.npz');B=z['box'];x=z['xy']-B[:2];t=z['times'];a=int(np.flatnonzero(t==-2000)[0]);A=z['area'];g=z['f_sed']-z[f'h{a}_sed'];side=B[2]-B[0]
    big=[(round(r['time']),round(r['orphan']['volume_m3']),round(r['orphan']['river_at_i_m3']),round(r['delivery']['rise']['change_m'],1)) for r in L if r['orphan'].get('volume_m3',0)>5e4 and all(0<=p-q<side for p,q in zip(r['delivery']['rise']['xy_m'],B[:2]))]
    k=np.flatnonzero((g>8)&(z['f_bed']>1)&(x>0).all(1)&(x<side).all(1));left=set(k.tolist());T=cKDTree(x[k]) if len(k) else None;H=[]
    while left:
        i=max(left,key=lambda q:g[q]);near=[int(k[q]) for q in T.query_ball_point(x[i],70)];left-=set(near);H.append((round(float((g*A)[near].sum())),round(float(g[i]),1),[int(v) for v in x[i].round()]))
    print(f'{n}: {len(big)} single loads over 50,000 m3 (year, m3, of it river, rise in m), last three {big[-3:]} | fresh heaps over 8 m: {len(H)}, largest (m3, m, place) {sorted(H,reverse=True)[:2]}')
