"""Made-up slopes, a made-up river and a made-up beach at 20, 10, 5 and 2 m. Each rule should move the same distance, area and volume at every spacing."""
import sys,time
from pathlib import Path
import numpy as np,ctypes as ct
X=Path(sys.argv[1]).resolve();sys.path.insert(0,str(X/'build/engine'))
import form;from form import lib,v,d
c=19200.;B=[c-360,c-360,c+360,c+360];mask=np.zeros((160,160),bool);mask[77:83,77:83]=True
def mesh(m):
    form.FINE=dict(m=m,box=B);M=form.Mesh(20.,mask,5);M.sq=form.Square(form.Mesh,M,20.,mask,5) if m>1 else None;return M
Ms={}
for m in(1,2,4,10):
    t=time.time();M=Ms[m]=mesh(m);x=M.xy;k=(np.abs(x-c)<300).all(1);i=np.repeat(np.arange(M.N),np.diff(M.p));e=k[i]
    print('m %2d: %7d points, %6d inside, ground per point %.2f m2 (wanted %.2f), link length %.2f m (shortest %.2f), area total %.12f, %.1f s'%(m,M.N,k.sum(),M.area[k].mean(),form.fine_mesh_cell/m/m if hasattr(form,'fine_mesh_cell') else (240/13)**2/m/m,M.L[e].mean(),M.L[e].min(),M.area.sum()/38400**2,time.time()-t))
far=[np.flatnonzero((np.abs(M.xy-c)>640).any(1)) for M in Ms.values()]
print('points beyond the square keep their number:',all(len(f)==len(far[0]) and (f==far[0]).all() for f in far),' and their place to within %.1e m'%max(np.abs(Ms[m].xy[f]-Ms[1].xy[f]).max() for f,m in zip(far,Ms)))
def route(M,bed,sea=-1e4):
    N=M.N;oc=np.empty(N,'u1');w=np.empty(N);rec=np.empty(N,'i4');ln=np.empty(N);od=np.empty(N,'i4');lib.route(N,v(M.p),v(M.nb),v(M.L),v(bed),v(np.zeros(N)),v(M.rim),d(sea),v(oc),v(w),v(rec),v(ln),v(od));return oc,w,rec,ln,od
mm=lambda M:M.m if M.m is not None else np.ones(M.N,'i4')
print('\nCreep: how much of a 1 m high, 60 m long wave is left after 20 steps of 250 years (theory %.3f)'%np.exp(-.02*(2*np.pi/60)**2*5000))
for m,M in Ms.items():
    u=M.xy[:,0]-c;bed=50+np.cos(2*np.pi*u/60);sed=np.full(M.N,20.);b0=bed.copy();sk=np.zeros(M.N,'u1');pr=np.zeros(M.N);Dc=np.full(M.N,.02);dt=250.
    sub=int(np.clip(np.ceil(dt*.02*14/400),1,24));sf=int(np.ceil(dt*.02*14/(20/m)**2));t=time.time()
    for _ in range(20):
        if m>1:lib.creep_mix(M.N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(M.area),v(sk),v(pr),v(Dc),d(.95),d(dt),sub,sf,v(mm(M)),v(bed),v(sed))
        else:lib.creep(M.N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(M.area),v(sk),v(pr),v(Dc),d(.95),d(dt),sub,v(bed),v(sed))
    k=(np.abs(M.xy-c)<240).all(1);C=np.cos(2*np.pi*u[k]/60);print('  m %2d: %.3f left, volume error %.1e m3, %d substeps, %.1f s'%(m,(M.area[k]*(bed[k]-50)*C).sum()/(M.area[k]*C*C).sum(),((bed-b0)*M.area).sum(),sf,time.time()-t))
print('\nSoil slips on a 35 degree slope with 1 m of soil, 2,000 years: share of ground that slips, and the size of one slip')
for m,M in Ms.items():
    u=M.xy[:,0]-c;bed=.7*u+500;sed=np.full(M.N,1.);b0,s0=bed.copy(),sed.copy();oc,w,rec,ln,od=route(M,bed);A=M.area;ua=np.empty(M.N);lib.accum(M.N,v(rec),v(od),v(A.copy()),v(ua));ua[:]=1000.
    md=np.zeros(M.N,'u1');veg=np.full(M.N,.9);sh=[];cnt=[]
    for s in range(6):
        b,s_,vol,sl=bed.copy(),sed.copy(),np.zeros(M.N),np.zeros(M.N);h=(d(2000.),ct.c_uint64(s+1))
        if m>1:lib.slips_mix(M.N,v(M.p),v(M.nb),v(rec),v(ln),v(A),v(ua),v(oc),v(md),v(veg),*h,v(mm(M)),v(b),v(s_),v(vol),v(sl))
        else:lib.slips(M.N,v(rec),v(ln),v(A),v(ua),v(oc),v(md),v(veg),*h,v(b),v(s_),v(vol),v(sl))
        k=(np.abs(M.xy-c)<330).all(1);sh.append((A*(sl>0))[k].sum()/A[k].sum());assert abs(((b-bed)*A).sum()+vol.sum())<1e-3
        from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
        i=np.repeat(np.arange(M.N),np.diff(M.p));e=(sl[i]>0)&(sl[M.nb]>0)&k[i]&k[M.nb];q=np.flatnonzero((sl>0)&k);n,l=connected_components(coo_matrix((np.ones(e.sum()),(i[e],M.nb[e])),shape=(M.N,M.N)),False);cnt.append(np.median(np.bincount(l[q],A[q])[np.unique(l[q])]))
    print('  m %2d: %.3f of the ground, median patch %.0f m2'%(m,np.mean(sh),np.mean(cnt)))
print('\nBank wear: a 1 m3/s river with 3 m loose banks: how much wider the floor is after 20 steps of 250 years')
import itertools
for (m,M),start in itertools.product(Ms.items(),('20 m floor','one-point floor')):
    x,y=M.xy[:,0]-c,M.xy[:,1]-c;sp=18.46/m;half=12. if start[0]=='2' else max(1.3*sp,2.5);bed=100+.01*x+np.where(np.abs(y)<half,0.,3.)+.0005*np.abs(y);sed=np.full(M.N,10.);acc=np.zeros(M.N);k=(np.abs(x)<300)&(np.abs(y)<300);w0=(M.area*(bed-100-.01*x<1.5))[k].sum()/600
    lo=(np.abs(y)<half);got=[]
    for s in range(20):
        oc,w,rec,ln,od=route(M,bed);Q=np.full(M.N,10.);src=np.zeros(M.N);j=np.flatnonzero(lo&(x>340));j=j[np.argmin(np.abs(x[j]-350)+np.abs(y[j]))];src[j]=3.156e7;lib.accum(M.N,v(rec),v(od),v(src+1e-3),v(Q));vol=np.zeros(M.N);md=np.zeros(M.N,'u1');b0=bed.copy()
        h=(M.N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(M.area),v(rec),v(ln),v(oc),v(md),v(np.maximum(Q,1e-3)),v(np.full(M.N,1e-6)),v(np.full(M.N,2.4e-5)),d(.5),d(1.2e6),d(12.),d(250.),ct.c_uint64(s+3))
        (lib.lateral_mix(*h,v(mm(M)),v(acc),v(bed),v(sed),v(vol)) if m>1 else lib.lateral(*h,v(acc),v(bed),v(sed),v(vol)));assert abs(((bed-b0)*M.area).sum()+vol.sum())<1e-3
        got.append((M.area*(bed-100-.01*x<1.5))[k].sum()/600-w0)
    print('  m %2d, %-15s: floor %4.1f m wide at first, wider by %s m after 1, 4, 10 and 20 steps'%(m,start,w0,', '.join('%.1f'%got[n] for n in(0,3,9,19))))
print('\nSand grid: volume kept when sand is added and taken at 20 m and handed back')
r=np.random.default_rng(1)
for m,M in Ms.items():
    if m<2:continue
    x,y=M.xy[:,0]-c,M.xy[:,1]-c;bed=.05*x+.5*np.sin(x/9)*np.cos(y/11);sed=np.maximum(0,1+r.normal(0,1,M.N));f=dict(bed=bed.copy(),sed=sed.copy(),dune=sed*.5,plant=r.random(M.N));oc2=(bed<0).astype('u1');lake=np.zeros(M.N,bool)
    h=form.hop(M,f,0.,oc2,lake);a=h.sed.copy();g=r.normal(0,.5,M.sq.M.N);h.sed=np.maximum(0,h.sed+g);h.bed=h.bed+(h.sed-a);want=((h.sed-a)*h.A).sum();form.lower(M,f,h);got=((f['bed']-bed)*M.area).sum();print('  m %2d: %d native points, wanted %.6f m3, got %.6f m3, thinnest sand %.1e m, rock moved %.1e m'%(m,M.sq.M.N,want,got,f['sed'].min(),np.abs((f['bed']-f['sed'])-(bed-sed)).max()))
