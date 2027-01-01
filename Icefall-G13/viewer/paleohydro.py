"""Standing-water spill depths on the stored 80 m grid from the same flood algorithm.
The historical pond archive compares pre-erosion head against post-erosion terrain.
Reconstruct on the final bed of each epoch instead. Never infer modern discharge here.
"""
import numpy as np, sys
from pathlib import Path
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from form import lib,v,d
@lru_cache(maxsize=1)
def topology(n):
    y,x=np.indices((n,n))
    i=np.arange(n*n,dtype=np.int32).reshape(n,n)
    nei=[];dl=[]
    for b in [-1,0,1]:
        for a in [-1,0,1]:
            if a==b==0: continue
            ok=(x+a>=0)&(x+a<n)&(y+b>=0)&(y+b<n)
            nei.append(np.where(ok,i+a+n*b,-1).ravel())
            dl.append(80*np.hypot(a,b))
    m=np.array(nei).T.copy();ok=m>=0
    return np.r_[0,ok.sum(1).cumsum()].astype('i4'),m[ok].astype('i4'),np.broadcast_to(dl,m.shape)[ok].copy(),(x==0)|(y==0)|(x==n-1)|(y==n-1)
def spill(b,h,sea):
    p,nb,length,edge=topology(len(b))
    rim=(edge&(b<sea)&(h<1.12*(sea-b))).astype('u1')
    if not rim.any():raise ValueError('No open marine edge for historical flood')
    top=np.ascontiguousarray(b,dtype='f8');ice=np.ascontiguousarray(h,dtype='f8')
    n=b.size;oc=np.empty_like(rim);w=np.empty_like(top)
    rec=np.empty(n,'i4');order=np.empty(n,'i4');dist=np.empty(n,'f8')
    assert n==lib.route(n,v(p),v(nb),v(length),v(top),v(ice),v(rim),d(sea),v(oc),v(w),v(rec),v(dist),v(order))
    return np.where(oc,0.,np.maximum(0,w-top-ice))
