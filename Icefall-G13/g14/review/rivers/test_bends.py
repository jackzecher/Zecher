"""A winding stream: how much of what it wears away comes from the outer banks?"""
import sys,ctypes as ct,numpy as np
from scipy.spatial import Delaunay
B=sys.argv[1];land=ct.CDLL(B+'/build/engine/rivers.so');d=ct.c_double;v=lambda a:a.ctypes.data_as(ct.c_void_p);YEAR=3.156e7
land.lateral_mix.restype=d;land.lateral.restype=d
def go(sp,on,Q=.5,lam=320.,amp=45.):
    g=np.random.default_rng(5);nx,ny=int(1300/sp),int(260/sp);p=(np.indices((ny,nx)).reshape(2,-1).T+.5+g.uniform(-.35,.35,(nx*ny,2)))*sp;p=p[:,::-1].copy();p[:,1]-=130;T=Delaunay(p).simplices;e=np.unique(np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[0,2]]]),1),axis=0);N=len(p);i,j=np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]];o=np.lexsort((j,i));nb=j[o].astype('i4');P=np.r_[0,np.cumsum(np.bincount(i,minlength=N))].astype('i4');L=np.hypot(*(p[i[o]]-p[j[o]]).T);A=np.full(N,sp*sp)
    X,Y=p.T;k_=2*np.pi/lam;yc=amp*np.sin(k_*X);off=np.abs(Y-yc)/np.sqrt(1+(amp*k_*np.cos(k_*X))**2);bed=.004*X+np.minimum(1.5,.004*off)+np.where(off>.62*sp,1.2,0);sed=np.full(N,20.);rim=(X<1.5*sp).astype('u1');oc=np.empty(N,'u1');w=np.empty(N);rec=np.empty(N,'i4');ln=np.empty(N);od=np.empty(N,'i4');land.route(N,v(P),v(nb),v(L),v(bed),v(np.zeros(N)),v(rim),d(-99.),v(oc),v(w),v(rec),v(ln),v(od));q=np.full(N,1.);q[np.argmin(np.hypot(X-1290,Y-amp*np.sin(k_*1290)))]=Q*YEAR
    for n in od[::-1]:
        if rec[n]!=n:q[rec[n]]+=q[n]
    m=np.full(N,int(round(18.4615/sp)),'i4');acc=np.zeros(N);b,s=bed.copy(),sed.copy();pend=np.zeros(N);Kr,Ks=np.full(N,1e-6),np.full(N,2.4e-5);md=np.zeros(N,'u1');land.long_bends(int(on));lost=np.zeros(N)
    for t in range(6):
        if sp>18:land.lateral(N,v(P),v(nb),v(p),v(L),v(A),v(rec),v(ln),v(rim),v(md),v(q),v(Kr),v(Ks),d(.5),d(1.2e6),d(12.),d(400.),ct.c_uint64(7+t),v(acc),v(b),v(s),v(pend))
        else:land.lateral_mix(N,v(P),v(nb),v(p),v(L),v(A),v(rec),v(ln),v(rim),v(md),v(q),v(Kr),v(Ks),d(.5),d(1.2e6),d(12.),d(400.),ct.c_uint64(7+t),v(m),v(acc),v(b),v(s),v(pend))
        lost+=(bed-b)*A;b,s=bed.copy(),sed.copy()
    c=amp*k_*np.cos(k_*X);curv=-amp*k_*k_*np.sin(k_*X)/(1+c*c)**1.5;side=np.sign(Y-yc);bend=(np.abs(curv)>.4*np.abs(curv).max())&(X>150)&(X<1150);out=(side*np.sign(curv)<0);return lost[bend&out].sum(),lost[bend&~out].sum()
for sp,on in((18.46,0),(4.615,0),(4.615,1),(1.846,0),(1.846,1)):
    a,b=go(sp,on);print('%4.0f m points, %s: %.0f%% of the wear is on the outer banks (%.0f m3 outer, %.0f inner)'%(sp,'bends felt over 20 m or more' if on else 'bends felt point to point   ',100*a/(a+b),a,b))
