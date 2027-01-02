"""Make a private copy of the I5 build that can hold one square of closer-spaced points. Nothing shared is changed."""
import sys,shutil,subprocess,os,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
src,dst=Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()   # .../contact  ->  new folder
if dst.exists():raise SystemExit('exists '+str(dst))
dst.mkdir(parents=True);shutil.copytree(src/'build',dst/'build');shutil.copytree(src/'c7',dst/'c7')
E=dst/'build/engine';f=E/'form.py';t=f.read_text()
assert hashlib.sha256(t.encode()).hexdigest().startswith('e545753793'),'not the I5 source'
def one(a,b):
    global t
    if t.count(a)!=1:raise SystemExit(('anchor',t.count(a),a[:90]))
    t=t.replace(a,b)
one("class Mesh:\n","from fine_mesh import refine,order,Square,hop,lower,raise_\nFINE=None\nclass Mesh:\n")
one("p=p[(p>10).all(1)&(p<W-10).all(1)]; m=80;","p=p[(p>10).all(1)&(p<W-10).all(1)]; p,times=refine(p,pitch,seed,FINE); m=80;")
one("o=np.lexsort((p[:,0],p[:,1]//(pitch*8))); p=np.vstack([rim,p[o]])","o=order(p,pitch,times,FINE); p=np.vstack([rim,p[o]]); s.m=None if times is None else np.r_[np.ones(B,'i4'),times[o]].astype('i4')")
one("M=Mesh(pitch,maximum_filter(b,5)>(-30 if pitch<40 else -90),s.seed); v0=","mask=maximum_filter(b,5)>(-30 if pitch<40 else -90); M=Mesh(pitch,mask,s.seed); M.sq=Square(Mesh,M,pitch,mask,s.seed) if M.m is not None and M.m.max()>1 else None; v0=")
# creep
one("lib.creep(N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(A),v(skip),v(prod),v(Dc),d(q['Sc']),d(dt),sub,v(f['bed']),v(f['sed']))",
    "sq=getattr(M,'sq',None)\n        if sq is None: lib.creep(N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(A),v(skip),v(prod),v(Dc),d(q['Sc']),d(dt),sub,v(f['bed']),v(f['sed']))\n        else: s.subf=int(np.ceil(dt*np.percentile(Dc[M.m>1],99)*14/(s.pitch/M.m.max())**2)); lib.creep_mix(N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(A),v(skip),v(prod),v(Dc),d(q['Sc']),d(dt),sub,s.subf,v(M.m),v(f['bed']),v(f['sed']))")
# banks and slips
a="lt=lib.lateral(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(A),v(rec),v(ln),v(ocean),v(mode),v(np.maximum(Q,1e-3)),v(Kr),v(Ks),d(q['m']),d(1.2e6),d(q['Cl']),d(dt),ct.c_uint64(s.seed*7919+s.step),v(f.setdefault('bank',np.zeros(N))),v(f['bed']),v(f['sed']),v(vol))"
one(a,"fine=getattr(M,'sq',None) is not None; lt="+a[3:]+" if not fine else "+a[3:].replace('lib.lateral(','lib.lateral_mix(').replace("v(f.setdefault('bank',np.zeros(N)))","v(M.m),v(f.setdefault('bank',np.zeros(N)))"))
a="lib.slips(N,v(rec),v(ln),v(A),v(ua),v(ocean),v(mode),v(veg),d(dt),ct.c_uint64(s.seed*104729+s.step),v(f['bed']),v(f['sed']),v(vol),v(f.setdefault('slip',np.zeros(N))))"
one(a,"("+a+" if not fine else "+a.replace('lib.slips(N,','lib.slips_mix(N,v(M.p),v(M.nb),').replace("s.step),v(f['bed'])","s.step),v(M.m),v(f['bed'])")+")")
one("d(.68),d(.12),60,v(f['bed']),v(f['sed']),v(q['root']*veg*(~iced)))","d(.68),d(.12),60*(1 if not fine else int(M.m.max())),v(f['bed']),v(f['sed']),v(q['root']*veg*(~iced)))")
# waves reach the 20 m sand grid as well as the finer one
one("s.T=[M.node(fill(q)) for q in (Tx,Ty,Tz)]; s.esea=sea","s.T=[M.node(fill(q)) for q in (Tx,Ty,Tz)]; s.esea=sea\n            if fine: c_=M.sq.M; s.expoc=np.maximum(c_.node(fill(E)),0); s.Tc=[c_.node(fill(q)) for q in (Tx,Ty,Tz)]")
a=t[t.index("lib.drift(N,"):];a=a[:a.index("; s.drifted=")]
wet="v(((oc2==1)&(f['bed']<sea)).astype('u1').copy())";assert wet in a
one(a,"dk_=dk\n            if not fine: "+a+"\n            else:\n                h_=hop(M,f,sea,oc2,None); c_=M.sq.M\n                "
    +a.replace("lib.drift(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(A)","lib.drift(c_.N,v(c_.p),v(c_.nb),v(c_.xy),v(c_.L),v(h_.A)").replace(wet,"v(h_.wet)").replace("for q_ in s.T)","for q_ in s.Tc)").replace("v(f['bed']),v(f['sed'])","v(h_.bed),v(h_.sed)")
    +"; lower(M,f,h_)\n            pass")
one("s.gale=np.ascontiguousarray(np.array(g_))","s.gale=np.ascontiguousarray(np.array(g_)); s.g_=None")
one("g_.append(M.node(gf(","g_.append((M.node if not fine else raise_)(gf(")
one("s.gale=np.ascontiguousarray(np.array(g_)); s.g_=None","s.galec=np.ascontiguousarray(np.array([M.sq.M.node(g) for g in g_])) if fine else None; s.gale=np.ascontiguousarray(np.array(g_ if not fine else [M.node(g) for g in g_]))")
a=t[t.index("lib.dunes(N,"):];a=a[:a.index("; s.blown=")]
lk="v(((ocean==0)&(w-f['bed']>.08)).astype('u1').copy())";assert lk in a
b=a.replace("lib.dunes(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(A)","lib.dunes(c_.N,v(c_.p),v(c_.nb),v(c_.xy),v(c_.L),v(h_.A)").replace("v(sw)","v(h_.wet)").replace(lk,"v(h_.lake)").replace("v(s.expo)","v(s.expoc)").replace("v(s.gale)","v(s.galec)").replace("v(f['bed']),v(f['sed']),v(f['dune']),v(f['plant'])","v(h_.bed),v(h_.sed),v(h_.dune),v(h_.plant)")
assert b.count('h_.')==7,b
one(a,"_=0\n            if not fine: "+a+"\n            else:\n                h_=hop(M,f,sea,oc2,(ocean==0)&(w-f['bed']>.08)); c_=M.sq.M\n                "+b+"; lower(M,f,h_)\n            pass")
# the shoreline the beach profile hangs from is smoothed over the same distance
one("    n=lib.shoreface_fast(M.N,v(M.p),v(M.nb),v(M.xy),v(bed),d(sea),v(zone),v(pot),v(neg))",
    "    n=lib.shoreface_fast(M.N,v(M.p),v(M.nb),v(M.xy),v(bed),d(sea),v(zone),v(pot),v(neg)) if getattr(M,'sq',None) is None else lib.shoreface_mix(M.N,v(M.p),v(M.nb),v(M.xy),v(bed),d(sea),v(zone),v(M.m),v(pot),v(neg))")
one("d(dts),900,v(f['bed'])","d(dts),900 if not fine else 9000,v(f['bed'])")
one("for f in ('repose','coast13','coast','lateral','slips'): getattr(lib,f).restype=d","for f in ('repose','coast13','coast','lateral','slips','lateral_mix','slips_mix'): getattr(lib,f).restype=d")
f.write_text(t);compile(t,'form.py','exec')
shutil.copy(HERE/'fine_mesh.py',E/'fine_mesh.py');shutil.copy(HERE/'fine.inc',E/'fine.inc')
l=(E/'land.cpp').read_text();assert l.count('#include "shore_distance.hpp"')==1
(E/'land.cpp').write_text(l+'\n#include "fine.inc"\n')
subprocess.run([sys.executable,'-B','setup.py'],cwd=dst/'build',check=True,stdout=subprocess.DEVNULL)
print('built',dst,hashlib.sha256(t.encode()).hexdigest()[:12])
