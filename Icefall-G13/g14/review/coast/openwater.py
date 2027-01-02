"""Where sediment goes when its landing place is no longer open water.

In one step the engine first marks which points are sea, then slides and streams may bury some of them, then waves cut and the sediment is handed to those points. If such a point now stands above the tide, the engine leaves the whole load on that one point.
Here the load goes on to the nearest point of open water, measured along the links, if there is one within the given distance. Loads in cut-off lagoons stay there. Volume is kept. No place is singled out."""
import heapq,numpy as np
from numba import njit
@njit(cache=True)
def nearest(p,nb,L,src,good,far):
    """For each source the nearest good point along the links, or -1."""
    N=len(p)-1;best=np.full(N,np.inf);stamp=np.full(N,-1,np.int64);to=np.full(len(src),-1,np.int64);dist=np.full(len(src),np.inf)
    for s in range(len(src)):
        h=[(0.,np.int64(src[s]))];best[src[s]]=0.;stamp[src[s]]=s
        while h:
            d,i=heapq.heappop(h)
            if d>best[i] or stamp[i]!=s:continue
            if good[i]:to[s]=i;dist[s]=d;break
            for k in range(p[i],p[i+1]):
                j=np.int64(nb[k]);e=d+L[k]
                if e<=far and (stamp[j]!=s or e<best[j]):stamp[j]=s;best[j]=e;heapq.heappush(h,(e,j))
    return to,dist
def carried(coastal,trial,far):
    array,ct=trial.array,coastal.ct
    class Open(coastal.Observer):
        def plume(self,*a):
            n=a[0];m=self.mesh;ocean=array(a[7],n,ct.c_uint8);ice=array(a[9],n);load=array(a[13],n);sea=a[15].value;b=array(a[16],n);before=load.sum()
            sea_=coastal.sea_component(m.p,m.nb,b,ice,m.rim,ocean,sea+.5);dry=(load>0)&~sea_&(b>=sea+.5);src=np.flatnonzero(dry);book=dict(dry_m3=float(load[dry].sum()),dry_points=len(src),lagoon_m3=float(load[(load>0)&~sea_&~dry].sum()),carried_m3=0.,farthest_m=0.)
            if len(src):
                to,dist=nearest(m.p,m.nb,m.L,src,sea_,float(far));k=to>=0;V=load[src[k]].copy();load[src[k]]=0.;np.add.at(load,to[k],V);book.update(carried_m3=float(V.sum()),farthest_m=float(dist[k].max()) if k.any() else 0.,mean_m=float((dist[k]*V).sum()/max(V.sum(),1e-9)))
            assert abs(load.sum()-before)<=1e-9*max(before,1.);r=super().plume(*a);self.row['carried']=book;return r
    return Open
