"""Checks of the shore rules on small made-up coasts.  test_shore.py BUILD"""
import sys,os,ctypes as ct,numpy as np
from pathlib import Path
from scipy.spatial import Delaunay,cKDTree
H=Path(__file__).resolve().parent;E=ct.CDLL(str(Path(sys.argv[1])/'build/engine/land.so'));E.coast13.restype=ct.c_double;L2=ct.CDLL(str(H/'shore2.so'));L2.coast_open.restype=ct.c_double;L2.awash.restype=ct.c_int32
v=lambda a:a.ctypes.data_as(ct.c_void_p);d=ct.c_double
class Patch:
    def __init__(s,w,h,sp,seed=1):
        r=np.random.default_rng(seed);nx,ny=int(w/sp),int(h/sp);g=(np.indices((ny,nx)).reshape(2,-1).T[:,::-1]+.5+r.uniform(-.42,.42,(nx*ny,2)))*sp;e=np.arange(0,w+.1,sp);z=0*e;f_=np.arange(0,h+.1,sp);y=0*f_;rim=np.unique(np.vstack([np.c_[e,z],np.c_[e,z+h],np.c_[y,f_],np.c_[y+w,f_]]),axis=0);p=np.vstack([rim,g]);B=len(rim)
        for t in range(3):
            f=Delaunay(p).simplices;a,b,c=(p[f[:,q]] for q in range(3));cr=np.abs((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]))
            if t==2:break
            A=np.bincount(f.ravel(),np.repeat(cr,3),len(p));G=(a+b+c)/3
            for q in(0,1):p[B:,q]=(np.bincount(f.ravel(),np.repeat(G[:,q]*cr,3),len(p))/A)[B:]
        k=cr>1e-6;f=f[k];cr=cr[k];s.xy=np.ascontiguousarray(p);s.N=N=len(p);s.A=np.bincount(f.ravel(),np.repeat(cr/6,3),N);a,b,c=(p[f[:,q]] for q in range(3));W={}
        I=[];J=[];C=[]
        for (i,j,o) in((0,1,2),(1,2,0),(2,0,1)):
            u=p[f[:,i]]-p[f[:,o]];w_=p[f[:,j]]-p[f[:,o]];cot=(u*w_).sum(1)/np.maximum(np.abs(u[:,0]*w_[:,1]-u[:,1]*w_[:,0]),1e-9);I+=[f[:,i],f[:,j]];J+=[f[:,j],f[:,i]];C+=[cot/2,cot/2]
        I,J,C=map(np.concatenate,(I,J,C));key=I.astype('i8')*N+J;u,inv=np.unique(key,return_inverse=True);C=np.bincount(inv,C);i,j=u//N,u%N;s.p=np.r_[0,np.cumsum(np.bincount(i,minlength=N))].astype('i4');s.nb=j.astype('i4').copy();s.L=np.hypot(*(p[i]-p[j]).T).copy();s.fw=np.clip(C,.05,3.)*s.L
        s.sp=sp;s.view=np.ones(N);s.tide=0.;s.all=0;s.m=np.ones(N,'i4');s.see=False
    def start(s,bed,K=1.,sed=0.,expo=1.):
        N=s.N;s.bed=np.ascontiguousarray(bed,float).copy();s.sed=np.zeros(N)+sed;s.rate=.015*(np.zeros(N)+K)**1.6;s.expo=np.zeros(N)+expo;s.notch=np.zeros(N);s.load=np.zeros(N);s.wear=np.zeros(N);s.book=np.zeros(8)
    def water(s):
        """Sea: below zero and joined to the edge x=0."""
        o=np.zeros(s.N,'u1');st=list(np.flatnonzero((s.bed<0)&(s.xy[:,0]<s.sp)));o[st]=1
        while st:
            i=st.pop()
            for j in s.nb[s.p[i]:s.p[i+1]]:
                if not o[j] and s.bed[j]<0:o[j]=1;st.append(j)
        return o
    def step(s,dt,own=True):
        oc=s.water();ex=s.expo.copy();N=s.N
        if not own:return E.coast13(N,v(s.p),v(s.nb),v(s.L),v(s.A),v(oc),v(ex),v(s.rate),d(0.),d(dt),v(s.notch),v(s.bed),v(s.sed),v(s.load),v(s.wear))
        V=np.ones(N)
        if s.tide>0:
            a=np.empty(N,'u1');L2.awash(N,v(s.p),v(s.nb),v(s.m),v(s.bed),v(s.sed),d(0.),d(s.tide),v(oc),v(a));oc=(oc|a).astype('u1').copy()
        if s.see:                          # waves from the half circle on the side x<0, strongest head on
            df=s.sp;x0,y0=s.xy.min(0)-df/2;nx,ny=(np.ceil(np.ptp(s.xy,axis=0)/df)+1).astype(int);gx,gy=np.meshgrid(x0+(np.arange(nx)+.5)*df,y0+(np.arange(ny)+.5)*df);w=oc[cKDTree(s.xy).query(np.c_[gx.ravel(),gy.ravel()])[1]].copy()
            an=np.arange(32)*2*np.pi/32;S=np.maximum(0,np.cos(an-np.pi))**2;S=np.ascontiguousarray(S/S.sum());sel=np.flatnonzero(oc).astype('i4').copy();L2.view(len(sel),v(sel),v(s.xy),v(np.zeros(len(sel),'i4')),v(S),32,v(an),int(nx),int(ny),d(x0),d(y0),d(df),v(w),d(df),d(60.),v(V))
        s.V=V;return L2.coast_open(N,v(s.p),v(s.nb),v(s.L),v(s.fw),v(s.A),v(s.m),v(oc),v(ex),v(V),v(s.rate),d(0.),d(dt),d(s.tide),s.all,v(s.notch),v(s.bed),v(s.sed),v(s.load),v(s.wear),v(s.book))
def fields(q):return [q.bed,q.sed,q.notch,q.load,q.wear]
# 1  with the switches off the engine's result comes out to the last digit, on ordinary and on finer points
for sp,m in((20.,1),(5.,4)):
    a,b=Patch(600,400,sp),Patch(600,400,sp);r=np.random.default_rng(3);bed=np.where(a.xy[:,0]<150,-6.,12.)+r.normal(0,1,a.N);K=np.exp(r.normal(0,.8,a.N));sed=np.maximum(0,r.normal(0,1,a.N))
    for q in(a,b):q.start(bed,K,sed);q.m[:]=m
    for t in range(12):x=a.step(500.,False);y=b.step(500.)
    assert np.isclose(x,y,rtol=1e-12) and all(np.allclose(i,j,rtol=1e-12,atol=1e-9) for i,j in zip(fields(a),fields(b)));print('1  same as the engine to 12 digits at %g m: cut %.0f m3'%(sp,b.wear@b.A))
# 2  a straight cliff goes back as fast at every spacing
print('2  straight cliff, 20 m high, 6,000 years, no shelter: metres of retreat (engine / finer rules without tide)')
for sp,m in((18.46,1),(5.,4),(2.,10)):
    out=[]
    for own in(0,1):
        q=Patch(400,300 if sp>3 else 160,sp);q.start(np.where(q.xy[:,0]<100,-8.,20.));q.m[:]=m;q.all=own;q.see=bool(own);A0=q.A[q.bed>0].sum();h=300 if sp>3 else 160
        for t in range(12):q.step(500.,bool(own))
        out.append((A0-q.A[q.bed>0].sum())/h)
    print('   %5.2f m: %.1f / %.1f'%(sp,*out))
# 3  a lone rock 20 m wide goes faster than a cliff, because it is cut from every side that gets waves
for sp,m in((5.,4),(2.,10)):
    out=[]
    for own in(0,1):
        q=Patch(300,200,sp);r=np.hypot(q.xy[:,0]-150,q.xy[:,1]-100);q.start(np.where(r<10,12.,-5.));q.m[:]=m;q.all=own;q.see=bool(own);t=0
        while (q.bed>0).any() and t<2e4:q.step(100.,bool(own));t+=100
        out.append(t)
    print('3  lone rock 20 m wide at %g m points stands %d years with the engine, %d with the finer rules; a cliff goes back 20 m in about %d'%(sp,*out,20/.015/.95))
# 4  the foot of a cliff lies at high tide and a ledge slopes down from it
for sp,m in((5.,4),(2.,10)):
    q=Patch(400,160,sp);q.start(np.where(q.xy[:,0]<100,-8.,20.));q.m[:]=m;q.all=1;q.see=True;q.tide=1.;V0=q.bed@q.A
    for t in range(16):q.step(500.)
    x=q.xy[:,0];cl=q.bed>5;front=x[cl].min();l=(q.bed>-.6)&(q.bed<=1.)&(x<front+30);dV=V0-q.bed@q.A
    g=np.polyfit(x[l],q.bed[l],1)[0];print('4  %g m points: cliff back %.0f m, ledge between low and high tide %.0f m wide on average, slope %.3f (the engine wears rock under water at 0.06 of the speed waves cut it), rock cut %.0f m3, handed on %.0f m3'%(sp,front-100,q.A[l].sum()/160,g,dV,q.load.sum()));assert abs(dV-q.load.sum())<1e-6*dV and abs(q.wear@q.A-dV)<1e-6*dV
# 5  waves lose their way into a narrow inlet
for sp,m in((5.,4),(2.,10)):
    q=Patch(400,200,sp);inl=(np.abs(q.xy[:,1]-100)<5)&(q.xy[:,0]<220);q.start(np.where((q.xy[:,0]<120)|inl,-5.,20.));q.m[:]=m;q.all=1;q.see=True;q.step(1.);y=np.abs(q.xy[:,1]-100)<4;f=lambda a,b:q.V[y&(q.xy[:,0]>a)&(q.xy[:,0]<b)&(q.bed<0)].mean()
    o=q.V[(q.xy[:,0]>120-2.2*sp)&(q.xy[:,0]<120)&(np.abs(q.xy[:,1]-100)>40)].mean();print('5  %g m points, inlet 10 m wide: waves at a straight shore %.2f, 20 m in %.2f, 50 m in %.2f, 90 m in %.2f of the full strength'%(sp,o,f(135,145),f(165,175),f(205,215)))
print('all shore checks done')
