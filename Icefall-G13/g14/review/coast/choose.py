"""Choose the stretch of coast by a rule written before any finer run: a 1.92 km square that is open to the waves, half land and half sea, with cliffs, some sand and a stream, drawn at random from all that qualify."""
import sys,json
import numpy as np
z=np.load(sys.argv[1]);xy,bed,sed,A=z['xy'],z['f_bed'],z['f_sed'],z['area'];oc=z['l_ocean'].astype(bool);Q=z['l_Q']/3.156e7;rec=z['l_rec'];p,nb,L=z['p'],z['nb'],z['L'];ex=z['expo'];N=len(xy);SUB=240/13;SIDE=104*SUB
i=np.repeat(np.arange(N),np.diff(p));e=oc[nb]&~oc[i];shore=np.zeros(N,bool);shore[i[e]]=True;px=np.zeros(N);np.maximum.at(px,i[e],ex[nb[e]])
from scipy.spatial import cKDTree
k=np.flatnonzero(shore);land=np.flatnonzero(~oc);T=cKDTree(xy[land]);rise=np.array([bed[land[q]].max() for q in T.query_ball_point(xy[k],45.)]);mid=np.median(px[k])
mouth=np.flatnonzero(~oc&oc[rec]&(Q>=.03))
rows=[];c=np.arange(3,157)*13*SUB+0.
for y0 in np.arange(0,38400-SIDE,240.):
    for x0 in np.arange(0,38400-SIDE,240.):
        b=(x0,y0,x0+SIDE,y0+SIDE);s=(xy[k,0]>=b[0])&(xy[k,0]<b[2])&(xy[k,1]>=b[1])&(xy[k,1]<b[3]);n=s.sum()
        if n<60:continue
        w=(xy[:,0]>=b[0])&(xy[:,0]<b[2])&(xy[:,1]>=b[1])&(xy[:,1]<b[3]);f=(A*~oc)[w].sum()/A[w].sum()
        if not .35<=f<=.65:continue
        m=(xy[mouth,0]>=b[0]+200)&(xy[mouth,0]<b[2]-200)&(xy[mouth,1]>=b[1]+200)&(xy[mouth,1]<b[3]-200)
        rows.append(dict(box=b,land=f,shore_points=int(n),cliff=float((rise[s]>=10).mean()),sand=float((sed[k[s]]>.5).mean()),open=float(np.median(px[k[s]])),streams=int(m.sum()),largest=float(Q[mouth[m]].max()) if m.any() else 0.,top=float(bed[w].max()),deep=float(bed[w].min())))
ok=[r for r in rows if r['cliff']>=.3 and r['sand']>=.1 and r['open']>=mid and r['streams']>=1]
print('coast squares looked at',len(rows),'| qualify',len(ok),'| island median openness to waves %.2f'%mid)
for n in('cliff','sand','open','land','streams','largest','top'):print('  %-8s all: %.2f  qualifying: %.2f (middle values)'%(n,np.median([r[n] for r in rows]),np.median([r[n] for r in ok])))
r=ok[int(np.random.default_rng(20270102).integers(len(ok)))];print('drawn',json.dumps(r));json.dump(dict(drawn=r,looked_at=len(rows),qualify=len(ok),median_open=float(mid),rule='land 35-65%, 30%+ of shore rising 10 m within 45 m, 10%+ of shore with over 0.5 m of sand, at least median wave exposure, a 30 L/s stream mouth 200 m inside',seed=20270102),open(sys.argv[2],'w'),indent=1)
