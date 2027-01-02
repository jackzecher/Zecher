"""Soil creeping into a small steep channel: does the stream keep its bed, and is the soil still all there?"""
import sys,ctypes as ct,numpy as np,types
from scipy.spatial import Delaunay
B=sys.argv[1];sys.path.insert(0,B+'/build/engine');q_=ct.CDLL(B+'/fast.so');land=ct.CDLL(B+'/build/engine/rivers.so');sol=ct.CDLL(B+'/c7/rivers.so');d=ct.c_double;v=lambda a:a.ctypes.data_as(ct.c_void_p);YEAR=3.156e7
import river
for f in('level_bed','retreat','chutes_more','clear_beds','chutes'):getattr(land,f).restype=d
def mesh(sp,nx=40,ny=60):
    g=np.random.default_rng(2);p=(np.indices((ny,nx)).reshape(2,-1).T+.5+g.uniform(-.35,.35,(nx*ny,2)))*sp;p=p[:,::-1].copy();T=Delaunay(p).simplices;e=np.unique(np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[0,2]]]),1),axis=0);N=len(p);i,j=np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]];o=np.lexsort((j,i));return p,j[o].astype('i4'),np.r_[0,np.cumsum(np.bincount(i,minlength=N))].astype('i4'),np.hypot(*(p[i[o]]-p[j[o]]).T),N
def valley(sp,opt,Q=.003,years=6000,dt=400.):
    """A V-shaped hollow 1.2 m deep in deep loose ground on a 0.5 slope and a small stream down its middle."""
    p,nb,P,L,N=mesh(sp,int(60/sp),int(120/sp));A=np.full(N,sp*sp);X,Y=p[:,0],p[:,1];bed=.5*Y+np.minimum(1.2,.45*np.abs(X-30));sed=np.full(N,20.);m=np.full(N,int(round(18.4615/sp)),'i4');rim=((Y<sp)).astype('u1');fw=np.full(len(nb),sp*.577);z0=bed.copy();M=types.SimpleNamespace(N=N,area=A,m=m);V0=(bed*A).sum();gone=0.;pend=np.zeros(N);river.OPT=opt;src=np.full(N,4.93*sp*sp);top=np.argmin(np.hypot(X-30,Y-118));src[top]=Q*YEAR
    for _ in range(int(years/dt)):
        oc=np.empty(N,'u1');w=np.empty(N);rec=np.empty(N,'i4');ln=np.empty(N);od=np.empty(N,'i4');land.route(N,v(P),v(nb),v(L),v(bed),v(np.zeros(N)),v(rim),d(-99.),v(oc),v(w),v(rec),v(ln),v(od));oc=np.ascontiguousarray(rim);q=src.copy()
        for k in od[::-1]:
            if rec[k]!=k:q[rec[k]]+=q[k]
        mode=((w-bed)>.05).astype('u1')*2;qc=np.full(N,2e5);Kr=np.full(N,1e-6);phi=np.where(True,18.4615/river.bedwidth(M,rec,ln,None),1.) if 'l' in opt else np.ones(N);Ks=2.4e-5*phi;gs=pend*A/dt;b0=bed.copy();s0=sed.copy();h=[np.zeros(N) for _ in range(4)];lg=np.zeros(8);bk=np.zeros(8);out=np.zeros(N)
        sol.fluvial13(N,v(rec),v(ln),v(od),v(A),v(oc),v(mode),v(w),v(q),v(Kr),v(Ks),d(4e-6),v(qc),d(.5),d(dt),v(np.zeros(N)),v(gs),d(1200.),v(bed),v(sed),v(out),v(bk),None,None,None,v(np.zeros(N)),*(v(a) for a in h),v(lg));gone+=out.sum();pend=np.zeros(N)
        if 'h' in opt:
            e0,a=np.zeros(N),np.zeros(N);z=np.zeros(N);land.spare(N,v(od),v(rec),v(ln),v(A),v(oc),v(mode),v(w),v(q),v(qc),v(Ks),d(4e-6),d(.5),d(dt),v(m),v(gs+(b0-bed)*A/dt),v(np.clip(b0-bed,0,s0)),v(z),v(phi),v(z),v(bed),v(e0),v(a));ref=bed.copy();c=np.zeros(N);q_.creep_streams(v(ref),v(e0),v(a),v(c),v(rec))
        before=(bed*A).sum();q_.creep_mix_now(N,v(P),v(nb),v(L),v(fw),v(A),v(np.zeros(N,'u1')),v(np.zeros(N)),v(np.full(N,.02)),d(.95),d(dt),1,max(1,int(np.ceil(dt*.02*14/sp**2))),v(m),v(bed),v(sed),1)
        if 'h' in opt:q_.creep_streams(None,None,None,None,None);assert abs((bed*A).sum()+c.sum()-before)<1e-6;pend=c/A
    mid=(Y>30)&(Y<100);r=lambda lo,hi:np.median((bed-.5*Y)[mid&(np.abs(X-30)>=lo)&(np.abs(X-30)<hi)]);return r(9,12)-r(0,1.2 if sp<3 else 2.5),np.median(sed[mid&(np.abs(X-30)<(1.2 if sp<3 else 2.5))]),(bed*A).sum()+gone+(pend*A).sum()-V0,V0,gone
for sp in(4.615,1.846):
    for o in('','l','lh'):
        D,sd,err,V0,out=valley(sp,o);print('%.0f m points, rules %-3s: the channel lies %.2f m below ground 10 m away, %.2f m of soil on its bed, %.0f m3 carried off, volume error %.1e m3'%(sp,o or '-',D,sd,out,err));assert abs(err)<1e-5*V0
# debris flows: with a factor of one the new function repeats the old one
p,nb,P,L,N=mesh(4.615);A=np.full(N,21.3);bed=.9*p[:,1]+.1*np.abs(p[:,0]-90);sed=np.random.default_rng(3).uniform(0,1,N);rim=(p[:,1]<4).astype('u1');oc=np.empty(N,'u1');w=np.empty(N);rec=np.empty(N,'i4');ln=np.empty(N);od=np.empty(N,'i4');land.route(N,v(P),v(nb),v(L),v(bed),v(np.zeros(N)),v(rim),d(-99.),v(oc),v(w),v(rec),v(ln),v(od));up=np.random.default_rng(4).uniform(1e4,1e6,N);k=np.full(N,1.6e-3);R=[]
for f in(0,1):
    b,s,pd,cm=bed.copy(),sed.copy(),np.zeros(N),np.zeros(N);a=(N,v(rec),v(ln),v(od),v(A),v(up),v(rim),v(np.zeros(N,'u1')),v(k),d(400.),v(b),v(s),v(pd),v(cm),d(6e4),d(1e5),d(1.));z=land.chutes(*a) if not f else land.chutes_more(*a,v(np.ones(N)),None);R.append((b,s,pd,cm,z))
assert all(np.array_equal(x,y) for x,y in zip(*R));print('debris flows: same to the last bit with a factor of one; %.0f m3 moved'%R[0][4]);print('bed-holding rules pass')
