"""Do my versions of the rules equal the originals when no point is finer, and do they keep the same distances, areas and volumes when some are?"""
import sys,time
from pathlib import Path
import numpy as np
X=Path(sys.argv[1]).resolve();sys.path.insert(0,str(X/'build/engine'))
import form,fine_mesh as fm
from form import lib,v,d;import ctypes as ct
z=np.load(sys.argv[2]);N=len(z['xy']);r=np.random.default_rng(5)
p,nb,L,fw,A,xy=(z[k] for k in('p','nb','L','fw','area','xy'));one=np.ones(N,'i4')
bed,sed=z['f_bed'],np.maximum(z['f_sed'],0);oc,mode,rec,ln,Q=z['l_ocean'],z['l_mode'],z['l_rec'],z['l_len'],z['l_Q'];od=z['l_ord'];veg=np.full(N,.6)
skip=(bed<-1).astype('u1');prod=np.full(N,3e-4);Dc=np.full(N,.02)
def both(name,f,g):
    a,b=f(),g();m=max(np.abs(x-y).max() for x,y in zip(a,b));ch=np.abs(a[0]-bed).max();print('%-10s same rule, no finer points: largest difference %.1e m (it moves ground by up to %.3g m)%s'%(name,m,ch,'  IDENTICAL' if all(np.array_equal(x,y) for x,y in zip(a,b)) else ''));assert m<1e-9
def creep(mix,sub=3):
    b,s=bed.copy(),sed.copy();base=(N,v(p),v(nb),v(L),v(fw),v(A),v(skip),v(prod),v(Dc),d(.95),d(250.),sub)
    (lib.creep_mix(*base,7,v(one),v(b),v(s)) if mix else lib.creep(*base,v(b),v(s)));return b,s
both('creep',lambda:creep(0),lambda:creep(1))
Kr=np.full(N,1e-6);Ks=np.full(N,2.4e-5)
def lat(mix):
    b,s,vol,acc=bed.copy(),sed.copy(),np.zeros(N),z['f_bank'].copy();h=(N,v(p),v(nb),v(xy),v(L),v(A),v(rec),v(ln),v(oc),v(mode),v(np.maximum(Q,1e-3)),v(Kr),v(Ks),d(.5),d(1.2e6),d(12.),d(250.),ct.c_uint64(99))
    (lib.lateral_mix(*h,v(one),v(acc),v(b),v(s),v(vol)) if mix else lib.lateral(*h,v(acc),v(b),v(s),v(vol)));return b,s,vol,acc
both('banks',lambda:lat(0),lambda:lat(1))
ua=np.empty(N);lib.accum(N,v(rec),v(od),v(A*(oc==0)),v(ua))
def slip(mix):
    b,s,vol,sl=bed.copy(),sed.copy(),np.zeros(N),np.zeros(N);dt=d(20000.)
    if mix:lib.slips_mix(N,v(p),v(nb),v(rec),v(ln),v(A),v(ua),v(oc),v(mode),v(veg),dt,ct.c_uint64(7),v(one),v(b),v(s),v(vol),v(sl))
    else:lib.slips(N,v(rec),v(ln),v(A),v(ua),v(oc),v(mode),v(veg),dt,ct.c_uint64(7),v(b),v(s),v(vol),v(sl))
    return b,s,vol,sl
both('soil slips',lambda:slip(0),lambda:slip(1))
def sf(mix):
    pot=np.zeros(N);neg=np.zeros(N,'u1');zone=((bed<4)&(bed>-25)).astype('u1')
    (lib.shoreface_mix(N,v(p),v(nb),v(xy),v(bed),d(0.),v(zone),v(one),v(pot),v(neg)) if mix else lib.shoreface_fast(N,v(p),v(nb),v(xy),v(bed),d(0.),v(zone),v(pot),v(neg)));return pot,neg.astype(float)
a,b=sf(0),sf(1);print('beach line same rule, no finer points:',np.array_equal(a[0],b[0]) and np.array_equal(a[1],b[1]));assert np.array_equal(a[0],b[0])
