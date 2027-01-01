"""G13 regression tests. Tests use the production kernels on controlled physical cases."""
from form import *
from conservative import transfer
tests=[]
def criterion(name,metric,ok):
 print('PASS' if ok else 'FAIL',name,metric,flush=True)
 tests.append(bool(ok))
def water(P,ice0,ice1,store=0.,dt=250.):
 N=len(P); A=np.ones(N)
 rain,old,H,gw=(np.broadcast_to(np.array(a,float),(N,)).copy() for a in (P,ice0,ice1,store))
 p=np.array([0,1,2],np.int32);nb=np.array([1,0],np.int32)
 run,stress,fast=np.zeros((3,N));book=np.zeros(9)
 lib.yield13(N,v(A),v(rain),v(np.full(N,60.)),v(np.ones(N)),v(H),v(np.zeros(N,'u1')),d(0),d(0),d(dt),v(gw),v(old),v(run),v(stress),v(fast),v(book),v(p),v(nb))
 return run,book,gw
R,B,G=water([0.,0.],0,0)
criterion('empty catchment with no rain, total runoff',R.sum(),R.sum()==0)
R,B,G=water([0.,0.],0,0,.1)
criterion('drying down, finite reservoir release',R.sum()*250,abs(R.sum()*250-.2)<1e-10 and abs(G.sum())<1e-9)
R,B,G=water([0.,0.],[10,0],[0,10])
criterion('ice transfer with no net melt, spurious runoff',R.sum()*250,R.sum()<1e-12 and abs(B[5])<1.e-12)
R,B,G=water([0.,0.],[10,0],[0,0])
criterion('ice ablation into explicit stores, ET and runoff', B[1]+B[2]+G.sum(),abs(B[1]+B[2]+G.sum()-9.)<1e-10)
R,B,G=water([1.5,2.5],0,0)
criterion('rain partition residual',B[8],abs(B[8])<1e-6)
R,B,G=water([0.,0.],0,1)
criterion('impossible new ice creates visible unmet supply',B[5],B[5]>1.7)
def mesh(n):
 from scipy.spatial import Delaunay
 rng=np.random.default_rng(555+n)
 m=Mesh.__new__(Mesh)
 grid=np.linspace(0.,W,12); ed=np.c_[grid,0.*grid]
 border=np.unique(np.vstack([ed,ed[:,::-1],W-ed,W-ed[:,::-1]]),axis=0)
 m.xy=np.r_[border,rng.uniform(0,W,(n,2))]
 tri=Delaunay(m.xy);m.tri=tri.simplices.astype('i4');m.N=len(m.xy)
 a,b,c=(m.xy[m.tri[:,k]] for k in range(3))
 area=((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]))/2
 m.area=np.bincount(m.tri.ravel(),weights=np.repeat(area/3.,3))
 m.p,m.nb=[v_.astype('i4') for v_ in tri.vertex_neighbor_vertices]
 return m
a,b=mesh(1500),mesh(4000)
def plane(m):return 2+.42*m.xy[:,0]-.6*m.xy[:,1]
z=plane(a);c=np.empty_like(z)
lib.curvature13(a.N,v(a.p),v(a.nb),v(a.xy),v(z),v(c))
criterion('tilted plane curvature, max absolute',abs(c).max(),abs(c).max()<1e-10)
f=dict(bed=z,sed=np.maximum(0,100*np.cos(z)))
g=transfer(b,a,f)
criterion('plane preserved on nonmatching mesh (m)',abs(g['bed']-plane(b)).max(),abs(g['bed']-plane(b)).max()<1e-6)
for key in f:
 rel=abs(a.area@f[key]-b.area@g[key])/(a.area@abs(f[key]))
 criterion('remap volume residual '+key,rel,rel<1.e-10)
criterion('nonnegative remapped stock',g['sed'].min(),g['sed'].min()>=0.)
def experiment(length=100,dams=False,discharge=1.,spacing=20.,lake=False):
 n=length;N=2*n;spacing=float(spacing)
 rec=np.r_[0,np.arange(n-1),np.arange(n)].astype('i4')
 order=np.arange(N,dtype='i4')
 level=np.arange(n)*spacing*.004
 bed=np.r_[level,level+(8. if dams or lake else .12)];w=bed.copy()
 md=np.zeros(N,'u1')
 if lake:
  bed[1:n//2]=-5;w[1:n//2]=.1;md[1:n//2]=2
 area=np.full(N,spacing**2);oc=np.zeros(N,'u1');oc[0]=1
 # A lateral face per cell bounded by a ridge on the other side
 p=np.arange(N+1,dtype='i4');nb=np.r_[np.arange(n,2*n),np.arange(n)].astype('i4')
 length=np.full(N,spacing); K=np.full(N,1.e-20);zero=np.zeros(N);solute=zero.copy();solute[n-1]=5. # m3/yr
 Q=np.r_[np.full(n,discharge*31560000),np.zeros(n)];qs=Q.copy()*.75
 sed=np.ones(N);out=zero.copy();book=np.zeros(8);hb=np.zeros(6)
 gross=zero.copy();age=zero.copy();freq=zero.copy();b0=bed.copy()
 lib.fluvial13(N,v(rec),v(length),v(order),v(area),v(oc),v(md),v(w),v(np.maximum(Q,.001)),v(K),v(K),d(.1),v(np.ones(N)),d(.5),d(1),v(zero),v(solute),d(1200.),v(bed),v(sed),v(out),v(book),v(p),v(nb),v(length),v(qs),v(gross),v(age),v(freq),v(hb))
 err=(bed-b0)@area+out.sum()-solute.sum()
 return hb,gross@area,err,book[3]
wet=experiment();wall=experiment(dams=True);dry=experiment(discharge=0.)
criterion('overflow exchanges material with inundated banks',wet[1],wet[1]>0 and wet[1]>wall[1] and wall[1]>=0)
criterion('empty hydrograph cannot flood',dry[1],dry[1]==0.)
criterion('retained volume does not exceed two hydrograph allocations',wet[0][1:3],wet[0][1]<=wet[0][2])
criterion('overbank plus remaining load minus delivered volume',wet[2],abs(wet[2])<1e-7)
criterion('deposition tracer equals settled volume',wet[1]-wet[0][0],abs(wet[1]-wet[0][0])<1e-7)
# Same total reservoir area, fivefold change in traversed node count.
a=experiment(length=22,spacing=20,lake=True);b=experiment(length=102,spacing=20/np.sqrt(5),lake=True)
criterion('same lake area and flow, same trapped share with protected banks',
 [a[-1],b[-1]],min(a[-1],b[-1])>0 and abs(a[-1]-b[-1])<1.e-6)
print(sum(tests),'of',len(tests))
sys.exit(not all(tests))
