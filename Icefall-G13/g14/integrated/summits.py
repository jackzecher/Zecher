"""Inventory 4. Upper level sets of the fixed native triangulation."""
import argparse,json
from pathlib import Path
import numpy as np
from numba import njit
from audit import SEEDS,write,digest
from spatial import connected
from gauge import load

@njit(cache=True)
def root(i,parent):
    while i!=parent[i]:
        parent[i]=parent[parent[i]]
        i=parent[i]
    return i

@njit(cache=True)
def sweep(z,p,nb,order):
    # A losing component's summit keeps the exact joining vertex (col).
    # When heights tie, keep the lesser vertex number. Co-level ties
    # inside a plateau have zero persistence.
    parent=np.full(len(z),-1,np.int32)
    col=parent.copy()
    line=parent.copy()
    for i in order:
        parent[i]=i
        a=i
        for k in range(p[i],p[i+1]):
            v=nb[k]
            if parent[v]<0:continue
            b=root(v,parent)
            if a==b:continue
            if z[a]<z[b] or (z[a]==z[b] and b<a):
                a,b=b,a
            parent[b]=a
            col[b]=i
            line[b]=a
    return col,line

def profile(z,p,nb,land):
    i=np.flatnonzero(land)
    if not len(i) or not np.isfinite(z[i]).all():raise ValueError('missing elevation')
    order=i[np.argsort(-z[i],kind='stable')]
    col,higher=sweep(z,p,nb,order)
    if not np.array_equal(order[col[order]<0],order[:1]):raise ValueError('disconnected')
    level=np.where(col<0,0.,np.maximum(z[col],0.))
    return col,higher,np.where(land,np.maximum(z-level,0.),0.)

@njit(cache=True)
def reaches(z,p,nb,land,source,limit,inclusive):
    # Independent flood to any older summit. Do not reuse any union or tree.
    seen=np.zeros(len(z),np.uint8)
    bag=np.empty(len(z),np.int32)
    seen[source]=1
    bag[0]=source
    end=1
    while end:
        end-=1
        i=bag[end]
        if z[i]>z[source] or (z[i]==z[source] and i<source):return True
        for k in range(p[i],p[i+1]):
            j=nb[k]
            if seen[j] or not land[j] or z[j]<limit:continue
            if not inclusive and z[j]==limit:continue
            seen[j]=1
            bag[end]=j
            end+=1
    return False

def measure(h,d,cut=150.,spread=50.):
    peaks=np.sort(np.asarray(h)[np.asarray(d)>=cut])
    extent=None if not len(peaks) else float(peaks[-1]-peaks[0])
    return dict(n=len(peaks),multiple=len(peaks)>=2,range_m=extent,
                different=len(peaks)>=2 and extent>=spread,heights_m=peaks[::-1].tolist())

def report(h,d):
    return dict(central=measure(h,d),less_permissive=measure(h,d,160.,70.),
                more_permissive=measure(h,d,140.,30.))

def run(w,s,out):
    path=w/'primary'/str(s)/'stage6.npz'
    identity=digest(path)
    if json.loads(path.with_suffix('.json').read_text())['files'][path.name]!=identity:raise ValueError('archive')
    b=load(path,keys='area xy l_ocean p nb f_bed'.split())
    label,sz=connected(b.l_ocean==0,b.p,b.nb,b.area)
    main=label==np.argmax(sz)
    area=sz.max()*1.e-6
    z=b.f_bed
    col,line,drop=profile(z,b.p,b.nb,main)
    sites=[]
    ids=np.flatnonzero(drop>=140.)
    for i in ids[np.argsort(-z[ids],kind='stable')]:
        j=col[i]
        if j>=0:
            for closed in [False,True]:
                if reaches(z,b.p,b.nb,main,i,z[j],closed)!=closed:raise ArithmeticError(('col',i))
        elif i!=np.argmax(np.where(main,z,-np.inf)):raise ArithmeticError('principal summit')
        sites.append(dict(id=i,xy_m=b.xy[i],height_m=z[i],drop_m=drop[i],
            col=None if j<0 else dict(id=j,height_m=z[j],xy_m=b.xy[j],joined_to=line[i])))
    high=z[main].max()
    results=report(z[ids],drop[ids])
    print(s,area,high,[(k,v['n'],v['range_m'],v['different']) for k,v in results.items()],flush=True)
    write(out,dict(seed=s,terrain=identity,code=digest(Path(__file__)),
        area_km2=area,area_band=50.<=area<=300.,other_nonmarine_km2=(sz.sum()-sz.max())*1.e-6,
        other_pieces=len(sz)-1,exposed=high>=150.,max_m=high,results=results,at_least_140m=sites))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
