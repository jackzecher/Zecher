"""One landslide let go at the foot of a 30 degree valley side: how far does its debris spread on points 20, 10, 5 and 2 m apart, before and after the repair?  test_slides.py BUILD
The engine's own run-out rule, taken from its text. Real rock avalanches cover about 20 x volume^(2/3) (Griswold and Iverson 2008)."""
import sys,ctypes as ct,numpy as np,time
from scipy.spatial import Delaunay,cKDTree
B=sys.argv[1];sys.path.insert(0,B+'/build/engine');import river;lib=ct.CDLL(B+'/build/engine/rivers.so');d=ct.c_double;v=lambda a:a.ctypes.data_as(ct.c_void_p);lib.runout_old.restype=ct.c_long;lib.slides_over.restype=ct.c_long;lib.lay_debris.restype=d
def mesh(sp,Lx,Ly,seed=3):
    g=np.random.default_rng(seed);nx,ny=int(Lx/sp),int(Ly/sp);p=(np.indices((ny,nx)).reshape(2,-1).T+.5+g.uniform(-.35,.35,(nx*ny,2)))*sp;p=p[:,::-1].copy();T=Delaunay(p).simplices
    e=np.unique(np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[0,2]]]),1),axis=0);N=len(p);i,j=np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]];o=np.lexsort((j,i));return p,T,np.r_[0,np.cumsum(np.bincount(i,minlength=N))].astype('i4'),j[o].astype('i4'),np.hypot(*(p[i[o]]-p[j[o]]).T)
def ground(p,foot):
    """Valley side to the left, a floor that falls 1 in 100 along the valley and away from the side, gullies a metre deep and 30 m apart."""
    x,y=p.T;return np.where(x<foot,(foot-x)*.577,-(x-foot)*.01)+.01*y+.5*np.sin(2*np.pi*(x+y)/30.)
def measure(p,A,t):
    k=t>.5;return A[k].sum()/1e6,t.max()
def old(sp,Lx,Ly,V,foot):
    p,T,P,nb,L=mesh(sp,Lx,Ly);N=len(p);A=np.full(N,sp*sp);z=ground(p,foot);b0=z.copy();s=np.zeros(N);i=int(np.hypot(p[:,0]-foot,p[:,1]-.6*Ly).argmin());t=time.time()
    over=lib.runout_old(N,v(P),v(nb),v(L),v(A),v(np.zeros(N)),v(np.zeros(N)),d(.62),i,d(V),v(z),v(s),v(np.zeros(N)));return measure(p,A,z-b0)+(over,((z-b0)*A).sum()/V-1,time.time()-t)
def new(sp,Lx,Ly,V,foot):
    c,T,P,nb,L=mesh(18.4615,Lx,Ly);n=len(c);p,_,FP,Fn,FL=mesh(sp,Lx,Ly,4);N=len(p);A=np.full(N,sp*sp);z=ground(p,foot);b0=z.copy();s=np.zeros(N);own=cKDTree(c).query(p)[1].astype('i4')
    A2=np.bincount(own,A,n);ok=A2>0;h=np.where(ok,np.bincount(own,A*z,n)/np.maximum(A2,1e-9),ground(c,foot));A2=np.maximum(A2,1e-3);V2,on,ice,up=(np.zeros(n) for _ in range(4));mb=np.argsort(own,kind='stable').astype('i4');mp=np.r_[0,np.cumsum(np.bincount(own,minlength=n))].astype('i4')
    i=int(np.hypot(p[:,0]-foot,p[:,1]-.6*Ly).argmin());t=time.time();lib.slides_native(n,v(P),v(nb),v(L),v(A2),v(ice),v(up),v(h),v(V2),v(on),v(own),v(mp),v(mb));lib.runout_far(N,d(.62),i,d(V))
    tri=Delaunay(c);f=tri.find_simplex(p);X=tri.transform[np.maximum(f,0)];q=np.einsum('nij,nj->ni',X[:,:2],p-X[:,2]);w=np.c_[q,1-q.sum(1)];at=tri.simplices[np.maximum(f,0)].copy();w[f<0]=[1,0,0];at[f<0,0]=own[f<0]
    put=river.lay(lib,own,mp,mb,A,A2,h,V2,np.arange(N),at,np.clip(w,0,None),z,s);t=time.time()-t;k=z-b0>1;e=np.repeat(np.arange(N),np.diff(FP));g=k[e]&k[Fn];x=own[e]!=own[Fn];st=np.abs(z[e]-z[Fn])/FL
    return measure(p,A,z-b0)+(int(lib.slides_over()),((z-b0)*A).sum()/V-1,t,float(np.sqrt(np.mean(st[g&x]**2))/np.sqrt(np.mean(st[g&~x]**2))) if (g&~x).any() else 1.)
ok=True
for V,Lx,Ly,sps in((2e4,1000,1000,(18.4615,9.231,4.615,1.846)),(1e6,1500,1700,(18.4615,9.231,4.615,2.3)),(2e7,3600,3600,(18.4615,9.231,5.5))):
    foot=.25*Lx;real=20*V**(2/3)/1e6;print('%g m3: real rock avalanches cover about %.3f km2, %.1f m thick on average'%(V,real,V/real/1e6));ref=None
    for sp in sps:
        a=old(sp,Lx,Ly,V,foot);ref=ref or a[0];line='  %4.1f m | before: %.3f km2, thickest %5.1f m, dropped early %d times'%(sp,a[0],a[1],a[2])
        if sp<18:
            b=new(sp,Lx,Ly,V,foot);line+=' | after: %.3f km2, thickest %4.1f m, dropped early %d times, volume kept to %.0e, slopes across the edges of the 20 m cells %.2f x those inside, %.1f s'%(b[0],b[1],b[2],b[3],b[5],b[4]);ok&=abs(b[3])<1e-9 and b[2]==0 and .7<b[0]/ref<1.5 and b[5]<1.3
        print(line,flush=True)
assert ok;print('slides spread alike at every spacing')
