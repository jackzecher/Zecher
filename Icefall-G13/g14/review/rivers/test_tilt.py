"""A winding river in loose ground, its flood working the bed again and again: does the bed tilt as measured in real bends, does the river keep its width, is the volume kept?"""
import sys,ctypes as ct,numpy as np
from scipy.spatial import Delaunay
B=sys.argv[1];land=ct.CDLL(B+'/build/engine/rivers.so');d=ct.c_double;v=lambda a:a.ctypes.data_as(ct.c_void_p);YEAR=3.156e7
land.bend_bed.restype=d;land.level_bed.restype=d
def go(sp,Q=1.,lam=400.,amp=50.,tilt=1,turns=12):
    g=np.random.default_rng(5);nx,ny=int(1700/sp),int(300/sp);p=(np.indices((ny,nx)).reshape(2,-1).T+.5+g.uniform(-.35,.35,(nx*ny,2)))*sp;p=p[:,::-1].copy();p[:,1]-=150;T=Delaunay(p).simplices;e=np.unique(np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[0,2]]]),1),axis=0);N=len(p)
    a,b=np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]];o=np.lexsort((b,a));a,b=a[o],b[o];P=np.searchsorted(a,np.arange(N+1)).astype('i4');nb=b.astype('i4').copy();L=np.hypot(*(p[a]-p[b]).T).copy();A=np.full(N,sp*sp)
    X,Y=p.T;k=2*np.pi/lam;yc=amp*np.sin(k*X);c=amp*k*np.cos(k*X);n=(Y-yc)/np.sqrt(1+c*c);curv=-amp*k*k*np.sin(k*X)/(1+c*c)**1.5;half=.5*4*np.sqrt(50*Q)                       # n: distance to the left of the middle line (flow runs towards falling X, so left is towards -n)
    len_=np.concatenate([[0],np.cumsum(np.hypot(np.diff(np.linspace(0,1700,3401)),np.diff(amp*np.sin(k*np.linspace(0,1700,3401)))))]);s=np.interp(X,np.linspace(0,1700,3401),len_);bed=.004*s+np.where(np.abs(n)>half,3.,0)+.02*np.minimum(np.abs(n),60);sed=np.full(N,20.);b0=bed.copy()
    rim=(X<1.5*sp).astype('u1');m=np.full(N,int(round(18.4615/sp)),'i4');oc=np.empty(N,'u1');w=np.empty(N);rec=np.empty(N,'i4');ln=np.empty(N);od=np.empty(N,'i4');ice=np.zeros(N);src=np.full(N,1.);i0=np.argmin(np.hypot(X-1690,Y-amp*np.sin(k*1690)));src[i0]=Q*YEAR;q=np.empty(N);bk=np.zeros(2);V0=(bed*A).sum()
    for t in range(turns):
        land.route(N,v(P),v(nb),v(L),v(bed),v(ice),v(rim),d(0.),v(oc),v(w),v(rec),v(ln),v(od));land.accum(N,v(rec),v(od),v(src),v(q));md=np.zeros(N,'u1');md[(w-bed>.05)&(oc==0)]=2;ponds=int((md==2).sum())
        load=np.zeros(N);fb=np.zeros(8);none=np.zeros(N);flog=np.zeros(6);gs=np.zeros(N);gs[i0]=4e-6*(Q*YEAR)**1.5*.004                         # the river itself: wear and sediment, fed with what it can carry at the slope of its valley
        if tilt:pool=land.pools13(N,v(od),v(rec),v(ln),v(A),v(oc),v(md),v(w),v(q),v(bed),v(m))
        land.fluvial13(N,v(rec),v(ln),v(od),v(A),v(oc),v(md),v(w),v(q),v(np.full(N,1e-6)),v(np.full(N,2.4e-5)),d(4e-6),v(np.full(N,2e4)),d(.5),d(400.),v(none),v(gs),d(1200.),v(bed),v(sed),v(load),v(fb),v(P),v(nb),v(L),v(none.copy()),v(none.copy()),v(none.copy()),v(none.copy()),v(flog))
        if tilt:
            sl=np.empty(N);land.flood_slope(N,v(ln),v(rec),v(oc),v(md),v(q),v(bed),v(m),d(3.156e4),v(sl));belt=np.empty(N,'i4')
            land.belts_bend(N,v(P),v(nb),v(p),v(A),v(L),v(rec),v(ln),v(oc),v(md),v(q),v(bed),v(m),d(3.156e4),v(sl),v(belt));qq=q.copy();u=belt>=0;qq[u]=q[belt[u]];land.bend_bed(N,v(p),v(A),v(rec),v(ln),v(od),v(oc),v(md),v(qq),v(belt),v(m),d(3.156e4),v(sl),v(bed),v(sed),v(bk))
        else:
            belt=np.empty(N,'i4');land.belts(N,v(P),v(nb),v(p),v(L),v(rec),v(ln),v(oc),v(md),v(q),v(bed),v(m),d(3.156e4),v(belt));land.level_bed(N,v(A),v(belt),v(bed),v(sed));pool=0
    H=(.043*50*Q/(2*half*np.sqrt(.004)))**.6;ell=H**(4/3)/(2*9.81*.043**2);xs=np.linspace(0,1700,3401);cs=-amp*k*k*np.sin(k*xs)/(1+(amp*k*np.cos(k*xs))**2)**1.5;ds=np.gradient(len_)                                  # the bends upstream (towards larger X), fading over h / 2 Cf
    lg=np.array([(cs[i:]*np.exp(-(len_[i:]-len_[i])/ell)*ds[i:]).sum()/(np.exp(-(len_[i:]-len_[i])/ell)*ds[i:]).sum() for i in range(len(xs))]);curv=np.interp(X,xs,lg)
    line=(q>.3*Q*YEAR)&(X>200)&(X<1500);inb=((belt>=0)|line)&(X>200)&(X<1500);apex=np.abs(curv)>.8*np.abs(curv).max();z=bed-.004*s;f=apex&inb
    inner=np.sign(curv)*n                                                            # distance from the middle towards the inside of the bend
    fit=np.polyfit(inner[f],z[f],1)[0];R=1/np.abs(curv[f]).mean();km=np.interp(1500,np.linspace(0,1700,3401),len_)-np.interp(200,np.linspace(0,1700,3401),len_)
    return dict(slope=fit,expect=2.89*H/R,width=inb.sum()*sp*sp/km,need=2*half,thalweg=inner[line&apex].mean(),relief=np.percentile(z[f],95)-np.percentile(z[f],5),dV=((bed*A).sum()-V0)/A.sum(),ponds=ponds,pool=pool)
for sp,tilt in((4.615,0),(4.615,1),(1.846,0),(1.846,1)):
    o=go(sp,tilt=tilt);print('%.0f m points, %s: rises towards the inside by %.4f (measured rivers %.4f), stream line %+.1f m towards the inside, relief across the bed %.2f m, bed %.1f m wide (flood needs %.1f), volume kept to %.0e m, %d ponded points of which %d pools'%(sp,'tilted' if tilt else 'level ',o['slope'],o['expect'],o['thalweg'],o['relief'],o['width'],o['need'],o['dV'],o['ponds'],o['pool']))
