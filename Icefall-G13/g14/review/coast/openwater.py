"""Where sediment goes when its landing place is no longer open water.

In one step the engine first marks which points are sea, then slides and streams may bury some of them, then waves cut and the sediment is handed to those points. If such a point now stands above the tide, the engine leaves the whole load on that one point.
Here the load goes on to the nearest point of open water, measured along the links, if there is one within the given distance. Loads in cut-off lagoons stay there, or, with still=True, fill the lagoon up to the tide first and go on from there. Volume is kept. No place is singled out."""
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
@njit(cache=True)
def onward(p,nb,L,src,V,open_,room,far):
    """Each load moves outward along the links, nearest points first. Still water takes what fits below the tide, the first open water takes the rest. Returns what every point receives, what could not move, and how far each load went."""
    N=len(p)-1;best=np.full(N,np.inf);stamp=np.full(N,-1,np.int64);got=np.zeros(N);rest=V.copy();dist=np.zeros(len(src))
    for s in range(len(src)):
        h=[(0.,np.int64(src[s]))];best[src[s]]=0.;stamp[src[s]]=s
        while h:
            d,i=heapq.heappop(h)
            if d>best[i] or stamp[i]!=s:continue
            if open_[i]:got[i]+=rest[s];rest[s]=0.;dist[s]=d;break
            t=min(rest[s],room[i]-got[i])
            if t>0.:got[i]+=t;rest[s]-=t;dist[s]=d
            if rest[s]<=0.:break
            for k in range(p[i],p[i+1]):
                j=np.int64(nb[k]);e=d+L[k]
                if e<=far and (stamp[j]!=s or e<best[j]):stamp[j]=s;best[j]=e;heapq.heappush(h,(e,j))
    return got,rest,dist
def carried(coastal,trial,far,still=False):
    array,ct=trial.array,coastal.ct
    class Open(coastal.Observer):
        def plume(self,*a):
            n=a[0];m=self.mesh;ocean=array(a[7],n,ct.c_uint8);ice=array(a[9],n);load=array(a[13],n);sea=a[15].value;b=array(a[16],n);before=load.sum()
            sea_=coastal.sea_component(m.p,m.nb,b,ice,m.rim,ocean,sea+.5);dry=(load>0)&~sea_&(b>=sea+.5);src=np.flatnonzero(dry);book=dict(dry_m3=float(load[dry].sum()),dry_points=len(src),lagoon_m3=float(load[(load>0)&~sea_&~dry].sum()),carried_m3=0.,farthest_m=0.)
            if still:   # cut-off water takes what fits below the tide, the rest goes on; loads under ice that stands on the ground stay
                deep=np.maximum(sea+.5-b,0.);held=(deep>0)&(ice>=1.12*deep);src=np.flatnonzero((load>0)&~sea_&~held)
                if len(src):
                    V=load[src].copy();got,rest,dist=onward(m.p,m.nb,m.L,src,V,sea_,np.where(sea_|held,0.,deep*m.area),float(far));load[src]=rest;load+=got
                    book.update(carried_m3=float(got[sea_].sum()),still_m3=float(got[~sea_].sum()),left_m3=float(rest.sum()),farthest_m=float(dist.max()),mean_m=float((dist*V).sum()/max(V.sum(),1e-9)))
            elif len(src):
                to,dist=nearest(m.p,m.nb,m.L,src,sea_,float(far));k=to>=0;V=load[src[k]].copy();load[src[k]]=0.;np.add.at(load,to[k],V);book.update(carried_m3=float(V.sum()),farthest_m=float(dist[k].max()) if k.any() else 0.,mean_m=float((dist[k]*V).sum()/max(V.sum(),1e-9)))
            assert abs(load.sum()-before)<=1e-9*max(before,1.);r=super().plume(*a);self.row['carried']=book;return r
    return Open
