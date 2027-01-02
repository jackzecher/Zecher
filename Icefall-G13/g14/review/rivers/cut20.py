"""Cut the 54 squares that cover the island out of a saved state with 20 m points, so that it can be counted like the finer runs.  cut20.py STAGE6.npz OUTFOLDER [TILES.json]   (the squares of tiles.py; without it those of the first island)"""
import sys,json,os,numpy as np
from pathlib import Path
W=Path(os.environ['COAST_WORK'])/'riv';a=np.load(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);xy,T=a['xy'],a['tri'];F={'f_bed':a['f_bed'],'f_sed':a['f_sed'],'ocean':a['l_ocean'],'w':a['l_w'],'Q':a['l_Q'],'mode':a['l_mode'],'area':a['area']};rec=a['l_rec'];n=0
for j,B in enumerate([q['boxes'] for q in json.load(open(sys.argv[3]))] if len(sys.argv)>3 else [(lambda q:q['boxes'] if isinstance(q,dict) else q)(json.load(open(W/f'tiles-{j}.json'))) for j in range(8)]):
    for i,b in enumerate(B):
        k=np.flatnonzero((xy[:,0]>b[0]-60)&(xy[:,0]<b[2]+60)&(xy[:,1]>b[1]-60)&(xy[:,1]<b[3]+60));new=np.full(len(xy),-1);new[k]=np.arange(len(k));t=new[T[(new[T]>=0).all(1)]];r=new[rec[k]];np.savez(out/f'sq-{j}-{i:02d}.npz',xy=xy[k],tri=t.astype('i4'),box=np.array(b,float),rec=r,**{q:v[k] for q,v in F.items()});n+=1
print(n,'squares')
