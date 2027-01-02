"""A nearly straight river in loose ground, run through the same code as an island: do bends grow, and how long are they? Theory (equation 2 of Schwenk and others 2015): the fastest have 2 pi x h / 2 Cf / sqrt(sqrt(gain) - 1). Real rivers: 10 to 14 widths."""
import sys,types,ctypes as ct,numpy as np
from scipy.spatial import Delaunay
B=sys.argv[1];land=ct.CDLL(B+'/build/engine/land.so');d=ct.c_double;v=lambda a:a.ctypes.data_as(ct.c_void_p);YEAR=3.156e7
for f in('bend_bed','level_bed','lateral_mix'):getattr(land,f).restype=d
form=types.ModuleType('form');form.lib=land;sys.modules['form']=form;sys.path.insert(0,B+'/build/engine');import river
river.setup([x for x in __import__('glob').glob(B+'/c7/*.so')][0])
def go(sp,rules,Q=1.,turns=55,seed=5,Lx=3600.,Ly=700.,keep=(),grade=.004,wobble=2.):
    g=np.random.default_rng(seed);nx,ny=int(Lx/sp),int(Ly/sp);p=(np.indices((ny,nx)).reshape(2,-1).T+.5+g.uniform(-.35,.35,(nx*ny,2)))*sp;p=p[:,::-1].copy();p[:,1]-=Ly/2;T=Delaunay(p).simplices;e=np.unique(np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[0,2]]]),1),axis=0);N=len(p)
    a,b=np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]];o=np.lexsort((b,a));a,b=a[o],b[o];P=np.searchsorted(a,np.arange(N+1)).astype('i4');nb=b.astype('i4').copy();L=np.hypot(*(p[a]-p[b]).T).copy();A=np.full(N,sp*sp);X,Y=p.T;half=.5*4*np.sqrt(50*Q)
    xs=np.arange(0,Lx,10.);wob=np.convolve(g.normal(0,1,len(xs)+40),np.exp(-.5*(np.arange(-20,21)/2.)**2),'valid')[:len(xs)];wob*=wobble/wob.std();yc=np.interp(X,xs,wob)                # a middle line that wanders by 2 m
    bed=grade*X+np.where(np.abs(Y-yc)>half,2.,0)+.002*np.abs(Y);sed=np.full(N,20.);rim=(X<1.5*sp).astype('u1');m=np.full(N,int(round(18.4615/sp)),'i4');ice=np.zeros(N);i0=np.argmin(np.hypot(X-(Lx-12),Y-np.interp(Lx-12,xs,wob)));src=np.full(N,1e-3);src[i0]=Q*YEAR;acc=np.zeros(N);vol=np.zeros(N);none=np.zeros(N);Ks=np.full(N,2.4e-5);Kr=np.full(N,1e-6);snap=[];lev=[]
    M=types.SimpleNamespace(p=P,nb=nb,xy=p,area=A,L=L,m=m,N=N,sq=types.SimpleNamespace());s=types.SimpleNamespace(f=dict(bed=bed,sed=sed),mesh=M,seed=seed,step=0,t=0.);river.OPT=rules;dt=400.
    for t in range(turns):
        oc=np.empty(N,'u1');w=np.empty(N);rec=np.empty(N,'i4');ln=np.empty(N);od=np.empty(N,'i4');q=np.empty(N);s.step=t;bed[(rim==0)&(bed<.01)]=.01                                       # the mouth stays where it is
        land.route(N,v(P),v(nb),v(L),v(bed),v(ice),v(rim),d(0.),v(oc),v(w),v(rec),v(ln),v(od));land.accum(N,v(rec),v(od),v(src),v(q));md=np.zeros(N,'u1');md[(w-bed>.05)&(oc==0)]=2;river.pools(s,M,rec,ln,od,oc,md,w,q)
        b0=bed.copy();gs=vol/dt;gs[i0]+=4e-6*(Q*YEAR)**1.5*grade;load=np.zeros(N);fb=np.zeros(8);flog=np.zeros(6);vol=np.zeros(N);rv=river.before(s,M,rec,ln,oc,md,w,q,np.full(N,2e4),none.copy(),Ks,od)
        land.fluvial13(N,v(rec),v(ln),v(od),v(rv['A']),v(oc),v(rv['mode']),v(w),v(rv['q']),v(Kr),v(rv['Ks']),d(4e-6),v(np.ascontiguousarray(rv['qc'])),d(.5),d(dt),v(rv['gl']),v(gs),d(1200.),v(rv['bed']),v(rv['sed']),v(load),v(fb),v(P),v(nb),v(L),v(none.copy()),v(none.copy()),v(none.copy()),v(none.copy()),v(flog));river.back(s,M,rv)
        river.after(s,M,rec,ln,oc,md,w,rv,Kr,Ks,.5,dt,vol,od,b0,gs)
        land.lateral_mix(N,v(P),v(nb),v(p),v(L),v(A),v(rec),v(ln),v(oc),v(md),v(np.maximum(q,1e-3)),v(Kr),v(Ks),d(.5),d(1.2e6),d(12.),d(dt),ct.c_uint64(seed*7919+t),v(m),v(acc),v(bed),v(sed),v(vol))
        k=(rv['belt']>=0)|(q>.3*Q*YEAR) if rv['belt'] is not None else q>.3*Q*YEAR;lev.append([float((bed-grade*X)[k&(X>c-300)&(X<c+300)].mean()) for c in(600,1800,3000)])
        if t+1 in keep:snap.append((t+1,bed.copy(),q.copy(),k.copy()))
    land.feel_bends(None);land.long_bends(0);land.wide_land(None,None)
    # the river's line: from the inflow down, evened over one bed width, every 5 m
    i=i0;path=[i]
    while rec[i]!=i and not oc[i]:i=rec[i];path.append(i)
    z=p[path];s=np.r_[0,np.cumsum(np.hypot(*np.diff(z,axis=0).T))];k=np.arange(0,s[-1],5.);x,y=np.interp(k,s,z[:,0]),np.interp(k,s,z[:,1]);n=int(round(4*half/5))|1;w_=np.hanning(2*n+1);w_/=w_.sum();x,y=(np.convolve(np.pad(c,n,'edge'),w_,'valid') for c in(x,y))
    dx,dy=np.gradient(x),np.gradient(y);l=np.hypot(dx,dy);th=np.unwrap(np.arctan2(dy,dx));c=np.gradient(th)/l;c=c[40:-40];f=np.abs(np.fft.rfft((c-c.mean())*np.hanning(len(c))))**2;fr=np.fft.rfftfreq(len(c),5.);top=(fr>1/1200)&(fr<1/40);mean=(f[top]*fr[top]).sum()/f[top].sum();turnings=np.sum(np.diff(np.sign(c))!=0)
    h=(.043*50*Q/(2*half*np.sqrt(grade)))**.6;ell=h**(4/3)/(2*9.81*.043**2);U=50*Q/(2*half*h);G=.5*(U*U/(9.81*h)+3.89)
    return dict(winding=(s[-1]-0)/np.hypot(*(z[-1]-z[0])),wave=1/mean/(2*half),crossings=2*len(c)*5/max(turnings,1)/(2*half),theory=2*np.pi*ell/np.sqrt(np.sqrt(G)-1)/(2*half),swing=np.ptp(y),p=p,bed=bed,q=q,snap=snap,path=path,sp=sp,level=lev)
if __name__=='__main__':
    for sp in((4.615,1.846) if len(sys.argv)<3 else (4.615,)):
        for rules in('wlb','wglb','wglbt','wglbtm'):
            o=go(sp,rules);print('%.0f m points, rules %-6s: bends %.1f bed widths long by their spectrum, %.1f by their crossings (theory for the fastest %.1f, real rivers 10 to 14), winding %.2f, swings over %.0f m, bed %+.2f %+.2f %+.2f m down- to upstream'%(sp,rules,o['wave'],o['crossings'],o['theory'],o['winding'],o['swing'],*o['level'][-1]),flush=True)
