"""River rules for finer points (private test). Letters switch them on one by one:
w  a bed as wide as the flood   f  waterfalls keep their face   s  slides and debris flows drop their load over the ground a 20 m point stands for   d  the debris-flow law as published
l  a stream takes up the same volume of loose ground per metre and year whatever the point spacing. The ordinary rule gives a rate in metres a year over one point, 18.5 m wide when it was set; on a stream one 4.6 m point wide that is a quarter of the volume, and the stream then needs four times the slope to clear its valley. Rock keeps its rate in metres a year. The same for debris flows in loose ground.
h  a stream goes on clearing its bed while soil creeps in and loose banks slide, instead of taking one turn at the start of each 400 to 500 years
b  a river feels its bends over 20 m, or over the width of its bed where that is more, not from one finer point to the next
k  how fast bumps weather and hollows do not is judged over 20 m, as the rule was set, not between neighbouring finer points
c  soil creeps as fast as measured on a wet New Zealand slope for the last 27,000 years: 0.005 m2 a year under forest, 0.003 under ice-age scrub and grass (Almond and others 2008), whatever the rock. The engine uses 0.02 times rock weakness to the power 0.6
t  in a bend the flood leaves the bed tilted, deep outside and a bar inside, by 2.89 x flood depth / bend radius (mean of 45 bends of ten rivers, Suga 1963), instead of level; small ponds in the bed count as its pools
g  the bed is one strip with one load of gravel: the river step moves it as a whole, instead of letting every bed point scour with the full flow and no gravel coming in. Needs w
m  banks wear by the bends the current feels: -C + gain x the bends upstream, fading over h / 2 Cf, about one bed width (Ikeda and others 1981, as in Schwenk and others 2015, equation 2), without the engine's chance part; on narrower streams one draw of chance holds for 20 m. Needs t
r  landslides run out over points 20 m apart, as the rule was made, and their debris is laid on the finer points with a smooth top, hollows first. Between finer points each pass leaves a layer as thin as the points are close, a big slide runs on and on, and the engine drops the rest on one point after 200,000 moves"""
import ctypes as ct,numpy as np
OPT='';QMIN=3.156e4;STEEP=1.;solver=None;note=[]
NATIVE=18.4615
WIDE=[]                                          # keeps the two arrays alive while the compiled code points at them
v=lambda a:a.ctypes.data_as(ct.c_void_p);d=ct.c_double
def setup(path):
    global solver
    solver=ct.CDLL(str(path));import form
    if hasattr(form,'with_rivers'):form.with_rivers(solver)
def wide(b,w):
    import form
    form.lib.wide_land(b,w);solver.wide_solver(b,w)
def before(s,M,rec,ln,ocean,mode,w,Q,qc,gl,Ks,od=None):
    import form;lib=form.lib;f=s.f;N=M.N;q=np.maximum(Q,1e-3);r=dict(q=q,qc=qc,mode=mode,gl=gl,Ks=Ks,belt=None,front=None,sed0=f['sed'].copy(),phi=np.ones(N),A=M.area,bed=f['bed'],sed=f['sed'],strip=None)
    if getattr(M,'sq',None) is None or not OPT:return r
    lib.long_bends(int('b' in OPT));lib.feel_bends(None)
    if 'w' in OPT:
        b=np.empty(N,'i4')
        if 't' in OPT or 'g' in OPT:r['sl']=np.empty(N);lib.flood_slope(N,v(ln),v(rec),v(ocean),v(mode),v(q),v(f['bed']),v(M.m),d(QMIN),v(r['sl']))
        if 't' in OPT:
            n=lib.belts_bend(N,v(M.p),v(M.nb),v(M.xy),v(M.area),v(M.L),v(rec),v(ln),v(ocean),v(mode),v(q),v(f['bed']),v(M.m),d(QMIN),v(r['sl']),v(b))
            if 'm' in OPT:r['feel']=np.zeros((N,6));lib.bend_feel(N,v(M.xy),v(M.area),v(rec),v(ln),v(od),v(ocean),v(mode),v(q),v(f['bed']),v(b),v(M.m),d(QMIN),v(r['sl']),ct.c_uint64(s.seed*6007+s.step),v(r['feel']));WIDE[2:]=[r['feel']];lib.feel_bends(v(r['feel']))
        else:n=lib.belts(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(rec),v(ln),v(ocean),v(mode),v(q),v(f['bed']),v(M.m),d(QMIN),v(b))
        k=b>=0;r['q']=q.copy();r['q'][k]=q[b[k]];r['qc']=np.ascontiguousarray(qc).copy();r['qc'][k]=r['qc'][b[k]]
        wide_=np.zeros(N);has=np.zeros(N,bool);has[b[k]]=True;wide_[has]=2*14.142135623730951*np.sqrt(q[has]/3.156e7);r['belt']=b;r['beds']=n;WIDE[:2]=[b,wide_];wide(v(b),v(wide_))
    if 'l' in OPT:r['phi']=np.where(M.m>1,NATIVE/bedwidth(M,rec,ln,r['belt']),1.);r['Ks']=np.ascontiguousarray(Ks*r['phi'])
    if 'f' in OPT:
        a=np.empty(N,'u1');lib.fronts(N,v(rec),v(ln),v(ocean),v(mode),v(w),v(r['q']),v(f['bed']),v(M.m),d(QMIN),d(STEEP),v(a));r['front']=a;r['mode']=np.where(a>0,1,mode).astype('u1').copy();r['gl']=np.where(a>0,0.,gl).copy()
    if 'g' in OPT and r['belt'] is not None:
        b=r['belt'];ls=np.empty(N,'u1');B,S,AE=np.empty(N),np.empty(N),np.empty(N);lib.bed_means(N,v(M.xy),v(M.area),v(rec),v(ln),v(ocean),v(mode),v(q),v(b),v(M.m),d(QMIN),v(r['sl']),v(f['bed']),v(f['sed']),v(ls),v(B),v(S),v(AE))
        k=(b>=0);k[k]=ls[b[k]]>0;md=r['mode'].copy();md[k]=1;gl_=np.ascontiguousarray(r['gl']).copy();gl_[k]=0;r.update(A=AE,bed=B,sed=S,mode=md,gl=gl_,strip=(ls>0,k,B.copy(),S.copy()))
    return r
def back(s,M,r):
    """What the river step did to the strips of bed, given to every point of them."""
    if r['strip'] is None:return
    ls,k,B,S=r['strip'];f=s.f;dh=r['bed']-B;ds=r['sed']-S;dh[k]=dh[r['belt'][k]];g=ls|k;f['bed']+=dh;f['sed'][:]=np.where(g,np.maximum(0,f['sed']+dh),np.maximum(0,f['sed']+ds))
def pools(s,M,rec,ln,od,ocean,mode,w,Q):
    if getattr(M,'sq',None) is None or 't' not in OPT:return
    import form;s.pool_points=int(form.lib.pools13(M.N,v(od),v(rec),v(ln),v(M.area),v(ocean),v(mode),v(w),v(np.maximum(Q,1e-3)),v(s.f['bed']),v(M.m)))
def bedwidth(M,rec,ln,belt):
    """Width of bed each stream point works, m: its own point and the bed points that belong to it, over the length of stream, evened over three links."""
    s=NATIVE/np.maximum(M.m,1);A=M.area.copy()
    if belt is not None:k=belt>=0;A=A+np.bincount(belt[k],M.area[k],M.N)
    L=ln.copy();a=A*(ln>0);
    for _ in range(3):a=.5*(a+a[rec]);L=.5*(L+L[rec])
    W=np.maximum(np.where(L>0,a/np.maximum(L,1e-9),s),s)
    if belt is not None:W[k]=W[belt[k]]
    return np.where(M.m>1,W,NATIVE)
def after(s,M,rec,ln,ocean,mode,w,r,Kr,Ks,m,dt,vol,od,b0,gs):
    import form;lib=form.lib;f=s.f;N=M.N;A=M.area;e={}
    if 'h' in OPT and getattr(M,'sq',None) is not None:r['src']=gs+(b0-f['bed'])*A/dt;r['took']=np.clip(b0-f['bed'],0,r['sed0']);r['od']=od
    if r['belt'] is not None:
        if 't' in OPT:k=np.zeros(2);e['levelled_m3']=lib.bend_bed(N,v(M.xy),v(A),v(rec),v(ln),v(od),v(ocean),v(mode),v(np.ascontiguousarray(r['q'])),v(r['belt']),v(M.m),d(QMIN),v(r['sl']),v(f['bed']),v(f['sed']),v(k));e.update(slices_tilted=int(k[0]),highest_bar_m=float(k[1]),pool_points=getattr(s,'pool_points',0))
        else:e['levelled_m3']=lib.level_bed(N,v(A),v(r['belt']),v(f['bed']),v(f['sed']))
        e['bed_points']=int(r['beds'])
    r['after']=(s,rec,ln,ocean,mode,w,Kr,Ks,m,dt,vol,e)
    note.append([float(s.t+dt),e])
def spread(M,ocean,mode,vol,was):
    """Loads that slides and debris flows dropped this step lie evenly over the ground one 20 m point stands for, not on one finer point."""
    sq=getattr(M,'sq',None)
    if sq is None or 's' not in OPT:return vol
    k=sq.many;o=sq.own[k];n=sq.M.N;dv=(vol-was)[k];ok=M.area[k]*((ocean[k]==0)&(mode[k]!=1));a=np.bincount(o,ok,n);V=np.bincount(o,dv,n);out=vol.copy();g=a[o]>0;out[k[g]]=was[k[g]]+ok[g]*(V[o]/np.maximum(a[o],1e-300))[g];return out
def debris(M,k,ua,head,ref,pw):
    """E = k S^6 (A/2 ha)^0.15 from about a hectare up, as published (McGuire and others 2023, Struble and others 2023), on the finer points. The engine's own law uses (A/10 ha)^1 from 6 ha up."""
    if getattr(M,'sq',None) is None or 'd' not in OPT:return k
    a=M.area;x=np.maximum(ua-a,0);old=(ua/ref)**pw*-np.expm1(-(x/head)**2);new=(ua/2e4)**.15*-np.expm1(-(x/1e4)**2);return np.ascontiguousarray(np.where(M.m>1,k*new/np.maximum(old,1e-30),k))
def chutes(lib,r,N,*x):
    """The engine's debris flows; with l, their loose part works the same volume per metre of channel at every spacing."""
    sed=ct.cast(x[11],ct.POINTER(d))
    if r['belt'] is None and not OPT:return lib.chutes(N,*x)
    r['kd']=np.array((d*N).from_address(x[7].value));r['ua']=np.array((d*N).from_address(x[4].value));r['A']=np.array((d*N).from_address(x[3].value));r['head'],r['dref'],r['dpw']=[y.value for y in x[13:16]]
    s=np.ctypeslib.as_array((d*N).from_address(x[10].value));b=s.copy();z=lib.chutes_more(N,*x,v(r['phi']),v(r['front']) if r['front'] is not None and 'd' in OPT else None) if 'l' in OPT or 'd' in OPT else lib.chutes(N,*x);r['tookd']=b-s
    if r['front'] is not None:
        isl,rec,ln,ocean,mode,w,Kr,Ks,m,dt,vol,e=r['after'];f=isl.f;M=isl.mesh;A=M.area;dv=None
        if 'd' in OPT:dv=r['kd']*(r['ua']/r['dref'])**r['dpw']*-np.expm1(-(np.maximum(r['ua']-A,0)/r['head'])**2);dv=np.ascontiguousarray(dv)
        b=np.zeros(8);h0=int((r['front']>0).sum());lib.retreat(N,v(rec),v(ln),v(A),v(ocean),v(mode),v(w),v(r['q']),v(np.ascontiguousarray(r['qc'])),v(Kr),v(Ks),d(m),d(dt),v(M.m),d(QMIN),d(STEEP),v(r['front']),v(f.setdefault('lip',np.zeros(N))),v(f['bed']),v(f['sed']),v(vol),v(b),v(dv) if dv is not None else None);e.update(fronts=h0,left=int(b[1]),fallen_m3=b[2],walked_m=b[3],substeps=int(b[4]),lip_worn_m3=b[5])
    return z
def soil(M,D,veg):
    return D if getattr(M,'sq',None) is None or 'c' not in OPT else np.ascontiguousarray(np.where(M.m>1,.003+.002*veg,D))
HELD={};quick=None
def hold(s,M,rec,ln,ocean,mode,w,r,m,Kt,dt):
    HELD.clear()
    if getattr(M,'sq',None) is None or 'h' not in OPT:return
    import form;lib=form.lib;f=s.f;N=M.N;A=M.area;e0,a=np.zeros(N),np.zeros(N);kd=r['kd']*(r['ua']/r['dref'])**r['dpw']*-np.expm1(-((r['ua']-A)/r['head'])**2);kd[r['ua']<=A]=0
    lib.spare(N,v(r['od']),v(rec),v(ln),v(A),v(ocean),v(mode),v(w),v(np.ascontiguousarray(r['q'])),v(np.ascontiguousarray(r['qc'])),v(np.ascontiguousarray(r['Ks'])),d(Kt),d(m),d(dt),v(M.m),v(r['src']),v(r['took']),v(kd),v(r['phi']),v(r['tookd']),v(f['bed']),v(e0),v(a))
    HELD.update(ref=f['bed'].copy(),e0=e0,a=a,carried=np.zeros(N));HELD['rec']=rec;HELD['od']=r['od'];quick.creep_streams(v(HELD['ref']),v(e0),v(a),v(HELD['carried']),v(rec))
def sweep(s,M,dt):
    if not HELD:return
    import form;lib=form.lib;f=s.f;c=HELD['carried'];x=c.sum();quick.creep_streams(None,None,None,None,None);y=lib.clear_beds(M.N,v(HELD['od']),v(HELD['rec']),v(M.area),d(dt),v(HELD['ref']),v(HELD['e0']),v(HELD['a']),v(c),v(f['bed']),v(f['sed']));f['pend']+=c/M.area;note[-1][1].update(crept_in_m3=x,slid_in_m3=y) if note else None;HELD.clear()
def slides(lib,s,M,N,*x):
    sq=getattr(M,'sq',None)
    if sq is None or 'r' not in OPT:return lib.slides(N,*x)
    C=sq.M;n=C.N;A,H,oni,ua,bed,sed=[np.ctypeslib.as_array((d*N).from_address(x[k].value)) for k in(4,15,16,17,18,19)]
    if not hasattr(sq,'mem'):o=np.argsort(sq.own,kind='stable').astype('i4');sq.mem=(sq.own.astype('i4'),np.r_[0,np.cumsum(np.bincount(sq.own,minlength=n))].astype('i4'),o)
    own,mp,mb=sq.mem;A2=np.bincount(own,A,n);B=np.bincount(own,A*bed,n)/A2;ice=np.bincount(own,A*H,n)/A2;up=np.zeros(n);np.maximum.at(up,own,ua);V,on=np.zeros(n),np.zeros(n)
    lib.slides_native(n,v(C.p),v(C.nb),v(C.L),v(A2),v(ice),v(up),v(B),v(V),v(on),v(own),v(mp),v(mb));e=lib.slides_far(N,*x);oni+=on[own]*A/A2[own]
    if V.any():at,w=tents(M);y=lay(lib,own,mp,mb,A,A2,B,V,sq.many,at,w,bed,sed);assert abs(y-V.sum())<=1e-6*V.sum(),(y,V.sum())
    if note:note[-1][1].update(slide_debris_m3=float(V.sum()),slides_cut_short=int(lib.slides_over()))
    return e
def lay(lib,own,mp,mb,A,A2,B,V,many,at,w,bed,sed):
    """Debris of V m3 on each 20 m point goes on the finer points under one continuous surface, lowest ground first. The surface runs straight between the 20 m points; its heights there are set so that each of them keeps its own volume."""
    n=len(B);k=many[V[own[many]]>0];j=np.flatnonzero(V[own[many]]>0);at,w,o=at[j],w[j],own[k];C=np.zeros(n);wet=V>0;T=bed.copy()
    for _ in range(8):
        T[k]=((B+C)[at]*w).sum(1);h=T[k]-bed[k];u=h>0;got=np.bincount(o,A[k]*h*u,n);a=np.maximum(np.bincount(o,A[k]*u,n),.25*A2);C[wet]+=((V-got)/a)[wet]
    T[k]=((B+C)[at]*w).sum(1);return lib.lay_debris(n,v(mp),v(mb),v(A),v(T),v(V),v(bed),v(sed))
def tents(M):
    """For every finer point the three 20 m points around it and their weights."""
    sq=M.sq;C=sq.M;k=sq.many
    if not hasattr(sq,'tent'):
        from scipy.spatial import cKDTree
        T=C.tri;t=cKDTree(C.xy[T].mean(1));_,c=t.query(M.xy[k],k=12);best=np.full(len(k),-9.);w=np.zeros((len(k),3));at=np.zeros((len(k),3),int)
        for j in range(c.shape[1]):
            q=T[c[:,j]];a,b,e=C.xy[q[:,0]],C.xy[q[:,1]],C.xy[q[:,2]];D=(b[:,1]-e[:,1])*(a[:,0]-e[:,0])+(e[:,0]-b[:,0])*(a[:,1]-e[:,1]);D=np.where(np.abs(D)<1e-9,1e-9,D);x=M.xy[k];u=((b[:,1]-e[:,1])*(x[:,0]-e[:,0])+(e[:,0]-b[:,0])*(x[:,1]-e[:,1]))/D;s=((e[:,1]-a[:,1])*(x[:,0]-e[:,0])+(a[:,0]-e[:,0])*(x[:,1]-e[:,1]))/D;r=1-u-s;m=np.minimum(np.minimum(u,s),r);g=m>best;best[g]=m[g];w[g]=np.c_[u,s,r][g];at[g]=q[g]
        w=np.clip(w,0,None);sq.tent=(at,w/w.sum(1,keepdims=True))
    return sq.tent
def curve(M,lib,bed,conv):
    """The engine's curvature of the ground, always from points 20 m apart, smoothly in between."""
    sq=getattr(M,'sq',None)
    if sq is None or 'k' not in OPT:return
    C=sq.M;k=sq.many;tents(M)
    if not hasattr(sq,'full'):
        from scipy.spatial import cKDTree
        A=np.bincount(sq.own,M.area,C.N);sq.full=A;sq.none=np.flatnonzero(A<=0);sq.near=cKDTree(C.xy[A>0]).query(C.xy[sq.none])[1] if len(sq.none) else None
    # the height at each 20 m point: a plane through the finer points around it, so that a slope does not read as a bump
    o,A=sq.own,M.area;n=C.N;x,y=(M.xy-C.xy[o]).T;B=lambda q:np.bincount(o,A*q,n);z0=B(bed)/np.maximum(sq.full,1e-9);z=bed-z0[o];s,sx,sy,sxx,sxy,syy,sz,sxz,syz=B(np.ones(M.N)),B(x),B(y),B(x*x),B(x*y),B(y*y),B(z),B(x*z),B(y*z)
    num=np.bincount(o,minlength=n)>=6;G=np.zeros((n,3,3));G[:,0,0]=s;G[:,0,1]=G[:,1,0]=sx;G[:,0,2]=G[:,2,0]=sy;G[:,1,1]=sxx;G[:,1,2]=G[:,2,1]=sxy;G[:,2,2]=syy;G[~num]=np.eye(3);h=np.stack([sz,sxz,syz],1);h[~num]=0;b=z0+np.linalg.solve(G,h[...,None])[:,0,0]
    if len(sq.none):b[sq.none]=b[np.flatnonzero(sq.full>0)[sq.near]]
    c=np.empty(C.N);lib.curvature13(C.N,v(C.p),v(C.nb),v(C.xy),v(b),v(c));at,w=sq.tent;conv[k]=(c[at]*w).sum(1)
