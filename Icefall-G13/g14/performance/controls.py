"""Adversarial kernel parity controls. No terrain generation or evaluation."""
import argparse
import ctypes as ct
import json
from pathlib import Path
import sys
from paired import module
from replay import digest
import numpy as np
from scipy.spatial import Delaunay

d=ct.c_double


def ptr(a):
    assert a.flags.c_contiguous
    return a.ctypes.data_as(ct.c_void_p)


def check(name,stock,trial):
    if len(stock)!=len(trial):
        raise AssertionError(name)
    for j,(x,y) in enumerate(zip(stock,trial)):
        if digest(x)!=digest(y):
            raise AssertionError((name,j,np.max(np.abs(x-y)),x.shape))


def irregular(label):
    # Random mesh around a central circular gap, including an extremely
    # high-degree center. The PCG prefix is deliberately exceeded.
    rng=np.random.default_rng(label)
    side=48
    y,x=np.indices((side,side))
    xy=np.c_[x.ravel(),y.ravel()].astype(float)
    xy+=rng.uniform(-.35,.35,xy.shape)
    xy-=side/2
    xy=xy[np.hypot(*xy.T)>8.]
    az=np.arange(32)*2*np.pi/32
    xy=np.vstack([[0.,0.],np.c_[np.sin(az),np.cos(az)]*6.,xy])
    xy=np.ascontiguousarray((xy+side/2)*40.)
    n=len(xy)
    tri=np.ascontiguousarray(Delaunay(xy).simplices,'i4')
    edges=np.vstack((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]))
    src,nb=np.unique(np.vstack([edges,edges[:,::-1]]),axis=0).T.copy()
    p=np.r_[0,np.cumsum(np.bincount(src,minlength=n))].astype('i4')
    L=np.hypot(*(xy[src]-xy[nb]).T)
    assert np.max(np.diff(p))>=20 and np.min(L)>0.
    return n,xy,tri,src,p,nb,L


def run(mods,seed):
    rng=np.random.default_rng(seed*2)
    n,xy,tri,src,p,nb,L=irregular(seed)
    area=rng.uniform(800.,2400.,n)
    fw=np.full(len(nb),20.)
    x,y=xy.T
    bed=(x-900.)/150.+.8*np.sin(y/190.)+rng.normal(0,.08,n)
    sed=rng.uniform(.2,6.,n)
    ocean=(bed<0.).astype('u1')
    mesh=[]
    for mod in mods:
        m=mod.Mesh.__new__(mod.Mesh)
        m.N,m.xy,m.tri,m.p,m.nb,m.L,m.maps=n,xy,tri,p,nb,L,{}
        # Include triangle -1 and weights near partition boundaries.
        t=rng.integers(-1,len(tri),81**2,dtype='i4')
        a=rng.random(len(t)).astype('f4')
        b=((1.-a)*rng.random(len(t))).astype('f4')
        m.maps[81]=(t,a,b) if not mesh else mesh[0].maps[81]
        mesh.append(m)
    check("grid",*[tuple(m.grid(81,v) for v in (bed,sed,ocean)) for m in mesh])
    top=np.zeros(n)
    np.maximum.at(top,src,np.abs(bed[src]-bed[nb])/L)
    adj=np.zeros(n,bool)
    adj[src[ocean[nb]==1]]=True
    trial_top=np.zeros(n)
    trial_adj=np.zeros(n,bool)
    mods[1].lib.g14_adjacent(n,*map(ptr,(p,nb,ocean,trial_adj)))
    mods[1].lib.g14_maxgrade(n,*map(ptr,(p,nb,L,bed,trial_top)))
    check("edges",(top,adj),(trial_top,trial_adj))
    pots=[]
    for sea,zone in ((0.,np.ones(n,bool)),(.08,ocean==1),(0.,np.zeros(n,bool)),
                     (-30.,ocean==0),(30.,ocean==1)):
        values=[mod.shoreface(m,src,bed,sea,zone,40.) for mod,m in zip(mods,mesh)]
        check("shoreface",*[tuple([a]) for a in values])
        pots.append(values[0])
    mob=rng.uniform(10.,200.,n)
    report={"seed":seed,"nodes":n,"max_degree":int(max(np.diff(p))),"solver":[]}
    for mobility,potential,cap in ((mob,pots[0],900),(mob,np.zeros(n),1),
                                   (np.zeros(n),pots[0],900),(mob*ocean,pots[1],900)):
        sol=[]
        for mod in mods:
            b,s,book=bed.copy(),sed.copy(),np.zeros(8)
            ret=mod.lib.spread_pc(n,*map(ptr,(p,nb,L,fw,area,mobility,potential)),
                                  d(400.),cap,ptr(b),ptr(s),d(1.),ptr(book))
            sol.append((b,s,book,np.asarray(ret)))
        check("pcg",*sol)
        ret=int(sol[0][-1])
        if (cap==1 and ret!=-1) or (cap!=1 and ret<0):
            raise AssertionError(("unexpected solver outcome",cap,ret))
        report["solver"].append(ret)
    # Active mobile low point surrounded by higher immobile neighbors.
    # The pressure matrix has an active footprint but zero incident edges.
    # Sentinel negative cover exercises the stock zero-transfer clamp.
    sol=[]
    lone=np.zeros(n)
    lone[0]=200.
    for mod in mods:
        b=np.full(n,-0.)
        b[0]=-2.
        s=sed.copy()
        s[nb[0]]=-.1
        book=np.zeros(8)
        ret=mod.lib.spread_pc(n,*map(ptr,(p,nb,L,fw,area,lone,pots[2])),
                              d(400.),900,ptr(b),ptr(s),d(1.),ptr(book))
        if ret!=0 or book[0]!=1+p[1] or book[1]!=0 or s[nb[0]]!=0:
            raise AssertionError(("isolated rows",ret,book))
        sol.append((b,s,book))
    check("isolated",*sol)
    report["isolated_rows"]=int(sol[0][2][0])
    shifts=[]
    tensor=(np.full(n,.2),np.full(n,.12),np.full(n,.5))
    for mod in mods:
        b,s,book=bed.copy(),sed.copy(),np.zeros(8)
        mod.lib.drift(n,*map(ptr,(p,nb,xy,L,area)),d(40.),ptr(ocean),*map(ptr,tensor),
                      d(5e4),d(0.),d(1.5),d(150.),d(.1),ct.c_uint64(seed),ptr(b),ptr(s),ptr(book))
        shifts.append((b,s,book))
    check("drift",*shifts)
    report["moved_m3"]=shifts[0][2][0]
    report["shoreline_crossings"]=int(np.count_nonzero((shifts[0][0]>=0.)!=(bed>=0.)))
    if not report["moved_m3"] or not report["shoreline_crossings"]:
        raise AssertionError(("inactive control",seed))
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stock",type=Path)
    p.add_argument("test",type=Path)
    a=p.parse_args()
    sys.path.insert(0,str(a.stock.resolve()/"engine"))
    mods=[module(path.resolve(),tag) for tag,path in (("stock",a.stock),("trial",a.test))]
    print(json.dumps([run(mods,s) for s in (111,222,333,444,555)],indent=2))
