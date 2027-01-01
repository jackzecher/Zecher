"""Pack a finished formation state for the viewer. Reads the simulated fields; derives modern hydrology, plants and grain size. Changes no terrain."""
import sys,json,gzip,struct,base64,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
import form,world
from scipy.ndimage import gaussian_filter as gf,label,maximum_filter
from numba import njit
@njit
def smoothraster(tid,wa,wb,tri,xy,z,gx,gy,m,dx):
    o=np.empty((m,m))
    for i in range(m):
        for j in range(m):
            t=tid[i*m+j]
            if t<0: o[i,j]=-600.; continue
            b0=wa[i*m+j]*1.0;b1=wb[i*m+j]*1.0; b=np.array([b0,b1,1.-b0-b1]); x=(j+.5)*dx;y=(i+.5)*dx; s=0.;q=0.;lin=0.
            for k in range(3):
                n=tri[t,k]; w=max(b[k],0.)**2; s+=w*(z[n]+gx[n]*(x-xy[n,0])+gy[n]*(y-xy[n,1])); q+=w; lin+=b[k]*z[n]
            v=s/q; d=v-lin; lim=2.5
            o[i,j]=lin+max(-lim,min(lim,d))
    return o
def nodegrad(M,z):
    f=M.tri;a,b,c=(M.xy[f[:,k]] for k in range(3)); d=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1]); za,zb,zc=(z[f[:,k]] for k in range(3))
    gx=((zb-za)*(c[:,1]-a[:,1])-(zc-za)*(b[:,1]-a[:,1])); gy=((zc-za)*(b[:,0]-a[:,0])-(zb-za)*(c[:,0]-a[:,0])); N=M.N
    w=np.bincount(f.ravel(),np.repeat(d,3),N); return np.bincount(f.ravel(),np.repeat(gx,3),N)/w,np.bincount(f.ravel(),np.repeat(gy,3),N)/w
@njit
def skyview(z,dx):
    n=z.shape[0]; o=np.ones((n,n))
    dirs=[(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1)]
    for i in range(n):
        for j in range(n):
            s=0.
            for d in dirs:
                mx=0.;st=1
                L=(d[0]**2+d[1]**2)**.5*dx
                while st<70:
                    a=i+d[0]*st;b=j+d[1]*st
                    if a<0 or b<0 or a>=n or b>=n:break
                    t=(z[a,b]-z[i,j])/(L*st)
                    if t>mx:mx=t
                    st+=max(1,st//4)
                s+=1-mx/(1+mx*mx)**.5
            o[i,j]=s/8
    return o
def rivers(I,qmin=.008):
    from sections import solve,bank_shift
    sea=world.sealevel(I.t)
    M=I.mesh;L=I.last;rec=L['rec'];Q=L['Q']/3.156e7;oc=L['ocean'];mode=L['mode'];N=M.N;b=np.where(oc==1,I.f['bed'],np.maximum(I.f['bed'],L['w']-L['H']))
    on=(Q>=qmin)&(oc==0)&(mode!=1); nd=np.bincount(rec[on],minlength=N) # donors that are channels
    start=np.flatnonzero(on&(nd!=1)); first={};chains=[]
    # The reference datum follows the solved head across inundated cells.
    # Keep throughflow across storage, excluding grounded ice.
    st=set(start.tolist())  # A change to flooded substrate alone does not break flow.
    for s in sorted(st):
        c=[s];i=rec[s]
        while on[i] and i not in st and rec[i]!=i: c.append(i);i=rec[i]
        c.append(i); chains.append(c)
    X=[];Y=[];Z=[];W_=[];Qo=[];idx=[];pos={};n=0
    # Each native node has one hydraulic state, shared by every incident reach.
    active=np.flatnonzero(on); widths=np.zeros(N); H=np.zeros(N); h=np.zeros(N);target=rec[active]
    friction=(b[active]-np.where(oc[target],sea,np.maximum(b[target],L['w'][target]-L['H'][target])))/np.maximum(.01,L['len'][active])
    widths[active],H[active],h[active]=solve(Q[active],L['Qfast'][active]/3.156e7,friction)
    bends=np.zeros(N)
    for c in chains:
        if len(c)<=2:continue
        p=M.xy[c]; v=np.diff(p,axis=0);l=np.hypot(*v.T);v/=np.maximum(l,.001)[:,None]
        k=2*(v[:-1,0]*v[1:,1]-v[:-1,1]*v[1:,0])/np.maximum(.001,l[:-1]+l[1:])
        bends[c[1:-1]]=k
    skew=bank_shift(widths[active],H[active],Q[active]+3*L['Qfast'][active]/3.156e7,I.f['sed'][active],bends[active])
    bends[active]=skew
    widths[active],H[active],h[active]=solve(Q[active],L['Qfast'][active]/3.156e7,friction,skew)
    banks=[];normals=[];displacements=[]
    for c in chains:
        c=np.array(c); p=M.xy[c].copy(); q=Q[c[:-1]]; q=np.r_[q,Q[c[-1]] if on[c[-1]] else q[-1]]; z=b[c].copy(); e=c[-1]
        if oc[e] : z[-1]=min(z[-2],sea)
        elif mode[e]==2: z[-1]=min(z[-2],L['w'][e])
        z=np.maximum(z,sea) 
        uidx=c.copy()
        if not on[e]:uidx[-1]=c[-2]
        hw=widths[uidx]*.5
        # Discharge remains the donor value until the receiving knot. Interpolate the routed bed exactly at the native knots.
        # A single quadratic midpoint per edge allows curves without wholesale lateral shifts.
        if not np.isfinite(z).all():raise ValueError('invalid channel elevation')
        k=len(c); u=np.linspace(0,k-1,2*k-1)
        # Catmull-Rom subdivision once
        P=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]); mid=(-P[:-3]+9*P[1:-2]+9*P[2:-1]-P[3:])/16; pp=np.empty((2*k-1,2));pp[::2]=p;pp[1::2]=mid
        idx.append([n,n+2*k-1,int(e),int(c[0])]); pos[int(c[0])]=n; X.append(pp[:,0]);Y.append(pp[:,1]);Z.append(np.interp(u,np.arange(k),z));banks.append(np.interp(u,np.arange(k),H[uidx]));normals.append(np.interp(u,np.arange(k),h[uidx]));displacements.append(np.interp(u,np.arange(k),bends[uidx]));W_.append(np.interp(u,np.arange(k),hw));Qo.append(q[np.floor(u).astype(int)]); n+=2*k-1
    R=[[a,b_,pos.get(e,-1)] for a,b_,e,s in idx]
    cat=lambda v:np.concatenate(v).astype('f4') if v else np.empty(0,'f4')
    I.sections=(cat(banks),cat(normals));I.bends=cat(displacements)
    return [cat(v) for v in (X,Y,Z,W_,Qo)],R
def enc16(v):
    v=v.astype(np.int64);d=v.copy(); d[...,1:]-=v[...,:-1]; e=d.copy(); e[...,1:,:]-=d[...,:-1,:]; e&=65535; return (e>>8).astype('u1').tobytes()+(e&255).astype('u1').tobytes()
def enc8(v):
    v=v.astype(np.int64);d=v.copy(); d[...,1:]-=v[...,:-1]; e=d.copy(); e[...,1:,:]-=d[...,:-1,:]; return (e&255).astype('u1').tobytes()
def resolve_ponds(I,nmin=1,dmin=.05):
    """Keep the same 5 cm water mask as formation, regardless of area."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    M=I.mesh;L=I.last;m=L['mode']==2;src=np.repeat(np.arange(M.N),np.diff(M.p));k=m[src]&m[M.nb]&(np.abs(L['w'][src]-L['w'][M.nb])<1e-6); _,lb=cc(coo_matrix((np.ones(k.sum()),(src[k],M.nb[k])),shape=(M.N,M.N)),directed=False)
    n=np.bincount(lb[m],minlength=lb.max()+1); d=np.zeros(lb.max()+1); np.maximum.at(d,lb[m],(L['w']-I.f['bed'])[m]); small=m&((n[lb]<nmin)|(d[lb]<dmin)); L['mode']=np.where(small,0,L['mode']).astype('u1'); I.small=small
def window(I):
    """25.6 km export window centred on all land above the sea, in whole 80 m steps. Fails loudly if land would be cut."""
    m=I.last['ocean']==0; lo,hi=I.mesh.xy[m].min(0),I.mesh.xy[m].max(0); c=((lo+hi)/2-12800)/80; I.ox,I.oy=[int(round(v))*80 for v in c]; assert (lo>[I.ox+40,I.oy+40]).all() and (hi<[I.ox+25560,I.oy+25560]).all(),'land outside export window'
def derive(I):
    M=I.mesh;f=I.f;L=I.last;b=f['bed'];c0=6400.;m=3840;dx=10.
    M.grid(m,b); t,wa,wb=M.maps[m]; gx,gy=nodegrad(M,b); z=smoothraster(t,wa,wb,M.tri,M.xy,b,gx,gy,m,dx)[I.oy//10:I.oy//10+2560,I.ox//10:I.ox//10+2560].astype('f4').copy(); M.maps.pop(3840); del t,wa,wb
    g=lambda q:M.grid(1920,q)[I.oy//20:I.oy//20+1280,I.ox//20:I.ox//20+1280].astype('f4').copy()
    K,coh,cov=I.geo.rock(I.g,b,f['cum']); e=b-f['cum']-(I.g['zu']+I.g['warp']); unit=np.where(e<0,np.where(I.g['pluton']>.5,2,np.where(I.g['units']>.5,1,0)),np.select([e<70,e<165,e<330],[3,4,5],6))
    g(b); tt,wa,wb=M.maps[1920]; near=M.tri[tt,np.where(wa>=wb,np.where(wa>=1-wa-wb,0,2),np.where(wb>=1-wa-wb,1,2))]; gn=lambda q:q[near].reshape(1920,1920)[I.oy//20:I.oy//20+1280,I.ox//20:I.ox//20+1280]
    zz=g(b); ysl,xsl=np.gradient(zz,20.); sl=np.hypot(xsl,ysl); sed=g(f['sed']); rain=g(I.rainN); oc=g((L['ocean']==1)*1.)>.5; Q=L['Q']/3.156e7
    # height above nearest channel, by drainage path
    h=np.zeros(M.N);S=np.zeros(M.N);rec=L['rec'];on=(Q>.05)|(L['ocean']==1)|(L['mode']==2)
    for i in L['ord']:
        r=rec[i]; h[i]=0. if on[i] else h[r]+max(0.,b[i]-b[r]); 
    hand=g(h); lake=g((L['mode']==2)*1.)
    scar=np.exp(-g(f['scar'])/600.); soil=np.clip(sed/.35,0,1)
    import kinds
    kd,_,_,eco=kinds.kinds(I,with_habitat=True)
    fo,sh,gr,we=(g(eco[name]) for name in ('forest','shrub','grass','wet'))
    hydro=[g(np.log2(1+np.maximum(f['wtdepth'],0)*10)/6),g(np.sqrt(np.clip(f['floodfreq'],0,1))),g(f['drought']),g(np.log2(1+np.maximum(f['overbank'],0)*100)/12)]
    # Basin identity belongs to the first dry node upstream of the ocean.
    # No post-hoc cuts at a given elevation and no color ramp by river order.
    outlet=np.full(M.N,-1,np.int32)
    for i in L['ord']:
        if not L['ocean'][i]:
            r=rec[i];outlet[i]=i if L['ocean'][r] or r==i else outlet[r]
    m=outlet>=0; sizes=np.bincount(outlet[m],weights=M.area[m],minlength=M.N)
    key=np.argsort(-sizes,kind='stable')[:254]
    rank=np.full(M.N,255,np.uint8);rank[key]=np.arange(1,len(key)+1)
    basin=gn(np.where(m,rank[outlet],0).astype('u1'))
    ex=g(I.expo.astype('f8'))
    # sediment calibre: competence of the bankfull river, rockfall, wave sorting, soil
    qg=gf(g(Q)*0+maximum_filter(g(Q),3),.8); w=7.8*np.sqrt(np.maximum(qg,1e-3)); dm=.22*w**.72; chs=g(np.where(L['mode']==0,np.maximum(0,(b-b[rec])/L['len']),0)); d50r=np.clip(dm*np.minimum(chs,.12)/.0743,.0004,.6)
    talus=np.clip((sl-.42)/.25,0,1)*soil; d50=np.where(qg>.05,d50r,np.where(oc|(zz<3)&(ex>.12),.0008+.06*ex**3,.004*(1-talus)+.22*talus)); rnd=np.where(qg>.05,np.clip(1-np.exp(-g(L['Q']/np.maximum(I.rainN,.3))**.5/1400.),.15,1),np.where(zz<3,.85,.08+.25*(1-talus)))
    snow=np.clip((zz-1500)/500,0,1)*np.exp(-np.maximum(sl-.8,0)*2)*.8
    lev=np.zeros((1280,1280)); LV=np.where(L['mode']==2,L['w'],0.); tv=M.tri[tt]; l3=LV[tv]; b3=b[tv]; mx=l3.max(1); ok=(mx>0)&((l3>0)|(b3>=mx[:,None]-.5)).all(1); lev=np.where(ok,mx,0.).reshape(1920,1920)[I.oy//20:I.oy//20+1280,I.ox//20:I.ox//20+1280]
    return dict(basin=basin,hydro=hydro,z=z,z20=zz,sl=sl,kind=np.round(gn(kd.astype(float))),unit=np.round(gn(unit.astype(float))),K=g(np.minimum(K,9.)),coh=g(coh),sed=sed,rain=rain,oc=oc,lev=lev,fo=fo,sh=sh,gr=gr,we=we,d50=d50,rnd=rnd,snow=snow,ex=ex,scar=scar,ice=g(f['peakice']),svf=skyview(np.maximum(zz,0),20.),Q=g(Q),hand=hand)
def pack(I,hist,places,out):
    d=derive(I); zq=.05;z0=-700.; H=np.maximum(d["z"],-690.); deep=H<-25; H[deep]=np.round(H[deep]*2)/2; u8=lambda v:np.clip(np.round(v*255),0,255).astype('u1')
    F=[];blob=[]
    def add(n,v,e):
        F.append(dict(name=n,shape=list(v.shape),enc=e)); blob.append(enc16(v) if e=='d16' else enc8(v) if e=='d8' else v.astype('<f4').tobytes())
    add('hgt',np.round((H-z0)/zq),'d16'); add('lake',np.where(d['lev']>0,np.round((d['lev']-z0)/zq),0),'d16')
    im=max(20.,d['ice'].max()); ch=dict(a=[d['K']/9,np.clip((d['coh']-3e4)/5.2e5,0,1),np.log2(d['sed']/.02+1)/12,(d['unit']+8*d['kind'])/255.],b=[d['fo'],d['sh'],d['gr'],d['we']],c=[d['svf'],d['rain']/13.5,d['ice']/im,d['scar']],g=[(np.log2(d['d50'])+13)/14,d['rnd'],d['snow'],d['ex']*(d['z20']<3)*(d['z20']>-15)])
    ch['h']=d['hydro'];add('basin',d['basin'],'d8')
    sea=d['z20']<-20
    for k,vs in ch.items():
        for i,x in enumerate(vs):
            q=u8(x); step=3 if (k in 'bcg') else 1; q=(q//step)*step; q[sea]=0 if not(k=='c' and i==0) else 255; add(k+str(i),q,'d8')
    (X,Y,Z,Wd,Qr),R=rivers(I); add('rx',X-I.ox,'f4');add('ry',Y-I.oy,'f4');add('rz',Z,'f4');add('rw',Wd,'f4');add('rq',Qr,'f4'); add('rbank',I.sections[0],'f4');add('rmean',I.sections[1],'f4');add('rbend',I.bends,'f4')
    add('hbed',np.round((np.clip(np.round(hist['bed']),-690,3000)-z0)/zq),'d16'); add('hice',np.clip(np.round(hist['ice']/4),0,255),'d8'); add('hpond',np.clip(np.round(hist['pond']*2),0,255),'d8')
    s=I.geo.strike; j=[np.cos(s+.9),np.sin(s+.9),np.cos(s+.9-1.13),np.sin(s+.9-1.13)]
    h=dict(zq=zq,z0=z0,sea=world.sealevel(I.t),time=I.t,origin=[I.ox,I.oy],fields=F,rivers=R,joints=j,fol=[float(-np.sin(s)*I.geo.TAN),float(np.cos(s)*I.geo.TAN)],icemax=float(im),hist=dict(t=[float(x) for x in hist['t']],sea=[float(x) for x in hist['sea']]),places=places(d,I,(X-I.ox,Y-I.oy,Z,Wd,Qr),R))
    j=json.dumps(h).encode(); j+=b' '*((-(4+len(j)))%4); raw=struct.pack('<I',len(j))+j+b''.join(blob); g=gzip.compress(raw,6,mtime=0); open(out,'wb').write(g); print(out,'raw',len(raw)//1000,'kB gz',len(g)//1000,'kB rivers',len(R)); return d
def places(d,I,rv,R):
    z=d['z20'];out=[];P=lambda n,x,y,dist,pitch=34,yaw=0:dict(n=n,c=dict(x=float(x),y=float(y),d=dist,pitch=pitch,yaw=yaw)); c=lambda k:((k%1280+.5)*20,(k//1280+.5)*20)
    land=(~d['oc'])&(z>1)&(d['lev']<=0); a=[]; k=int(z.argmax()); a.append(P('Highest summit, %d m'%d['z'].max(),*c(k),3200,28))
    lk=d['lev']>0; lb,n=label(lk)
    if n:
        s=np.bincount(lb.ravel());s[0]=0;k=s.argmax();yy,xx=np.nonzero(lb==k); a.append(P('Largest lake or lagoon, %.2f km²'%(s[k]*4e-4),xx.mean()*20+10,yy.mean()*20+10,3000,30))
    X,Y,Z,Wd,Qr=rv
    if len(Qr): k=max((b-2 for a,b,_ in R),key=lambda j:Qr[j]); a.append(P('Peak mean flow, %.1f m³/s'%Qr[k],X[k],Y[k],2600,32))
    gen=land&(d['sl']<.14)&(z<200); lb,n=label(gen,np.ones((3,3))); s=np.bincount(lb.ravel());s[0]=0;k=s.argmax();dt=__import__('scipy.ndimage',fromlist=['x']).distance_transform_edt(lb==k);k=int(dt.argmax());a.append(P('Widest gentle lowland, %.1f km²'%(s.max()*4e-4),*c(k),2800,30))
    st=gf(np.where(land,d['sl'],0),4);k=int(st.argmax());a.append(P('Steepest mountain side',*c(k),1500,22))
    for kn,nm,dist in ((12,'Open grassland potential',1400),(4,'Largest dunes',1100),(2,'Largest tidal flat and marsh',2000),(6,'Widest floodplain',1800),(7,'Largest swamp',2600),(3,'Largest beach',1500)):
        m=d['kind']==kn; lb,n=label(m,np.ones((3,3)))
        if n: s=np.bincount(lb.ravel());s[0]=0;k=s.argmax(); q=gf((lb==k)*1.,3)*(lb==k); a.append(P('%s, %.2f km²'%(nm,s[k]*4e-4),*c(int(q.argmax())),dist,28))
    out.append(dict(g='Measured on this island',p=a))
    import itinerary
    L=I.last
    route=itinerary.places(I.mesh.xy,L['Q'],L['rec'],L['ocean'],L['mode'],[I.ox,I.oy])
    if route:out.append(dict(g='Largest basin outflow · upstream via storage',p=route))
    r=np.random.default_rng([I.seed,20261230]); L=np.flatnonzero(land.ravel()); q=[P('Site %d'%(i+1),*c(int(k)),420,26,float(r.integers(0,360))) for i,k in enumerate(r.choice(L,12,replace=False))]; out.append(dict(g='Drawn at random before viewing',p=q))
    return out
def main(state,histfiles,out):
    I=form.Island.load(state,'/tmp/x'); z=np.load(state); I.last={k[2:]:z[k] for k in z.files if k.startswith('l_')}; I.rainN=I.mesh.node(I.R); I.expo=z['expo']; resolve_ponds(I); window(I)
    T=[];B=[];C=[];Pd=[];S=[]
    for h in histfiles:
        q=np.load(h); q={k:q[k] for k in q.files}
        for i,t in enumerate(q['t']): T.append(t);B.append(q['bed'][i]);C.append(q['ice'][i]);Pd.append(q['pond'][i]);S.append(q['sea'][i])
    T=np.array(T); want=np.r_[-np.array([10,8,6,4.5,3.5,2.7,2.2,1.8,1.5,1.2,1.0,.8,.65,.5,.4,.3,.25,.2,.14])*1e6,-np.array([110,90,65,45,30,21,18,16,14,12,10,8,5,2])*1e3]; ix=sorted({int(np.abs(T-w).argmin()) for w in want}) if len(T) else []
    sx,sy=(I.ox-6400)//80,(I.oy-6400)//80; iy=np.clip(np.arange(320)+sy,0,319); jx=np.clip(np.arange(320)+sx,0,319); sh=lambda Q:np.array([Q[k][iy][:,jx] for k in ix])
    from paleohydro import spill
    for i in ix: Pd[i]=spill(B[i],C[i],S[i])
    hist=dict(t=T[ix],bed=sh(B),ice=sh(C),pond=sh(Pd),sea=np.array(S)[ix]); return pack(I,hist,places,out)
if __name__=='__main__': main(sys.argv[1],sys.argv[3:],sys.argv[2])
