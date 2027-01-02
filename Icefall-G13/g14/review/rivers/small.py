"""What cuts and what fills small streams: height change by process at stream points less that of the ground 12 to 30 m away, by steepness and catchment.  small.py RUN ..."""
import sys,os,numpy as np
from scipy.spatial import cKDTree
S=os.environ['COAST_WORK']+'/riv/runs/'
for r in sys.argv[1:]:
    z=np.load(S+r+'/square.npz');w=np.load(S+r+'/who.npz');xy,bed,sed,Q,b,A,mode=z['xy'],z['f_bed'],z['f_sed'],z['Q'],z['box'],z['area'],z['mode'];T=cKDTree(xy);ins=(xy[:,0]>b[0]+60)&(xy[:,0]<b[2]-60)&(xy[:,1]>b[1]+60)&(xy[:,1]<b[3]-60)
    ca=Q/4.93/1e4                                                    # hectares
    st=np.flatnonzero(ins&(ca>.25)&(ca<64)&(mode==0)&(z['ocean']==0));rng=np.random.default_rng(1);print('==',r,'| small stream points',len(st))
    nb=T.query_ball_point(xy[st],30.);ring=[np.array([j for j in n if (xy[j,0]-xy[i,0])**2+(xy[j,1]-xy[i,1])**2>144]) for i,n in zip(st,nb)]
    def grade(i,n):
        d=xy[n]-xy[i];M=np.c_[d,np.ones(len(n))];g=np.linalg.lstsq(M,bed[n],rcond=None)[0];return np.hypot(g[0],g[1])
    gr=np.array([grade(i,np.array(n)) for i,n in zip(st,nb)]);keys=[k for k in w.files if k!='xy'];qi={tuple(np.round(p,2)):j for j,p in enumerate(w['xy'])}
    W=w['xy'];assert np.abs(W-xy).max()<.01
    cutn=np.array([np.mean(bed[g])-bed[i] for i,g in zip(st,ring)])
    for lo,hi in((.1,.27),(.27,.58),(.58,9)):
        for a,c in((.25,1),(1,4),(4,16),(16,64)):
            m=(gr>=lo)&(gr<hi)&(ca[st]>=a)&(ca[st]<c);n=np.flatnonzero(m)
            if len(n)<12:continue
            v={k:float(np.mean([w[k][st[j]]-w[k][ring[j]].mean() for j in n])) for k in keys};v={k:round(x,2) for k,x in sorted(v.items(),key=lambda q:q[1]) if abs(x)>=.03};bd={k:round(float(np.mean([w[k][ring[j]].mean() for j in n])),2) for k in keys};bd={k:x for k,x in sorted(bd.items(),key=lambda q:q[1]) if abs(x)>=.1}
            print('%2.0f-%2.0f deg, %5.2f-%2g ha: %4d points | stands %.2f m below its surroundings (loose %.1f m, around %.1f) |'%(np.degrees(np.arctan(lo)),min(90,np.degrees(np.arctan(hi))),a,c,len(n),cutn[n].mean(),sed[st[n]].mean(),np.mean([sed[ring[j]].mean() for j in n])),v,'| around:',bd)
