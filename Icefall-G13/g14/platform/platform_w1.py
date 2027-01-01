"""W1 • open normal incidence and planar test battery on the original kernels."""
import argparse, ctypes as ct, json
from pathlib import Path
import numpy as np

RATE=(.005,.015,.05,.15)
PITCH=(20,40,60,120)
T=25000.
WET=.6
STORM=5.
TIDE=1.5
def cap(h):
    return min(1.,(.6*(h+TIDE)/STORM)**2)

F=ct.c_double
def ptr(a):return a.ctypes.data_as(ct.c_void_p)


class Kernel:
    def __init__(self,so):
        self.lib=ct.CDLL(str(so.resolve()))
        self.lib.coast13.restype=F
        self.lib.fetch.restype=None
        self.zero=np.zeros(1)
        self.one=np.ones(1)

    def normal(self,spacing,h):
        # A single ray sees an open outer boundary. Exactly one cell
        # requires a solve. The other entries crossed along it are wet=2.
        n=len(h)
        depth=np.full((n,n),50.)
        depth[0]=h
        wet=np.full((n,n),2,'u1')
        wet[0,0]=1
        out=np.zeros((n,n))
        self.lib.fetch(n,F(spacing),ptr(wet),1,ptr(self.one),ptr(self.zero),
                       F(9000.),ptr(depth),ptr(out),None,None,None)
        return float(out[0,0])

    def transect(self,dx,rate,parts,lower=True):
        # One metre along strike. Initial water at x < 0 has no platform.
        # Track fractional progress from the stored notch, not the profile alone.
        n=int(np.ceil(T*rate/dx))+4
        V=np.arange(n,dtype='i')
        p=2*V.copy()
        p[1:]-=1
        p=np.r_[p,np.int32(2*(n-1))].astype('i')
        nb=np.c_[V[1:],V[:-1]].ravel()
        A=np.full(n,float(dx))
        L=np.full(len(nb),float(dx))
        ocean=np.zeros(n,'u1');ocean[0]=1
        z=np.full(n,25.);z[0]=-50.
        sed=np.zeros(n)
        rate_field=np.full(n,rate)
        expo=np.ones(n)
        notch,load,wear=np.zeros((3,n))
        dt=T/parts
        cut=0.;put_back=0.;max_error=0.
        e_min=1.
        start=z.copy()
        for _ in range(parts):
            toe=int(ocean.sum())
            assert np.all(ocean[:toe]) and not np.any(ocean[toe:])
            h=np.r_[-z[:toe][::-1],50.,50.]
            # For non-toe wet cells, solve each ray by a suffix minimum.
            # This affects only the vertical erosion term.
            capmin=1.
            for k in range(toe):
                if k>=2:capmin=min(capmin,cap(-z[k-2]))
                expo[k]=capmin
            direct=self.normal(dx,h)
            assert abs(expo[toe-1]-direct)<1.e-12
            e_min=min(e_min,direct)
            adv=self.lib.coast13(n,ptr(p),ptr(nb),ptr(L),ptr(A),ptr(ocean),ptr(expo),ptr(rate_field),
                                  F(0.),F(dt),ptr(notch),ptr(z),ptr(sed),ptr(load),ptr(wear))
            cut+=adv
            # A separate diagnostic with vertical wear immediately returned to
            # exactly its source. Keep that artificial fixture out of island code.
            if not lower:
                idx=(ocean>0)&(V>0)
                dv=np.dot(A[idx],-WET-z[idx])
                put_back+=float(dv)
                z[idx]=-WET
            lost=float(np.dot(A,start-z))
            max_error=max(max_error,abs(cut-load.sum())/max(cut,1.),
                          abs(cut-lost-put_back)/max(cut,1.),
                          abs(cut-np.dot(A,wear))/max(cut,1.))
        idx=int(ocean.sum())
        assert 0<=notch[idx]<=1.0000000001 and max_error<1.e-10
        return dict(dx=dx,rate=rate,updates=parts,lower=lower,cliff_m=(idx-1)*dx,
                    notch_m=float(dx*notch[idx]),advance_m=float(dx*(idx-1+notch[idx])),
                    incident_min=float(e_min),volume_m3=cut,cliff_m3=(idx-1)*dx*25.6,
                    returned_m3=put_back,relative_error=float(max_error))


def ray_set(kernel):
    rows=[]
    for dx in (240,120,60,30,15,5):
        for h in (.6,2.,4.,8.):
            for length in (0,20,40,60,120,240,360,480,600,720,960):
                for phase in (.125,.375,.625,.875):
                    distances=(np.arange(4+int(960/dx))+phase)*dx
                    z=np.where(distances<length,h,50.)
                    value=kernel.normal(dx,z)
                    # Analytic first sample contributing to depth limitation.
                    expected=cap(h) if (2+phase)*dx<length else 1.
                    assert abs(value-expected)<1.e-12
                    rows.append(dict(dx=dx,depth=h,width=length,phase=phase,incident=value,
                                     depth_cap=cap(h) if length else 1.))
    return rows


def exact(dx,rate):
    # First crossing exposes a shallow platform. If the platform persists,
    # every subsequent crossing sees its cap. The first face costs dx/rate.
    horizon=T*rate
    progress=min(dx,horizon)+max(horizon-dx,0.)*cap(WET)
    continuum=horizon*cap(WET)
    assert 0<=progress-continuum<=dx+1.e-9
    return dict(dx=dx,rate=rate,first_face_m=progress,continuum_m=continuum)


def field(path):
    # A virtual next instant with frozen post-stage cover and saved hydraulic
    # fields. No trajectory interpretation and no alteration of the archive.
    with np.load(path) as d:
        z=d['f_bed'];wet=d['l_ocean']==1;sed=d['f_sed']
        k=d['l_K'];sea=float(d['led'][-1,1])
        expo=d['expo'].astype(float)
        p,j,L=d['p'],d['nb'],d['L']
        i=np.repeat(np.arange(len(z),dtype='i'),np.diff(p))
        mask=wet[j]&~wet[i]&(z[i]>sea-.6)
        u,v=i[mask],j[mask]
        best=np.zeros(len(z))
        np.maximum.at(best,u,expo[v]/L[mask])
        ix=np.flatnonzero(best>0)
        h=np.maximum(1.,z[ix]-sea)
        cover=np.clip(sed[ix]/np.maximum(1.,z[ix]-sea+1.),0.,1.)
        rock=.015*np.minimum(k[ix],9.)**1.6
        er=(1-cover)*rock+.25*cover
        height=np.minimum(1.,25./h+.25)
        q=best[ix]*er*height
        # Recover the actual winner even with repeated equal-speed edges.
        tie=expo[v]/L[mask]==best[u]
        first=np.full(len(z),len(v),dtype='i')
        np.minimum.at(first,u[tie],np.flatnonzero(tie))
        dist=L[mask][first[ix]]
        def stats(x):
            return np.percentile(x,[0,10,50,90,100]).tolist() if len(x) else []
        rows={}
        for name,use in [('all',h>0),('bare_high',(cover<.05)&(h>=10)),('covered',cover>.95)]:
            rows[name]=dict(count=int(use.sum()),opening_speed_mm_yr=stats(q[use]*dist[use]*1000),
                            rock_if_unshielded_mm_yr=stats(rock[use]*1000),
                            exposure=stats(best[ix][use]*dist[use]),edge_m=stats(dist[use]),
                            height_m=stats(h[use]),edges_25000yr=stats(q[use]*25000))
        return dict(sea=sea,wet=int(wet.sum()),candidate_nodes=int(len(np.unique(u))),groups=rows)


def main(so,source,other,out):
    out.mkdir(exist_ok=True,parents=True)
    model=Kernel(so)
    def save(name,rows):
        (out/(name+'.json')).write_text(json.dumps(rows,allow_nan=False,separators=(',',':'))+'\n')
        print(name,len(rows),flush=True)
    save('rays',ray_set(model))
    save('limit',[exact(dx,r) for dx in PITCH for r in RATE])
    for lower in (False,True):
        rows=[model.transect(dx,r,2**j,lower) for dx in PITCH for r in RATE for j in range(9)]
        save('lower' if lower else 'fixed',rows)
    data={}
    for label,path in (('G13',source),('F1',other)):
        for seed in (281115,321492):
            data[f'{label}-{seed}']=field(path/str(seed)/'stage6.npz')
    save('fields',data)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('so','source','other','out'):p.add_argument(k,type=Path)
    main(**vars(p.parse_args()))
