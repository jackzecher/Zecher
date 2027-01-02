"""The river rules on small made-up ground: do they keep volume, keep a waterfall sharp and at the right speed, and give a river the bed its flood needs?"""
import sys,ctypes as ct,numpy as np
from scipy.spatial import Delaunay
B=sys.argv[1];land=ct.CDLL(B+'/build/engine/rivers.so');sol=ct.CDLL(B+'/c7/rivers.so');d=ct.c_double;v=lambda a:a.ctypes.data_as(ct.c_void_p)
for f in('level_bed','retreat'):getattr(land,f).restype=d
YEAR=3.156e7
# 1. one river, one 30 m step, 2 m points
def chain(Q,K,plan,dx=2.,L=3000.,at=1000.,width=18.5,front=True):
    N=int(L/dx)+1;x=np.arange(N)*dx;bed=.03*x+np.where(x>=at,30.,0.);rec=np.maximum(np.arange(N)-1,0).astype('i4');ln=np.full(N,dx);od=np.arange(N,dtype='i4');A=np.full(N,dx*width);oc=np.zeros(N,'u1');oc[0]=1;q=np.full(N,Q*YEAR);Kr=np.full(N,1e-6*K);Ks=np.full(N,2.4e-5);qc=np.full(N,1.);sed=np.zeros(N);lip=np.zeros(N);m=np.full(N,9,'i4');V0=(bed*A).sum();gone=0.;pend=np.zeros(N)
    for dt in plan:
        w=bed.copy();mode=np.zeros(N,'u1');fr=np.zeros(N,'u1');gl=np.zeros(N)
        if front:land.fronts(N,v(rec),v(ln),v(oc),v(mode),v(w),v(q),v(bed),v(m),d(3.156e4),d(1.),v(fr));md=np.where(fr>0,1,0).astype('u1')
        else:md=mode
        out=np.zeros(N);bk=np.zeros(8);z=np.zeros(N);h=[np.zeros(N) for _ in range(4)];lg=np.zeros(8);ext=pend/dt
        sol.fluvial13(N,v(rec),v(ln),v(od),v(A),v(oc),v(md),v(w),v(q),v(Kr),v(Ks),d(4e-6),v(qc),d(.5),d(dt),v(gl),v(ext),d(1200.),v(bed),v(sed),v(out),v(bk),None,None,None,v(z),*(v(a) for a in h),v(lg));gone+=out.sum();pend=np.zeros(N)
        if front:b=np.zeros(8);land.retreat(N,v(rec),v(ln),v(A),v(oc),v(mode),v(w),v(q),v(qc),v(Kr),v(Ks),d(.5),d(dt),v(m),d(3.156e4),d(1.),v(fr),v(lip),v(bed),v(sed),v(pend),v(b),None)
    return x,bed,(bed*A).sum()+gone+pend.sum()-V0,V0
plan=[500.]*12+[400.]*40
for Q,K in((.1,1.),(.5,3.),(2.,3.),(5.,3.)):
    r=[]
    for f in(False,True):
        x,z,err,V0=chain(Q,K,plan,front=f);g=np.arange(0,x[-1],.5);y=np.interp(g,x,z);s=y[20:]-y[:-20];k=(y[4:]-y[:-4]).argmax();r.append((s.max(),g[k]+2-1000,err))
    true=1e-6*K*np.sqrt(Q*YEAR)*sum(plan);print('Q %.1f K %.0f | ordinary: %.1f m left in the steepest 10 m, moved %.0f m | with faces kept: %.1f m, moved %.0f m | the rule itself says %.0f m | volume error %.1e m3'%(Q,K,r[0][0],r[0][1],r[1][0],r[1][1],true,r[1][2]))
    assert r[1][0]>28 and abs(r[1][1]-true)<max(6,.03*true) and abs(r[1][2])<1e-3
# 2. a river that starts one point wide in a shallow trough of loose ground
g=np.random.default_rng(3);n=90;p=(np.indices((n,3*n)).reshape(2,-1).T+.5+g.uniform(-.4,.4,(3*n*n,2)))*2.;p=p[:,::-1].copy();T=Delaunay(p).simplices;e=np.unique(np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[0,2]]]),1),axis=0);N=len(p);i,j=np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]];o=np.lexsort((j,i));nb=j[o].astype('i4');P=np.r_[0,np.cumsum(np.bincount(i,minlength=N))].astype('i4');L=np.hypot(*(p[i[o]]-p[j[o]]).T)
A=np.full(N,4.);bed=.01*p[:,0]+.02*np.abs(p[:,1]-90)+g.uniform(0,.05,N);sed=np.full(N,3.);rim=(p[:,0]<3).astype('u1');m=np.full(N,9,'i4')
def route(bed):
    oc=np.empty(N,'u1');w=np.empty(N);rec=np.empty(N,'i4');ln=np.empty(N);od=np.empty(N,'i4');land.route(N,v(P),v(nb),v(L),v(bed),v(np.zeros(N)),v(rim),d(-99.),v(oc),v(w),v(rec),v(ln),v(od));return oc,w,rec,ln,od
oc,w,rec,ln,od=route(bed);src=np.full(N,1.);src[np.argmin(np.hypot(p[:,0]-538,p[:,1]-90))]=1.*YEAR;q=src.copy()
for k in od[::-1]:
    if rec[k]!=k:q[rec[k]]+=q[k]
mode=((w-bed)>.05).astype('u1')*2;belt=np.empty(N,'i4');c=land.belts(N,v(P),v(nb),v(p),v(L),v(rec),v(ln),v(oc),v(mode),v(q),v(bed),v(m),d(3.156e4),v(belt));k=(belt>=0)|(q>=.5*YEAR);mid=k&(p[:,0]>100)&(p[:,0]<440);width=A[mid].sum()/340;print('bed of a 1 m3/s river: %.1f m wide, the flood needs %.1f m; points in it %d'%(width,4*np.sqrt(50.),c));assert abs(width-28.3)<4
V=(bed*A).sum();r0=bed-sed;land.level_bed(N,v(A),v(belt),v(bed),v(sed));cross=[np.ptp(bed[(belt==t)]) for t in np.unique(belt[belt>=0]) if (belt==t).sum()>3];print('after one flood the bed is level to %.3f m (90%% of sections), volume error %.1e m3, rock moved %.1e m'%(np.percentile(cross,90),(bed*A).sum()-V,np.abs(bed-sed-r0).max()));assert abs((bed*A).sum()-V)<1e-6 and np.abs(bed-sed-r0).max()<1e-9 and np.percentile(cross,90)<.02

# 3. a stream that must carry away what creeps into its valley: how steep does it have to be at each spacing?
import sys as _s;_s.path.insert(0,B+'/build/engine');import river,types
def slope(dx,opt,Q=.2,supply=.01,L=2000.,years=60000,dt=400.):
    n=int(L/dx)+1;x=np.arange(n)*dx;bed=.02*x;sed=np.full(n,500.);rec=np.maximum(np.arange(n)-1,0).astype('i4');ln=np.where(np.arange(n)>0,dx,0.);od=np.arange(n,dtype='i4');A=np.full(n,dx*dx);oc=np.zeros(n,'u1');oc[0]=1;q=np.full(n,Q*YEAR);M=types.SimpleNamespace(N=n,area=A,m=np.full(n,int(round(18.4615/dx)),'i4'));river.OPT=opt
    Ks=np.full(n,2.4e-5);Ks=Ks*np.where(M.m>1,river.NATIVE/river.bedwidth(M,rec,ln,None),1.) if 'l' in opt else Ks;ext=np.zeros(n);creep=np.full(n,supply/dx);creep[0]=0
    for _ in range(int(years/dt)):
        bed+=creep*dt;sed+=creep*dt;w=bed.copy();z=np.zeros(n);h=[np.zeros(n) for _ in range(4)];lg=np.zeros(8);bk=np.zeros(8);out=np.zeros(n);sol.fluvial13(n,v(rec),v(ln),v(od),v(A),v(oc),v(np.zeros(n,'u1')),v(w),v(q),v(np.full(n,1e-6)),v(Ks),d(4e-6),v(np.full(n,1.)),d(.5),d(dt),v(np.zeros(n)),v(ext),d(1200.),v(bed),v(sed),v(out),v(bk),None,None,None,v(z),*(v(a) for a in h),v(lg))
    return (bed[-1]-bed[0])/x[-1]
R={(dx,o):slope(dx,o) for dx in(18.4615,9.23,4.615,1.846) for o in('','l')}
print('slope a 0.2 m3/s stream needs to clear what creeps in | ordinary rule at 20/10/5/2 m: '+' '.join('%.4f'%R[dx,''] for dx in(18.4615,9.23,4.615,1.846))+' | same volume per metre: '+' '.join('%.4f'%R[dx,'l'] for dx in(18.4615,9.23,4.615,1.846)))
assert abs(R[1.846,'l']/R[18.4615,'']-1)<.05 and R[4.615,'']/R[18.4615,'']>2.5
print('river rules pass')
