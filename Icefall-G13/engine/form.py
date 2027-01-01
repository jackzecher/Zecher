import numpy as np,ctypes as ct,sys,time,os,json,argparse
from scipy.spatial import Delaunay
from scipy.ndimage import gaussian_filter as gf, map_coordinates as mc, zoom, uniform_filter
from pathlib import Path
import world
P=Path(__file__).resolve().parent; lib=ct.CDLL(str(P/os.environ.get('LANDSO','land.so')))
def v(a): return a.ctypes.data_as(ct.c_void_p)
d=ct.c_double; W=world.W
for f in ('repose','coast13','coast','lateral','slips'): getattr(lib,f).restype=d
MESH=int(__import__('os').environ.get('MESH','0')) # 0 = the released node layout; other values draw a different one for the repeat test
class Mesh:
    def __init__(s,pitch,fine,seed,coarse=480.):
        """Blue-noise nodes. fine: raster mask (240 m) of ground needing the native pitch; spacing doubles outward."""
        r=np.random.default_rng([seed,int(pitch*10),3+MESH]); n=int(W//240); lev=np.full((n,n),coarse)
        from scipy.ndimage import distance_transform_edt as edt
        D=edt(~fine)*240. if fine.any() else np.full((n,n),1e9); lev=np.clip(pitch*(1+D/900.),pitch,coarse)
        pts=[]; 
        for i in range(n):
            for j in range(n):
                k=max(1,int(round(240/lev[i,j]/ .93))); 
                if lev[i,j]>240:
                    if r.random()<(240/lev[i,j])**2: pts.append([[j+r.random(),i+r.random()]])
                    continue
                g=(np.indices((k,k)).reshape(2,-1).T+.5+r.uniform(-.42,.42,(k*k,2)))/k; pts.append(np.c_[g[:,0]+j,g[:,1]+i])
        p=np.vstack(pts)*240.; p=p[(p>10).all(1)&(p<W-10).all(1)]; m=80;e=np.arange(m)/m*W;z=0*e
        rim=np.vstack([np.c_[e,z],np.c_[z+W,e],np.c_[W-e,z+W],np.c_[z,W-e]]); B=len(rim)
        o=np.lexsort((p[:,0],p[:,1]//(pitch*8))); p=np.vstack([rim,p[o]])
        for t in range(3): # two smoothing passes share one triangulation, since points move by a fraction of their spacing
            if t!=1: f0=Delaunay(p).simplices
            f=f0; a,b,c=(p[f[:,q]] for q in range(3)); cr=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
            if t==2:break
            cr=np.abs(cr); A=np.bincount(f.ravel(),np.repeat(cr,3),len(p)); g=(a+b+c)/3
            for q in (0,1): p[B:,q]=(np.bincount(f.ravel(),np.repeat(g[:,q]*cr,3),len(p))/A)[B:]
        f=np.where(cr[:,None]<0,f[:,[0,2,1]],f); keep=np.abs(cr)>1e-6; f=f[keep];cr=np.abs(cr)[keep]
        s.xy=p.copy(); s.tri=f.astype('i4').copy(); s.N=N=len(p); s.area=np.bincount(f.ravel(),np.repeat(cr/6,3),N)
        # edges and Voronoi-type conductances (cotangent weights, clipped)
        a,b,c=(p[f[:,q]] for q in range(3)); I=[];J=[];Wt=[]
        for (q,u,w) in ((0,1,2),(1,2,0),(2,0,1)):
            o_=p[f[:,q]]; e1=p[f[:,u]]-o_; e2=p[f[:,w]]-o_; cot=(e1*e2).sum(1)/cr; I.append(f[:,u]);J.append(f[:,w]);Wt.append(.5*cot)
        I=np.concatenate(I).astype('i8');J=np.concatenate(J).astype('i8');Wt=np.concatenate(Wt); lo,hi=np.minimum(I,J),np.maximum(I,J); key=lo*N+hi
        uq,ix=np.unique(key,return_inverse=True); wt=np.maximum(np.bincount(ix,Wt),.02); i=uq//N;j=uq%N; L=np.hypot(*(p[i]-p[j]).T)
        src=np.r_[i,j];dst=np.r_[j,i];LL=np.r_[L,L];ww=np.r_[wt*L,wt*L]; o=np.lexsort((dst,src))
        s.nb=dst[o].astype('i4').copy(); s.L=LL[o].copy(); s.fw=ww[o].copy(); s.p=np.r_[0,np.cumsum(np.bincount(src,minlength=N))].astype('i4')
        s.rim=np.zeros(N,'u1'); s.rim[:B]=1; s.del_=None
        s.maps={}
    def grid(s,m,q,order=1):
        """Node field -> m x m cell-centre raster"""
        if m not in s.maps:
            t=np.empty(m*m,'i4');a=np.empty(m*m,'f4');b=np.empty(m*m,'f4'); lib.raster(len(s.tri),v(s.tri),v(s.xy),m,d(0),d(0),d(W/m),v(t),v(a),v(b)); s.maps[m]=(t,a,b)
        t,a,b=s.maps[m]; f=s.tri[t]; q=np.asarray(q,'f8'); return (q[f[:,0]]*a+q[f[:,1]]*b+q[f[:,2]]*(1-a-b)).reshape(m,m)
    def node(s,G):
        m=G.shape[0]; G=np.ascontiguousarray(G,'f8'); o=np.empty(s.N); lib.sample(s.N,v(s.xy),m,d(W/m),v(G),v(o)); return o
    def carry(s,o,fields):
        t=Delaunay(o.xy); k=t.find_simplex(s.xy,tol=1e-6); bad=k<0; T=t.transform[k]; b=np.einsum('nij,nj->ni',T[:,:2],s.xy-T[:,2]); b=np.c_[b,1-b.sum(1)]; f=t.simplices[k]
        out={}
        for n,q in fields.items():
            z=(q[f]*b).sum(1); 
            if bad.any():
                from scipy.spatial import cKDTree
                z[bad]=q[cKDTree(o.xy).query(s.xy[bad])[1]]
            out[n]=z
        return out
PAR=dict(Kr=1.0e-6,Ks=2.4e-5,Kt=4e-6,qc=2e6,Dlow=.03,m=.5,Dc=.02,Sc=.95,prod=3.5e-4,Cl=12.,dT=7.5,veg=.6,bare=.5,Kd=1.6e-3,tanphi=1.01,trec=2500.,Aref=3600.,soft=100.,kh=.05,Sdep=.62,Kg=4.0e-7,Gs=2.0,Gd=4.5e-6,kc=600.,wave=.015,Kl=5e4,root=.22,Sriv=.25,crop=.85,Krot=4.,w0=3e-5,R0=15.,conv=.02,head=6e4,dref=1e5,dpw=1.,fnear=.68,cnear=.15,hdeep=150.,qb=5.,qd=20.,fm=.1,Kw=260.,zw=7.,coarse=.42)
def shoreface(M,src,bed,sea,zone,pitch):
    """Height that waves hold sand up to, as a potential. Waves push sand landward as well as stirring it, so a sandy shore keeps a hollow profile, depth = 0.11 x^(2/3) for medium sand (Dean 1977),
    and a beach face rising about 1 in 20. Sand moves only as far as its slope departs from that. Up to generation 11 every beach was slowly spread flat."""
    # Distance is taken from a shoreline smoothed over about 40 m, because swash and refraction do not follow single nodes.
    from scipy.spatial import cKDTree
    N=M.N; q=(bed>=sea).astype(float); a=.5/np.diff(M.p)
    for _ in range(4): q=.5*q+a*np.bincount(src,q[M.nb],N)
    q-=.5; e=np.flatnonzero((q[src]<0)&(q[M.nb]>=0)); pot=np.zeros(N); k=np.flatnonzero(zone)
    if len(e) and len(k):
        i,j=src[e],M.nb[e]; w=(q[i]/(q[i]-q[j]))[:,None]; x=cKDTree(M.xy[i]+(M.xy[j]-M.xy[i])*w).query(M.xy[k])[0]; pot[k]=np.where(q[k]<0,.11*np.minimum(x,1500.)**(2/3),-.05*np.minimum(x,60.))
    return pot
class Island:
    def __init__(s,seed,out,par=None,level=1.,log=True):
        s.seed=seed;s.geo=world.Geology(seed);s.cl=world.Climate(level=level);s.level=level;s.par={**PAR,**(par or {})};s.out=Path(out);s.out.mkdir(parents=True,exist_ok=True)
        s.led=[];s.snap={};s.t=None;s.step=0;s.H=None;s.log=open(s.out/'run.log','a') if log else None
    def say(s,*a):
        print(*a,flush=True); 
        if s.log: print(*a,file=s.log,flush=True)
    def start(s,pitch,t):
        n=160; y,x=(np.indices((n,n))+.5)*240; s.mesh=M=Mesh(pitch,np.hypot(x-world.C,y-world.C)<11800,s.seed); s.g=s.geo.at(M.xy); s.t=t
        s.f=dict(bed=s.g['z0'].copy(),sed=np.zeros(M.N),cum=np.zeros(M.N),notch=np.zeros(M.N),wear=np.zeros(M.N),slid=np.zeros(M.N),glac=np.zeros(M.N),marine=np.zeros(M.N),scar=np.zeros(M.N),icemax=np.zeros(M.N),river=np.zeros(M.N))
        s.H=None
    def remesh(s,pitch):
        o=s.mesh; b=o.grid(160,s.f['bed']); from scipy.ndimage import maximum_filter
        M=Mesh(pitch,maximum_filter(b,5)>(-30 if pitch<40 else -90),s.seed); v0=(s.f['bed']*o.area).sum(); from conservative import transfer; s.f=transfer(M,o,s.f); s.f['sed']=np.maximum(s.f['sed'],0); s.mesh=M; s.g=s.geo.at(M.xy); s.rainN=None
        s.remesh_dv=getattr(s,'remesh_dv',[])+[(pitch,float((s.f['bed']*M.area).sum()-v0))]; s.say('remesh',pitch,M.N,'mean height change (m)',((s.f['bed']*M.area).sum()-v0)/W**2)
    def ice(s,dt,cold,sea):
        q=s.par;M=s.mesh; m=240 if s.pitch>100 else 320 if s.pitch>45 else 480; dx=W/m; b=M.grid(m,s.f['bed']); 
        if s.H is None or s.H.shape[0]!=m: s.H=np.zeros((m,m)) if s.H is None else np.maximum(zoom(s.H,m/s.H.shape[0],order=1),0)
        P=zoom(s.R,m/160,order=1)*(1-.2*cold); dT=-q['dT']*cold**.8+(2.5 if s.t<-2.7e6 else 0.); H=s.H.copy()
        if (world.massbalance(P,b,dT).max()<=.05) and H.max()<=1: s.H[:]=0; return None
        us=np.zeros((m,m));bk=np.zeros(8)
        yrs=float(np.clip(dt,200,400)) if s.pitch<45 else 250.; step=50.   # ice responds in centuries, so each landscape step uses the ice shape reached after up to 400 years from the last one; its cutting rate then holds for the whole step
        z=b+H; s0=np.ascontiguousarray(world.snowfall(P,z,dT)); sn=np.empty((m,m)); lib.shed(m,d(dx),v(z),v(s0),v(sn)); up=sn*world.snowfall(P,z+60,dT)/np.maximum(s0,1e-9)
        M1=world.massbalance(P,z,dT,sn); dM=(world.massbalance(P,z+60,dT,up)-M1)/60.; dM=np.minimum(dM,.02); M0=M1-dM*H
        lib.glacier(m,d(dx),v(b),v(M0),v(np.ascontiguousarray(dM)),v(np.ascontiguousarray(sn/.9)),d(yrs),d(step),d(sea),d(q['Gd']),d(q['Gs']),d(q['kc']),v(H),v(us),v(bk),400)
        s.H=H; s.icebook=bk; s.us=gf(us,150/dx); return True  # ice pulls and pushes on itself over one to three thicknesses (Kamb and Echelmeyer 1986), so sliding speed is averaged over about 150 m; at 60 m the ice grid printed itself on narrow valley floors
    def budget(s,dt,sea,cold,H,ocean,commit=True):
        M=s.mesh;f=s.f;N=M.N
        # Store end states across geologic steps. A map inspection never debits twice.
        for name in ('gw','iceprev','drought','wtdepth','overbank','floodfreq','floodage','peakice'):
            if name not in f:f[name]=np.zeros(N)
        storage=f['gw'] if commit else f['gw'].copy()
        iceprev=f['iceprev'] if commit else H.copy()
        run,fast=np.empty(N),np.empty(N);book=np.zeros(9)
        lib.yield13(N,v(M.area),v(s.rainN),v(f['bed']),v(f['sed']),v(H),v(ocean),d(sea),d(cold),d(dt),v(storage),v(iceprev),v(run),v(f['drought']),v(fast),v(book),v(M.p),v(M.nb))
        return run,fast,book
    def advance(s,dt,ice=True):
        q=s.par;M=s.mesh;f=s.f;N=M.N;A=M.area; t0=s.t;t1=s.t+dt; sea=world.sealevel(t1); cold=world.cold(t1); bk=np.zeros(8); v0=(f['bed']*A).sum()
        up=s.geo.rate(s.g,t0,t1)*dt; f['bed']+=up;f['cum']+=up; vin=(up*A).sum()
        if s.step%4==0 or getattr(s,'rainN',None) is None: s.R=s.cl.rain(M.grid(160,f['bed'])-sea); s.rainN=M.node(s.R)
        H=None
        if ice and s.ice(dt,cold,sea): H=np.maximum(M.node(s.H),0); H[H<1]=0
        if H is None:H=np.zeros(N)
        f['icemax']=np.maximum(f['icemax']*np.exp(-dt/4e4),H)
        ocean=np.empty(N,'u1');w=np.empty(N);rec=np.empty(N,'i4');ln=np.empty(N);od=np.empty(N,'i4')
        n=lib.route(N,v(M.p),v(M.nb),v(M.L),v(f['bed']),v(H),v(M.rim),d(sea),v(ocean),v(w),v(rec),v(ln),v(od)); assert n==N
        run,fast,wb=s.budget(dt,sea,cold,H,ocean); f['peakice']=np.maximum(f['peakice'],H); Q=np.empty(N); lib.accum(N,v(rec),v(od),v(run*A*(ocean==0)),v(Q))
        quick=np.empty(N);lib.accum(N,v(rec),v(od),v(fast*A*(ocean==0)),v(quick))
        K,coh,cover=s.geo.rock(s.g,f['bed'],f['cum'])
        # Old gentle ground is rotted to metres or tens of metres. Rot gains about 0.03 mm a year on fresh rock (measured fronts: 0.002 to 0.022 in the tropics, Braun and others 2012; more in wet, cracked rock)
        # and is lost with whatever rock is worn off above it, so it gathers only where wear is slower: plains and low hills, never the mountains. Rotted rock cuts like a soft one (4 times sound gneiss),
        # for rivers, their banks and the sea alike. Up to trial c8 the oldest lowlands were as hard as a fresh cliff: valley floors stayed narrow and sheltered bluffs kept every tooth.
        rt=f.setdefault('rot',np.zeros(N)); g_=1-np.exp(-rt/4.); K=K*(1-g_)+g_*np.maximum(K,q['Krot']); rs0=f['bed']-f['sed']-f['cum']
        # forest and scrub hold soil and banks. Treeline follows temperature, so full-glacial slopes are open (post-glacial sediment decline).
        dT=-q['dT']*cold**.8+(2.5 if s.t<-2.7e6 else 0.); veg=1/(1+np.exp(np.clip((f['bed']-sea-960-dT/.0062)/70.,-40,40)))*np.clip(s.rainN/1.2,0,1)
        # Above and beyond the trees, tussock and scrub cover the ground for about 600 m more. In ice ages that is what grew on the lowlands (glacial pollen: grassland and shrubland, not bare rock).
        # It binds soil, but less than forest: 0.6 of the effect (assumed). Steep rock faces hold neither.
        low=1/(1+np.exp(np.clip((f['bed']-sea-1560-dT/.0062)/90.,-40,40))); veg=np.maximum(veg,.6*low*np.clip(s.rainN/1.2,0,1)); hold=1-q['veg']*veg
        # Soil soaks up rain over the whole slope above a point, so the point where water starts to cut depends on the cover upslope, not on the spot itself.
        ua=np.empty(N); lib.accum(N,v(rec),v(od),v(A*(ocean==0)),v(ua)); soil=np.empty(N); lib.accum(N,v(rec),v(od),v(A*(ocean==0)*np.clip(f['sed']/.4,0,1)),v(soil)); soil/=np.maximum(ua,1e-9)
        # Flow needed to move the stones a stream is given: critical unit discharge 0.15 g^0.5 D^1.5 S^-1.12 (Bathurst and others 1987), flood flow 50 times the mean, channel 4 m wide per root (m3/s).
        # Stone size follows the steepness of the ground upslope: soils coarsen about tenfold between slopes of 0.38 and 0.83 and landslides above 0.7 give boulders (Attal and others 2015).
        # The formula was measured on beds no steeper than about 0.2, and on steeper ones stones are no easier to move (Lamb and others 2008), so the slope is capped there. Without the cap 35 degree
        # mountainsides had a stream in every hectare: relief at the 100 m scale was 0.33 to 0.38 of that at 1 km, against 0.13 to 0.17 in four real squares.
        # Legacy rule removed. Previously: No creek starts from fewer than six cells, whatever the grid: with one, the 120 m stage left single-node peaks between the creeks that later stages kept as pimples.
        # So a creek starts within hectares on soft low hills and within about a square kilometre among boulders. Up to generation 11 every creek had the boulder limit, which left low hills without streams.
        sl=np.maximum((np.maximum(f['bed'],w)-np.maximum(f['bed'][rec],w[rec]))/ln,0.); gm=np.empty(N); lib.accum(N,v(rec),v(od),v(A*(ocean==0)*np.minimum(sl,1.5)),v(gm)); gm/=np.maximum(ua,1e-9)
        D50=np.exp(np.interp(gm,[.38,.83,.95],[np.log(q['Dlow']),np.log(10*q['Dlow']),np.log(.5)])); qc=np.clip(2.23e6*D50**3*np.clip(sl,.01,.2)**-2.24*(1+(sl/q['Sriv'])**4),run*.0024e6,q['qc'])*(q['bare']+(1-q['bare'])*soil)
        # River-like cutting is found only in valleys gentler than about 0.03 to 0.10; steeper ones are cut by debris flows (Stock and Dietrich 2003). So water loses its grip on rock as a channel steepens
        # past 0.25. Without this, trickles from two or three cells dug hollows 40 m deeper than their surroundings in 200,000 years and left 2.5 times too many crests and hollows.
        Kr=q['Kr']*K*hold; Ks=q['Ks']*hold
        iced=(H>5)&(ocean==0); mode=np.zeros(N,'u1'); mode[(w-f['bed']-H>.05)&(ocean==0)]=2; mode[iced]=1
        gl=np.zeros(N)
        if iced.any():
            # Loose sediment under sliding ice goes about a hundred times faster than rock: Taku Glacier digs its soft bed at up to 2.8 m a year (Zechmann et al. 2021),
            # rock goes at millimetres to centimetres. Until generation 10 both were cut at the rock rate, so every trough stayed full of old gravel through each ice age.
            u=M.node(s.us); rk=np.where(iced,q['Kg']*u*u*np.minimum(K,6.),0.); so=np.minimum(q['soft']*rk,3.); ts=np.minimum(dt,f['sed']/np.maximum(so,1e-9)); gl=np.minimum(so*ts,.4*H)+np.minimum(rk*(dt-ts),30.); gl=np.where(iced,gl,0.).copy(); lib.evac(N,v(M.p),v(M.nb),v(ocean),v(f['bed']),v(H),d(1.6),v(gl)); f['glac']+=gl
        # ice also cuts below sea level while grounded
        pend=f.setdefault('pend',np.zeros(N)); gs=pend*A/dt; vp0=(pend*A).sum(); moved=gs*(ocean==0); gone=(gs*(ocean==1)).sum()*dt; gs=np.where(ocean==0,gs,0.)
        # Most of what ice cuts leaves in meltwater; a tenth is let go along the ice edge (Hunter and others 1996 found water carrying 10 to 100 times more than ice in Alaska), with all rubble that falls on the glacier.
        on=f.setdefault('onice',np.zeros(N)); on0=(on*A).sum(); ex_=on*A; till=np.where(iced,q['fm']*gl*A+ex_,0.); gs=gs-np.where(iced,q['fm']*gl*A/dt,0.)+np.where(iced|(ocean==1),0.,ex_/dt); gone+=ex_[(~iced)&(ocean==1)].sum(); f['onice']=np.zeros(N)
        load=np.zeros(N); b0=f['bed'].copy()
        fbk=np.zeros(6)
        ps=lib.fluvial13(N,v(rec),v(ln),v(od),v(A),v(ocean),v(mode),v(w),v(np.maximum(Q,1e-3)),v(Kr),v(Ks),d(q['Kt']),v(qc),d(q['m']),d(dt),v(gl),v(gs),d(1200.),v(f['bed']),v(f['sed']),v(load),v(bk),v(M.p),v(M.nb),v(M.L),v(quick),v(f['overbank']),v(f['floodage']),v(f['floodfreq']),v(fbk)); fb=bk.copy()
        mor=np.zeros(N); bk2=np.zeros(8)
        if iced.any(): lib.dump(N,v(M.p),v(M.nb),v(M.L),v(A),v(ocean),v(H),v(till),v(f['bed']),v(f['sed']),v(mor),v(bk2)); s.till=getattr(s,'till',0.)+bk2[0]
        vol=np.zeros(N); lt=lib.lateral(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(A),v(rec),v(ln),v(ocean),v(mode),v(np.maximum(Q,1e-3)),v(Kr),v(Ks),d(q['m']),d(1.2e6),d(q['Cl']),d(dt),ct.c_uint64(s.seed*7919+s.step),v(f.setdefault('bank',np.zeros(N))),v(f['bed']),v(f['sed']),v(vol))
        lib.chutes(N,v(rec),v(ln),v(od),v(A),v(ua),v(ocean),v(mode),v(q['Kd']*np.minimum(K,5.)*hold),d(dt),v(f['bed']),v(f['sed']),v(vol),v(f.setdefault('chute',np.zeros(N))),d(q['head']),d(q['dref']),d(q['dpw']))   # a flow starts where about 3 ha gather, and never from a patch of two or three cells: that alone doubled the relief at the 100 m scale up to trial c6
        s.slipped=getattr(s,'slipped',0.)+lib.slips(N,v(rec),v(ln),v(A),v(ua),v(ocean),v(mode),v(veg),d(dt),ct.c_uint64(s.seed*104729+s.step),v(f['bed']),v(f['sed']),v(vol),v(f.setdefault('slip',np.zeros(N))))
        f['pend']=vol/A+mor; dp=vol.sum()-vp0+gone
        f['river']+=np.where(mode==0,b0-f['bed'],0)
        # hillslopes. Above the grassland frost breaks bare rock at about 0.25 mm a year (Alpine rock walls below 2,500 m: 0.25 to 0.5) and moves the rubble by freeze and thaw
        src0=getattr(M,'src_',None); src0=np.repeat(np.arange(N),np.diff(M.p)) if src0 is None else src0; M.src_=src0
        conv=np.empty(N);lib.curvature13(N,v(M.p),v(M.nb),v(M.xy),v(f['bed']),v(conv))
        skip=(iced|(f['bed']<sea-1)).astype('u1'); frost=(1-veg)*np.clip((f['bed']-sea-960-dT/.0062)/400.,0,1); prod=q['prod']*(.16+.84*veg+.75*frost)*np.minimum(K,10)**.85*np.clip(s.rainN/3.,.35,2.4)*np.clip(1.15-f['bed']/2600.,.25,1.); prod=prod*np.clip(1+conv/q['conv'],.15,3.)
        # Rock faces above about 45 degrees keep no soil, and bare rock weathers more slowly than rock under a thin damp soil: outcrops average 12 m a million years where whole basins average 218
        # (Portenga and Bierman 2011). So the rate falls to a quarter by 53 degrees, and cliffs keep their edges. Rockfall and slides still take them back.
        zc_=M.grid(480,f['bed']); gx_=M.node(np.hypot(*np.gradient(gf(zc_,.8),W/480))); prod=prod*(1-.75*np.clip((gx_-1.)/.35,0,1))
        # Only faces that are steep over 100 to 200 m count. The sides of small gullies are damp, shaded and cracked. Counting them, in trials c8 and c9, froze rough patches of very strong rock into a honeycomb.
        # Outcrops. On slopes past about 35 degrees a strong layer sheds its soil and then weathers like bare rock, while the weak layer beside it keeps soil and wears back, so strong bands stand out as ledges.
        # Resolved only on the fine grids. Without it, trial c10 had half the 10 m roughness of laser-surveyed channels.
        if s.pitch<45: loc_=np.zeros(N); np.maximum.at(loc_,src0,np.abs(f['bed'][src0]-f['bed'][M.nb])/M.L); prod=prod*(1-q['crop']*np.clip((loc_-.7)/.4,0,1)*np.clip((1.2-K)/.6,0,1))
        # Bumps weather faster than hollows. Soil is thin on convex ground and thick on concave, and rock turns to soil faster the thinner its cover (Heimsath and others 1997, 1999). On ground too steep to keep soil
        # between steps the model lost that link: crest and hollow wore down at one rate and small relief never faded, which left 2.5 times too many crests and hollows. The rate now rises by its own worth for each 0.02 per metre.
        Dc=q['Dc']*(.12+.88*veg+.6*frost)*np.minimum(K,10.)**.6; sub=int(np.clip(np.ceil(dt*np.percentile(Dc,99)*14/s.pitch**2),1,24))
        lib.creep(N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(A),v(skip),v(prod),v(Dc),d(q['Sc']),d(dt),sub,v(f['bed']),v(f['sed']))
        # friction from the Hoek-Brown criterion: sound gneiss (strength index about 60) 47 degrees, crushed or closely jointed rock (about 45) 38, frost-loosened rock 43
        tph=q['tanphi']*(1-.12*frost)*np.where(cover,.73,1.06)*s.g['rms']/(1+.35*s.g['damage']+.35*np.minimum(s.g['corr'],1.)+.16*s.g['units'])
        # Earthquakes. Seismic coefficient 0.05, the low end of ordinary practice (0.05 to 0.15 in the United States). Great shaking is brief and rare, while this test acts in every step; at 0.10 and above it pressed all slopes towards one angle (spread of slopes 13 degrees against 15 in Fiordland; without it 15), raised on ridges and lowered in hollows with the curvature of the ground
        # smoothed over half a shear wavelength (Maufroy et al. 2015; 5 Hz in rock at 2,500 m/s gives 250 m). It acts as a tilt of gravity, so it comes off the friction angle.
        G=M.grid(480,f['bed']); hx=W/480; lap=uniform_filter(uniform_filter((np.roll(G,1,0)+np.roll(G,-1,0)+np.roll(G,1,1)+np.roll(G,-1,1)-4*G)/hx**2,5),5); kh=q['kh']*np.clip(1-40*M.node(lap),.4,2.5); tph=np.tan(np.arctan(tph)-np.arctan(kh))
        sb=np.zeros(8); oni=np.zeros(N); f['scar']+=dt
        lib.slides(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(A),v(coh),v(tph),d(np.sin(s.geo.strike)),d(-np.cos(s.geo.strike)),d(26500.),d(dt),d(q['trec']),d(q['Sdep']),ct.c_uint64(s.seed*1000003+s.step),d(sea),v(H),v(oni),v(ua),v(f['bed']),v(f['sed']),v(f['slid']),v(f['scar']),v(sb),d(1e9),d(q['Aref']),d(q['fnear']),d(q['cnear']),d(q['hdeep'])); f['onice']+=np.where(iced,oni/A,0.); f['pend']+=np.where(iced,0.,oni/A); dp+=oni.sum()
        both=dt>250 or s.step%2==1; dts=dt if dt>250 else 2*dt   # with 200-year steps, loose slopes and beach sand are settled every second step for both
        if both: mv=lib.repose(N,v(M.p),v(M.nb),v(M.L),v(A),d(sea),d(.68),d(.12),60,v(f['bed']),v(f['sed']),v(q['root']*veg*(~iced)))
        # sea
        if s.step%6==0 or not hasattr(s,'expo') or len(s.expo)!=N or abs(sea-s.esea)>(10 if s.pitch>45 else 4):
            from scipy.ndimage import distance_transform_edt as edt
            m=160 if s.pitch>45 else 320 if s.pitch>25 else 640; dep=np.ascontiguousarray(sea-M.grid(m,f['bed'])); wet=(dep>0).astype('u1').copy(); ld=edt(wet>0)*W/m; wet[(wet>0)&(ld>700)&(dep>30)]=2   # far out in deep water the value is taken from the nearest solved cell
            # Waves come from the southwest to west, as on the south and west coasts of New Zealand (Ministry for the Environment coastal fact sheet 6; mean height 2 to 4 m). Up to trial c9 they came from the west-northwest by mistake.
            nd=32; an=np.arange(nd)*2*np.pi/nd; ww=.12+np.maximum(0,np.cos(an-(np.pi+np.deg2rad(22))))**2; ww/=ww.sum(); E,Tx,Ty,Tz=(np.zeros((m,m)) for _ in range(4)); lib.fetch(m,d(W/m),v(wet),nd,v(ww),v(an),d(9000.),v(dep),v(E),v(Tx),v(Ty),v(Tz))
            i_=edt(wet!=1,return_indices=True,return_distances=False); near=(ld>0)|(edt(wet==0)*W/m<2.5*W/m)
            fill=lambda q:gf(np.where(near,q[i_[0],i_[1]],0.),.7); s.expo=np.maximum(M.node(fill(E)),0); s.T=[M.node(fill(q)) for q in (Tx,Ty,Tz)]; s.esea=sea
        cv=0; f0=f['bed'].copy(); oc2=ocean.copy(); ex2=np.ascontiguousarray(s.expo).copy()
        cv=lib.coast13(N,v(M.p),v(M.nb),v(M.L),v(A),v(oc2),v(ex2),v(q['wave']*np.minimum(K,9)**1.6),d(sea),d(dt),v(f['notch']),v(f['bed']),v(f['sed']),v(load),v(f['wear']))
        mb=np.zeros(8);lib.mouths13(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(M.fw),v(A),v(oc2),v(M.rim),v(H),v(rec),v(Q),v(ex2),v(load),d(q['coarse']),d(sea),v(f['bed']),v(f['sed']),v(mb))
        vexp=mb[0];depth=np.maximum(sea-f['bed'],0)
        lake=(mode==2)|(ocean==0)&(w-f['bed']>.08); mob=np.where(ocean==1,q['Kw']*s.expo*np.exp(-depth/q['zw'])+.6*np.exp(-depth/30.),np.where(lake,6.*np.clip((w-f['bed'])/3.,0,1),0.))
        # swash: loose ground at the waterline keeps moving
        nbo=np.zeros(N,bool); src=getattr(M,'src_',None); src=np.repeat(np.arange(N),np.diff(M.p)) if src is None else src; M.src_=src; nbo[src[ocean[M.nb]==1]]=True; mob=np.where((ocean==0)&nbo&(f['bed']<sea+2.2)&(f['sed']>.8),.5*q['Kw']*s.expo+4.,mob)
        if s.t>-6.1e4:
            dk=np.zeros(8); lib.drift(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(A),d(s.pitch),v(((oc2==1)&(f['bed']<sea)).astype('u1').copy()),*(v(q_) for q_ in s.T),d(q['Kl']),d(sea),d(1.5),d(dt),d(max(.1,dt/1500)),ct.c_uint64(s.seed*31+s.step),v(f['bed']),v(f['sed']),v(dk)); s.drifted=getattr(s,'drifted',0.)+dk[0]
        if s.t>-9.1e3:   # dunes on the shores of the present sea; older ones lie drowned on the shelf
            if s.step%4==0 or len(getattr(s,'gale',[[]])[0])!=N:   # sand-moving power goes as wind speed cubed: none behind a rise of 17 degrees, weaker inland over rough ground
                from scipy.ndimage import distance_transform_edt as edt, shift
                hz=np.maximum(M.grid(320,f['bed'])-sea,0); inland=np.exp(-edt(hz>0)*120/1500.); a_=np.pi+np.deg2rad([5.,35.,-25.]); s.wind=(-np.cos(a_)).copy(),(-np.sin(a_)).copy(); g_=[]
                for cx,cy in zip(*s.wind): g_.append(M.node(gf(np.clip(1-np.max([(shift(hz,(cy*k,cx*k),order=1,mode='nearest')-hz)/(120.*k) for k in (2,3,4,6,8,11,15,20,27,36)],0)/.3,0,1)**3*(.3+.7*inland),.7)))
                s.gale=np.ascontiguousarray(np.array(g_))
            dv=np.zeros(8); f.setdefault('dune',np.zeros(N)); f.setdefault('plant',np.ones(N)); sw=((oc2==1)&(f['bed']<sea)).astype('u1').copy()
            np.clip(f['dune'],0,np.maximum(f['sed'],0),out=f['dune']); f['dune'][sw!=0]=0
            lib.dunes(N,v(M.p),v(M.nb),v(M.xy),v(M.L),v(A),d(s.pitch),v(sw),v(((ocean==0)&(w-f['bed']>.08)).astype('u1').copy()),v(s.expo),3,v(s.wind[0]),v(s.wind[1]),v(np.array([.5,.25,.25])),v(s.gale),d(sea),d(q['qb']),d(q['qd']),int(round(dt)),ct.c_uint64(s.seed*57+s.step),v(f['bed']),v(f['sed']),v(f['dune']),v(f['plant']),v(dv)); s.blown=getattr(s,'blown',0.)+dv[1]
        if both:
            metrics=np.zeros(8)
            iters=lib.spread_pc(N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(A),v(mob),v(shoreface(M,src,f['bed'],sea,((depth<25)&(oc2==1)|nbo)&(f['bed']<sea+4),s.pitch)),d(dts),900,v(f['bed']),v(f['sed']),d(1.),v(metrics))
            if not hasattr(s,'diffusion'):s.diffusion=[]
            s.diffusion.append([t1,*metrics])
            if iters<0 or not np.isfinite(metrics).all() or metrics[3]>=metrics[4]:
                raise ArithmeticError(f'Unconverged littoral diffusion at {t1}, code {iters}, {metrics}')

        if 'dune' in f:np.clip(f['dune'],0,np.maximum(f['sed'],0),out=f['dune'])
        f['marine']+=f['bed']-f0
        worn=np.maximum(rs0-(f['bed']-np.maximum(f['sed'],0)-f['cum']),0); f['rot']=np.where((ocean==0)&~iced,world.rot(np.maximum(rt-worn,0),dt*np.clip(s.rainN/2.,.3,1.5)*(1-.6*cold),q['w0'],q['R0']),np.maximum(rt-worn,0))
        np.maximum(f['sed'],0,out=f['sed']); v1=(f['bed']*A).sum(); vexp+=gone; err=v1-v0-vin+vexp+(f['pend']*A).sum()-vp0+(f['onice']*A).sum()-on0
        s.t=t1;s.step+=1;s.last=dict(ocean=ocean,w=w,rec=rec,len=ln,ord=od,Q=Q,mode=mode,H=H,K=K,cover=cover,run=run,sea=sea)
        land=ocean==0; s.led.append([t1,sea,dt,vin,vexp,err,err/max(vexp+abs(vin),1),fb[6],fb[4],ps,sb[0],sb[1],sb[2],cv,A[land].sum()/1e6,f['bed'].max(),Q.max()/3.156e7,H.max(),(H>5).dot(A)/1e6,(gl*A).sum(),s.reversed_share(),float(s.icebook[5]) if H.max()>0 else 0.,float(s.icebook[7]) if H.max()>0 else 0.])
        s.led[-1].extend([*wb,*fbk,*mb])
        return s.led[-1]
    def reversed_share(s,tol=.08):
        """Share of river flow whose bed ends the step more than tol higher downstream, after every process has acted. The next step re-routes or ponds it."""
        L=s.last;b=s.f['bed'];i=(L['ocean']==0)&(L['mode']==0); r=L['rec'];i&=(r!=np.arange(len(r)))&(L['ocean'][r]==0)&(L['mode'][r]==0); q=L['Q']; return float(q[i&(b<b[r]-tol)].sum()/max(q[i].sum(),1e-9))
    def hydro(s):
        """Water on the finished ground: hollows left by the last step hold ponds and rivers take the paths the final bed gives them. Moves no rock."""
        M=s.mesh;f=s.f;N=M.N;L=s.last;sea=world.sealevel(s.t);H=np.where(L['H']>5,L['H'],0.); ocean=np.empty(N,'u1');w=np.empty(N);rec=np.empty(N,'i4');ln=np.empty(N);od=np.empty(N,'i4');Q=np.empty(N)
        lib.route(N,v(M.p),v(M.nb),v(M.L),v(f['bed']),v(H),v(M.rim),d(sea),v(ocean),v(w),v(rec),v(ln),v(od)); run,fast,book=s.budget(1.,sea,world.cold(s.t),H,ocean,False); lib.accum(N,v(rec),v(od),v(run*M.area*(ocean==0)),v(Q))
        lib.head13(N,v(M.p),v(M.nb),v(M.L),v(M.area),v(rec),v(od),v(f['bed']),v(w),v(f['sed']),v(run),v(fast),v(Q),v(ocean),d(sea),v(f['wtdepth']))
        Qfast=np.empty(N);lib.accum(N,v(rec),v(od),v(fast*M.area*(ocean==0)),v(Qfast));L.update(Qfast=Qfast)
        mode=np.zeros(N,'u1'); mode[(w-f['bed']-H>.05)&(ocean==0)]=2; mode[(H>5)&(ocean==0)]=1; s.step_reversed=s.reversed_share(); L.update(ocean=ocean,w=w,rec=rec,len=ln,ord=od,Q=Q,mode=mode,run=run); s.final_reversed=s.reversed_share()
    def run(s,plan):
        t0=time.time()
        for pitch,tend,dt,*_ in plan:
            if s.t is None: s.pitch=pitch; s.start(pitch,plan[0][3] if len(plan[0])>3 else -1.1e7)
            elif pitch!=s.pitch: s.pitch=pitch; s.remesh(pitch)
            while s.t<tend-1:
                t_=s.t; r=s.advance(min(dt,tend-s.t))
                iv=5e5 if s.t<-2.7e6 else 1e5 if s.t<-1.2e6 else 25e3 if s.t<-1.4e5 else 5e3 if s.t<-2.2e4 else 1e3
                if np.floor(s.t/iv+1e-9)>np.floor(t_/iv+1e-9): s.shot()
                if s.step%20==0 or s.t>=tend-1: s.say('%9.0f y sea %5.0f land %6.1f max %5.0f Q %5.2f ice %4.0f m %5.1f km2 | err/thr %.1e rev %.4f slides %d big %.1e | %.0fs'%(r[0],r[1],r[14],r[15],r[16],r[17],r[18],r[6],r[7],r[10],r[12],time.time()-t0))
    def shot(s):
        b=s.mesh.grid(480,s.f['bed'])[80:400,80:400]; h=zoom(s.H,480/s.H.shape[0],order=1)[80:400,80:400] if s.H is not None else np.zeros((320,320))
        w=np.maximum(s.mesh.grid(480,s.last['w']-s.f['bed']-s.last['H'])[80:400,80:400],0); s.snap[round(s.t)]=(b.astype('f4'),h.astype('f4'),w.astype('f4'),world.sealevel(s.t))
    def save(s,name):
        s.hydro()
        np.savetxt(s.out/'littoral.csv',np.array(getattr(s,'diffusion',[])),delimiter=',',header='time_yr,active,directed,ties,true_error_m,threshold_m,capped,initial_error_m,iterations',comments='')
        k=sorted(s.snap); np.savez(s.out/f'{name}-hist.npz',t=np.array(k),bed=np.array([s.snap[q][0] for q in k]),ice=np.array([s.snap[q][1] for q in k]),pond=np.array([s.snap[q][2] for q in k]),sea=np.array([s.snap[q][3] for q in k]))
        M=s.mesh;L=s.last; np.savez(s.out/f'{name}.npz',xy=M.xy,tri=M.tri,area=M.area,t=s.t,seed=s.seed,level=s.level,remesh_dv=np.array(getattr(s,'remesh_dv',[])),reversed_step=s.step_reversed,reversed_routed=s.final_reversed,pitch=s.pitch,H=s.H if s.H is not None else 0,step=s.step,led=np.array(s.led),R=s.R,expo=s.expo.astype('f4'),
            **{'f_'+k:x for k,x in s.f.items()},**{'l_'+k:x for k,x in L.items() if isinstance(x,np.ndarray)},p=M.p,nb=M.nb,L=M.L,fw=M.fw,rim=M.rim)
    @classmethod
    def load(c,path,out,par=None):
        z=np.load(path); s=c(int(z['seed']),out,par,float(z['level']) if 'level' in z else 1.); M=Mesh.__new__(Mesh); M.maps={}
        for k in ('xy','tri','area','p','nb','L','fw','rim'): setattr(M,k,z[k].copy())
        M.N=len(M.xy); s.mesh=M; s.f={k[2:]:z[k].copy() for k in z.files if k.startswith('f_')}; s.t=float(z['t']);s.pitch=float(z['pitch']);s.step=int(z['step']);s.remesh_dv=z['remesh_dv'].tolist() if 'remesh_dv' in z else [];s.led=[r+[0.]*(46-len(r)) for r in z['led'].tolist()];s.esea=1e9;s.H=z['H'].copy() if z['H'].ndim else None;s.R=z['R'];s.g=s.geo.at(M.xy); return s
class Timed:
    """Wall time per kernel, written to the log at the end of a run."""
    def __init__(s,l): s.l=l;s.t={}
    def __getattr__(s,k):
        f=getattr(s.l,k)
        def g(*a):
            t=time.perf_counter();r=f(*a);s.t[k]=s.t.get(k,0)+time.perf_counter()-t;return r
        s.__dict__[k]=g;return g
# spacing (m), end of stage (yr), step (yr). The finest grid covers the last deglaciation, when today's surface is made.
PLAN=[[(120.,-2.7e6,10000.,-1.1e7)],[(120.,-1.2e6,5000.)],[(60.,-.20e6,2500.)],[(30.,-.06e6,1250.)],[(30.,-.022e6,500.)],[(20.,-.016e6,500.),(20.,0.,250.)]]
if __name__=='__main__':
    lib=Timed(lib);T0=time.time()
    a=argparse.ArgumentParser();a.add_argument('--seed',type=int,default=281115);a.add_argument('--out',default=str(P.parent/'runs/a'));a.add_argument('--stage',type=int,default=1);a.add_argument('--par',default='{}');a.add_argument('--level',type=float,default=1.);o=a.parse_args()
    I=Island(o.seed,o.out,json.loads(o.par),o.level)
    plan=PLAN[:o.stage]
    for i in range(len(plan)): 
        I.run(plan[i]); I.save(f'stage{i+1}')
        print('SPENT stage',i+1,'wall %.0f s'%(time.time()-T0),{k:round(x) for k,x in sorted(lib.t.items(),key=lambda q:-q[1])[:9]},flush=True); lib.t.clear()
