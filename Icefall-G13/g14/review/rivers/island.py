"""Count every river, waterfall and shore item over the whole island, class by class of steepness, and hold it beside real ground.
island.py count FILE.npz OUT.json          one square of ours
island.py real N CELL OUT.json             one real river square, as points CELL metres apart would hold it (0: as surveyed)
Nothing here knows how the ground was made, and nothing feeds back into the model."""
import sys,json,os,numpy as np
from scipy import ndimage as ndi
W=os.environ['COAST_WORK'];sys.path[:0]=[W+'/riv/code',W+'/code']
import riverfeat as R
C=R.C;FINE,HILL,GRADE=R.FINE,R.HILL,(-1,.002,.004,.008,.015,.03,.06,9)
STREAMS=('km','falls5','falls10','falls20','falls30','falls_m','dropped_m','km_steps','steps','km_streams','rapid','cascade','steep','calm','narrows','km_river','drops3_river','sections','in_valley','gorge20','gorge30')
LAND=('km2','tiny','cut_km','cut_n','junctions','stream_km')
def table(z,inflow,sea=None):
    """Counts by class. z: 1 m heights; the sea is level ground at zero."""
    o,q=R.measure(z,inflow,detail=True);n=q['z'].shape[0];z2,A,still,rec,order,w,I,MK=q['z'],q['A'].ravel(),q['still'],q['rec'],q['order'],q['w'].ravel(),q['I'],q['marks']
    if sea is None:sea=np.zeros((n,n),bool)
    wet=still.ravel();inner=I.ravel();cells,at,into=R.stems(rec,order,A,R.SMALL);y,x=cells//n,cells%n;zz=w[cells];a=A[cells];inn=inner[cells]&~wet[cells]&~R.beside(A,w,cells,n,n,6)
    T=np.zeros((len(FINE)-1,len(STREAMS)));K={k:i for i,k in enumerate(STREAMS)};cls=np.full(len(cells),-1);ln=np.zeros(len(cells));sl=np.zeros(len(cells));st=np.zeros(len(cells));wide=np.zeros(len(cells))
    for s,e in zip(at[:-1],at[1:]):
        m=e-s;ln[s:e-1]=np.hypot(np.diff(x[s:e]),np.diff(y[s:e]))*C
        if m>=24:
            p=zz[s:e];d=np.r_[0,np.cumsum(ln[s:e])[:-1]];i=np.arange(m);f=lambda r:(np.minimum(i+r,m-1),np.maximum(i-r,0));u,v=f(5);sl[s:e]=(p[u]-p[v])/np.maximum(d[u]-d[v],1);u,v=f(9);wide[s:e]=(p[u]-p[v])/np.maximum(d[u]-d[v],1);u,v=f(1);st[s:e]=p[u]-p[v]
        if m<=30:continue
        d=np.r_[0,np.cumsum(ln[s:e])[:-1]];hs=R.falls(x[s:e]*C,y[s:e]*C,zz[s:e],1.25)
        for g in np.arange(0,d[-1]-100,200.):
            k=np.flatnonzero((d>=g)&(d<g+200))
            if len(k)<20 or not inn[s+k].all():continue
            ly=d[k[-1]]-d[k[0]];c=int(np.searchsorted(FINE,(zz[s+k[-1]]-zz[s+k[0]])/ly)-1);cls[s+k]=c;h=np.array([v for b,t,v in hs if k[0]<=b<=k[-1]]);h5=h[h>=5];r=T[c]
            r[K['km']]+=ly/1e3;r[K['falls5']]+=len(h5);r[K['falls10']]+=(h5>=10).sum();r[K['falls20']]+=(h5>=20).sum();r[K['falls30']]+=(h5>=30).sum();r[K['falls_m']]+=h5.sum();r[K['dropped_m']]+=max(zz[s+k[-1]]-zz[s+k[0]],0)
            big=a[s+k]>=R.STREAM;L_=ln[s+k];S_=sl[s+k]
            if big.all():
                j=(st[s+k]>=.5)&(st[s+k]/4.>=2*wide[s+k]);r[K['km_steps']]+=ly/1e3;r[K['steps']]+=(np.diff(np.r_[0,j.astype(int)])==1).sum();t=L_.sum()/1e3;r[K['km_streams']]+=t
                for nm,lo,hi in(('calm',-1,.002),('rapid',.03,.1),('cascade',.1,.3),('steep',.3,99)):r[K[nm]]+=L_[(S_>=lo)&(S_<hi)].sum()/1e3
            v=a[s+k]>=R.RIVER
            if v.all():r[K['km_river']]+=ly/1e3;r[K['drops3_river']]+=(h>=3).sum()
    of=np.full(n*n,-1);of[cells]=cls
    for p in MK.get('narrows',[]):
        c=of[int(p[0])*n+int(p[1])]
        if c>=0:T[c,K['narrows']]+=1
    for p in MK.get('sections',[]):
        c=of[int(p[0])*n+int(p[1])]
        # six heights on each side: how far to ground 1, 2, 5, 10, 20, 30 m above the stream
        if c>=0:T[c,K['sections']]+=1;T[c,K['in_valley']]+=p[3]<199.9 and p[9]<199.9;T[c,K['gorge20']]+=p[6]+p[12]<=40;T[c,K['gorge30']]+=p[7]+p[13]<=60
    land=q['land'];dry=I&~still&~sea;G=np.searchsorted(HILL,land.ravel(),side='right')-1;G=np.clip(G,0,len(HILL)-2);H=np.zeros((len(HILL)-1,len(LAND)));H[:,0]=np.bincount(G[dry.ravel()],minlength=len(HILL)-1)*C*C/1e6
    j=np.array([[p[0],p[1]] for p in MK.get('tiny',[])]).reshape(-1,2).astype(int)
    if len(j):H[:,1]=np.bincount(G[j[:,0]*n+j[:,1]],minlength=len(HILL)-1)
    cut=MK.get('cut',np.zeros((0,2),int))
    if len(cut):
        H[:,2]=np.bincount(G[cut[:,0]*n+cut[:,1]],minlength=len(HILL)-1)*C*1.2/1e3;m=np.zeros((n,n),bool);m[cut[:,0],cut[:,1]]=True;lab,k,c=R.pieces(m,10)
        if len(k):p=np.array([ndi.median(np.arange(len(HILL)-1)[G].reshape(n,n).astype(float),lab,k)]).ravel().round().astype(int);H[:,3]=np.bincount(p,minlength=len(HILL)-1)
    j=MK.get('junctions',np.zeros((0,2),int))
    if len(j):H[:,4]=np.bincount(G[j[:,0]*n+j[:,1]],minlength=len(HILL)-1)
    H[:,5]=np.bincount(G[cells[inn]],weights=ln[inn]/1e3,minlength=len(HILL)-1)
    V=np.zeros((len(GRADE)-1,8))
    for g,km,wd,c,i,s,t,f in o.get('river_reaches') or []:V[np.searchsorted(GRADE,g)-1]+=[km,wd*km,km*(wd>=1.5),c*km,i,s,t,f*km]
    F=np.array(MK.get('falls',[])).reshape(-1,8);near=np.zeros(len(F))
    if len(F) and sea.any():
        d=ndi.distance_transform_edt(~sea)*C;near=d[np.minimum(F[:,0].astype(int),n-1),np.minimum(F[:,1].astype(int),n-1)]<=20
    B=np.array([b[2:5] for b in MK.get('bends',[])]).reshape(-1,3);S_=np.array(MK.get('side_streams',[])).reshape(-1,3);sc=MK.get('sections',np.zeros((0,4)))
    # lakes on streams: the sea is not a lake
    lakes=sum(1 for p in MK.get('lakes_on_streams',[]) if not sea[max(0,int(p[0])-3):int(p[0])+4,max(0,int(p[1])-3):int(p[1])+4].any())
    # water standing in hollows: area, level, longest and shortest extent, islands, share of its shore steeper than 45 degrees, streams coming in, nearest sea
    LK=[];lab,k,c=R.pieces(still&~sea,250);gy,gx=np.gradient(z2,C);tilt=np.hypot(gx,gy);ds=ndi.distance_transform_edt(~sea)*C if sea.any() else None;ob=ndi.find_objects(lab);rr=rec.reshape(n,n)
    for i in k:
        s_=tuple(slice(max(0,v.start-12),min(n,v.stop+12)) for v in ob[i-1]);m=lab[s_]==i
        if not (m&I[s_]).any():continue
        p=np.argwhere(m).astype(float);p-=p.mean(0);e=p@np.linalg.svd(p,full_matrices=False)[2].T if len(p)<4e5 else p;ext=np.ptp(e,0)*C;il=R.pieces(ndi.binary_fill_holes(m)&~m,8)[1];ring=ndi.binary_dilation(m,iterations=10)&~ndi.binary_dilation(m,iterations=2);edge=np.flatnonzero((ndi.binary_dilation(m,iterations=1)&~m).ravel())
        yy,xx=np.unravel_index(edge,m.shape);g=(yy+s_[0].start)*n+xx+s_[1].start;f=rec[g];come=sum(1 for a_,b_ in zip(g,f) if b_>=0 and A[a_]>=R.SMALL and lab.ravel()[b_]==i)
        LK.append([float(c[i]*C*C),float(np.median(z2[s_][m])),float(ext[0]),float(ext[1]),len(il),float((tilt[s_][ring]>=1).mean()) if ring.any() else 0.,int(come),float(ds[s_][m].min()) if ds is not None else -1.])
    SC=np.asarray(sc).reshape(-1,14) if len(sc) else np.zeros((0,14));wid=SC[:,3]+SC[:,9];ar=A[SC[:,0].astype(int)*n+SC[:,1].astype(int)];lw=np.log(np.maximum(wid,2.));riv=ar>=R.RIVER
    u=lambda m:[int(m.sum()),float(ln[m&inn].sum()/1e3)]
    return dict(streams=T.tolist(),land=H.tolist(),rivers=V.tolist(),orders=o.get('orders') or [],falls=[[round(float(v),2) for v in f]+[int(s),round(float(A[int(f[0])*n+int(f[1])]),3)] for f,s in zip(F,near)],lakes=LK,width2_log=[[int((~riv).sum()),float(lw[~riv].sum())],[int(riv.sum()),float(lw[riv].sum())]],bends=[int(len(B)),int((B[:,0]>1.5*np.maximum(B[:,1],0))[B[:,0]>.1].sum()),int((B[:,1]<=.18).sum())],
        sides=[int(len(S_)),int(S_[:,2].sum())],lakes_on_streams=lakes,km2=float(dry.sum()*C*C/1e6),km2_land=float((I&~sea).sum()*C*C/1e6),still_km2=float((I&still&~sea).sum()*C*C/1e6),km_small=u(a>=R.SMALL)[1],km_stream=u(a>=R.STREAM)[1],km_river=u(a>=R.RIVER)[1],
        width2=[float(o.get('width2_stream') or 0),float(o.get('width2_river') or 0)],highest=float(o['highest_fall']),land_slope=np.bincount(np.clip(land[I&~sea].astype(int),0,89),minlength=90).tolist()),o,q
def one(f):
    """A square of ours, with the sea laid flat at zero."""
    h,inflow=R.ours(f);z=np.load(f);b=z['box'];sea=np.zeros(h.shape,bool)
    if z['ocean'].any():
        lab,n=ndi.label(h<0);p=z['xy'][z['ocean']==1]-b[:2];k=(p>0).all(1)&(p<h.shape[0]-1).all(1);ids=np.unique(lab[p[k][:,1].astype(int),p[k][:,0].astype(int)]);sea=np.isin(lab,ids[ids>0])
    return h,inflow,sea
if __name__=='__main__':
    if sys.argv[1]=='count':
        h,inflow,sea=one(sys.argv[2]);n=h.shape[0]//2;s2=sea.reshape(n,2,n,2).mean((1,3))>=.5;r,o,_=table(np.where(sea,0.,h).astype('f4'),[q for q in inflow if not sea[min(max(int(q[0]),0),h.shape[0]-1),min(max(int(q[1]),0),h.shape[0]-1)]],s2);r['sea_share']=float(sea.mean())
        if .02<sea.mean()<.98:
            import feat
            try:r['shore']=feat.measure(h)
            except Exception as e:r['shore_error']=repr(e)
        json.dump(r,open(sys.argv[3],'w'))
    else:
        r,o,_=table(*R.real(int(sys.argv[2]),float(sys.argv[3])));r['square']=int(sys.argv[2]);json.dump(r,open(sys.argv[4],'w'))
