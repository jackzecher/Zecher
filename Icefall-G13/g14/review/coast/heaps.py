"""Heaps left by sediment that could not reach the sea.  heaps.py RUN...  (writes heaps.json in each run's folder)
From the observer's own record: the largest load left on one point anywhere on the island, and the loads over 50,000 m3 left on one point inside the square. From the saved square: the places on today's land where more than 8 m of loose ground arrived in the last 2,000 years (everything within 70 m of the thickest point counts as one place)."""
import sys,json,numpy as np,where
from scipy.spatial import cKDTree
def heaps(n):
    d=where.WORK/f'runs/{n}';L=[json.loads(x) for x in open(d/'steps.jsonl')];z=np.load(d/'square.npz');B=z['box'];x=z['xy']-B[:2];t=z['times'];a=int(np.flatnonzero(t==-2000)[0]);A=z['area'];g=z['f_sed']-z[f'h{a}_sed'];side=B[2]-B[0]
    b=[r for r in L if 'volume_m3' in r['orphan']];top=max(b,key=lambda r:r['orphan']['volume_m3']);o=top['orphan']
    big=[[round(r['time']),round(r['orphan']['volume_m3']),round(r['orphan']['river_at_i_m3']),round(r['orphan']['settled_m']-r['orphan']['stage0_m'],1)] for r in b if r['orphan']['volume_m3']>5e4 and all(0<=p-q<side for p,q in zip(r['delivery']['rise']['xy_m'],B[:2]))]
    k=np.flatnonzero((g>8)&(z['f_bed']>1)&(x>0).all(1)&(x<side).all(1));left=set(k.tolist());T=cKDTree(x[k]) if len(k) else None;H=[]
    while left:
        i=max(left,key=lambda q:g[q]);near=[int(k[q]) for q in T.query_ball_point(x[i],70)];left-=set(near);H.append([round(float((g*A)[near].sum())),round(float(g[i]),1),[int(v) for v in x[i].round()]])
    return dict(largest=dict(m3=round(o['volume_m3']),year=round(top['time']),above_tide_m=round(o['freeboard_m'],1),heap_m=round(o['settled_m']-o['stage0_m'],1)),square=big,fresh=sorted(H,reverse=True))
if __name__=='__main__':
    for n in sys.argv[1:]:
        h=heaps(n);(where.WORK/f'runs/{n}/heaps.json').write_text(json.dumps(h));print(n,'| largest single load on the island',h['largest'],'| in the square',len(h['square']),'over 50,000 m3 (year, m3, of it river, m high), last',h['square'][-1:],'| fresh heaps',len(h['fresh']),'largest (m3, m, place)',h['fresh'][:1])
