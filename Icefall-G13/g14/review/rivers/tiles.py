"""Cover the whole island with 1.92 km squares and share them out over a few runs.  tiles.py RUNS OUT [STATE.npz]
The grid starts where the most land falls in the fewest squares; nothing else about the ground is looked at. Squares in one run lie as far apart as they can, so that the coarse ground between them is real coarse ground."""
import sys,json,os,numpy as np
S=os.environ['COAST_WORK']+'/gpt/Icefall-G13/runs/g14-integrated/contact/primary/281115/';n,out=int(sys.argv[1]),sys.argv[2];L=1920.
z=np.load(sys.argv[3] if len(sys.argv)>3 else S+'stage6.npz');xy,A,bed=z['xy'],z['area'],z['f_bed'];land=bed>0
best=None
for ox in range(0,1920,240):
    for oy in range(0,1920,240):
        k=((xy[:,0]-ox)//L).astype(int)*100+((xy[:,1]-oy)//L).astype(int);a=np.bincount(k[land]-k.min(),A[land]);m=int((a>=.02*L*L).sum());lost=a[a<.02*L*L].sum()
        if best is None or (m,lost)<best[:2]:best=(m,lost,ox,oy)
m,lost,ox,oy=best;k=((xy[:,0]-ox)//L).astype(int)*100+((xy[:,1]-oy)//L).astype(int);a=np.bincount(k[land],A[land]);T=np.flatnonzero(a>=.02*L*L);B=[[ox+t//100*L,oy+t%100*L,ox+(t//100+1)*L,oy+(t%100+1)*L] for t in T];sh=a[T]/L/L
print('%d squares hold %.1f of %.1f km2 of land; %d are all land, %d at least half'%(m,a[T].sum()/1e6,A[land].sum()/1e6,(sh>.999).sum(),(sh>=.5).sum()))
g=[[] for _ in range(n)];C=np.array([[(b[0]+b[2])/2,(b[1]+b[3])/2] for b in B]);per=-(-len(B)//n)
for i in np.lexsort((C[:,1],C[:,0])):            # each square goes to the run whose nearest square is farthest away
    o=[(min([np.hypot(*(C[i]-C[j])) for j in q],default=1e9),-len(q),-r) for r,q in enumerate(g) if len(q)<per];g[-max(o)[2]].append(int(i))
json.dump([dict(boxes=[B[i] for i in q],land=[float(sh[i]) for i in q]) for q in g],open(out,'w'));print('squares per run:',[len(q) for q in g],'| land per run, km2:',[round(float(sh[q].sum()*3.6864),1) for q in g],'| nearest two centres, km:',[round(min(np.hypot(*(C[i]-C[j])) for i in q for j in q if i<j)/1e3,2) for q in g])
