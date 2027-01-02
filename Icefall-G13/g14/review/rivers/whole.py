"""Mountain, valley, lake and outline items counted on whole islands from heights alone, on 30 m cells, the same way on real islands and on ours.
whole.py real PART PARTS OUT.jsonl      every PARTS-th of the real once glaciated islands of 80 to 318 km2 (Copernicus GLO-30)
whole.py ours STAGE6.npz OUT.json       a saved state with 20 m points
Nothing here knows how the ground was made, and nothing feeds back into the model."""
import sys,json,math,os,numpy as np
from scipy import ndimage as ndi
from numba import njit
W=os.environ['COAST_WORK'];sys.path[:0]=[W+'/riv/code',W+'/code']
H=30.;EIGHT=np.ones((3,3),bool)
def pieces(a,lo,hi=1e18):
    lab,n=ndi.label(a,EIGHT);c=np.bincount(lab.ravel(),minlength=n+1);k=np.flatnonzero((c>=lo)&(c<=hi));return lab,k[k>0],c
def grow(a,r):return ndi.distance_transform_edt(~a)*H<=r
def shrink(a,r):return ndi.distance_transform_edt(a)*H>r
@njit(cache=True)
def rise(z,Y,X,nd,far,up):
    """In each of nd directions: how far to the first ground `up` metres higher. In cells, far+1 if there is none within reach."""
    o=np.full((len(Y),nd),np.int16(far+1));ny,nx=z.shape
    for k in range(len(Y)):
        for d in range(nd):
            a=2*np.pi*d/nd;s,c=np.sin(a),np.cos(a)
            for r in range(1,far+1):
                p,q=int(round(Y[k]+s*r)),int(round(X[k]+c*r))
                if p<0 or q<0 or p>=ny or q>=nx:break
                if z[p,q]>=z[Y[k],X[k]]+up:o[k,d]=r;break
    return o
@njit(cache=True)
def sections(z,Y,X,ty,tx,hs,far):
    """Across a stream: how far to each side the ground first stands h metres above it, in cells."""
    o=np.full((len(Y),2,len(hs)),np.float32(far+1));ny,nx=z.shape
    for k in range(len(Y)):
        for s in range(2):
            g=1. if s else -1.;m=0
            for r in range(1,2*far+1):
                p,q=Y[k]+g*tx[k]*r/2,X[k]-g*ty[k]*r/2;i,j=int(p),int(q)
                if p<0 or q<0 or i>=ny-1 or j>=nx-1:break
                a,b=p-i,q-j;v=(1-a)*((1-b)*z[i,j]+b*z[i,j+1])+a*((1-b)*z[i+1,j]+b*z[i+1,j+1])-z[Y[k],X[k]]
                while m<len(hs) and v>=hs[m]:o[k,s,m]=r/2;m+=1
                if m==len(hs):break
    return o
@njit(cache=True)
def plunge(z,ok,least):
    """How many metres the ground falls from each cell along the steepest way down without a gentler step than `least`."""
    ny,nx=z.shape;o=np.zeros(z.size,np.float32);order=np.argsort(z.ravel())
    for i in order:
        y,x=i//nx,i%nx;b=least;k=-1
        if not ok[y,x]:continue
        for a in(-1,0,1):
            for c in(-1,0,1):
                p,q=y+a,x+c
                if p<0 or q<0 or p>=ny or q>=nx or (a==0 and c==0):continue
                g=(z[y,x]-z[p,q])/(H*(1.4142135 if a and c else 1.))
                if g>=b:b=g;k=p*nx+q
        if k>=0:o[i]=z[y,x]-z[k//nx,k%nx]+o[k]
    return o.reshape(z.shape)
def arcs(open_):
    """Number of separate open arcs around each point, and how many directions are open."""
    return (open_&~np.roll(open_,1,1)).sum(1)+(open_.all(1)),open_.sum(1)
def valleys(z,land,lake,sea,o):
    """Streams on 30 m cells and the valleys they run in. A river ends at the sea: without that its whole main stem would be left out (so it was until January 2, 20:24 UTC)."""
    import riverfeat as R
    w0=np.zeros(z.shape,bool);f=np.where(sea,-1.,z).astype('f4');rec,order,w=R.drain(f,w0);A=np.where(land.ravel(),H*H/1e6,0.);R.gather(rec,order,A);N=z.size;ny,nx=z.shape;L=land.ravel();mouth=L&(rec>=0)&sea.ravel()[np.maximum(rec,0)];B=A[mouth];o['basins_5km2']=int((B>=5).sum());o['basins_1km2']=int((B>=1).sum());o['mouths_02km2']=int((B>=.2).sum());o['largest_basin_km2']=float(B.max(initial=0))
    cells,at,into=R.stems(np.where(L&sea.ravel()[np.maximum(rec,0)],-1,rec),order,np.where(L,A,0),.5);y,x=cells//nx,cells%nx;zz=w[cells];a=A[cells];wet=lake.ravel()[cells];o['stream_km']=0.;U=[];G=[];HG=[];J=0;CV=[]
    for s,e,q in zip(at[:-1],at[1:],into):
        yy,xx=y[s:e].astype(float),x[s:e].astype(float);ln=np.r_[np.hypot(np.diff(xx),np.diff(yy)),0]*H;o['stream_km']+=float(ln.sum()/1e3)
        if q>=0 and L[q] and not lake.ravel()[q]:
            J+=1
            if A[q]>=4*a[s] and e-s>14:
                d=np.r_[0,np.cumsum(ln)[:-1]];g=np.arange(0,min(d[-1],1200.),30.);v=np.interp(g,d,zz[s:e])
                if len(g)>=20:lo,up=(v[7:-10]-v[:-17])/210,(v[17:]-v[7:-10])/300;HG.append(bool(((lo>=.25)&(lo>=2*up)).any()))
        if e-s<12:continue
        sy,sx=ndi.uniform_filter1d(yy,7,mode='nearest'),ndi.uniform_filter1d(xx,7,mode='nearest');ty,tx=np.gradient(sy),np.gradient(sx);g=np.maximum(np.hypot(ty,tx),1e-9);k=np.arange(3,e-s-3,3);k=k[~wet[s+k]]
        if len(k)<2:continue
        q_=sections(z,y[s+k].astype(np.int64),x[s+k].astype(np.int64),(ty/g)[k],(tx/g)[k],np.array([30.,60.,120.]),50)*H;wd=q_.sum(1);both=q_.max(1);big=a[s+k]>=2
        G+=list(zip(a[s+k],(both[:,1]<=90)));ok=(both[:,2]<=1500)&big;U+=list(wd[ok,0]/wd[ok,2])
        v=wd[(both[:,0]<=1500)&big,0]
        if len(v)>=10:CV.append(float(np.std(np.log(np.maximum(v,15)))))
    U=np.array(U);o['valley_sections']=len(U);o['u_share']=float((U>=.6).mean()) if len(U)>=10 else None;o['v_share']=float((U<=.35).mean()) if len(U)>=10 else None;o['u_km']=float((U>=.6).sum()*3*H*1.1/1e3);o['gorge_share']=float(np.mean([g for _,g in G])) if G else None;o['gorge_km']=float(sum(bool(g) for _,g in G)*3*H*1.1/1e3);o['valley_joins']=J;o['side_valleys']=len(HG);o['hanging']=int(sum(HG));o['floor_spread']=float(np.median(CV)) if CV else None
    return rec,order,w,A,L
def measure(z,land,lake,sea):
    """z heights with water at its surface and the sea at 0. land: the island with its lakes. All counts are for the whole island."""
    import riverfeat as R,importlib.util as iu
    q=iu.spec_from_file_location('mo',W+'/XRB/build/engine/morphometry.py');mo=iu.module_from_spec(q);q.loader.exec_module(mo)
    o={};z=np.where(sea,0.,np.maximum(z,0.)).astype('f4');z=np.where(land|sea,z,np.maximum(z,0));ha=H*H/1e4;dry=land&~lake;A_=land.sum()*ha/100;o['land_km2']=float(A_);o['top_m']=float(z[land].max());gy,gx=np.gradient(z,H);sl=np.degrees(np.arctan(np.hypot(gx,gy)));o['median_slope']=float(np.median(sl[dry]))
    # peaks and passes on 60 m cells, as the project counts them
    n=[v//2 for v in z.shape];z6=np.where(land,z,0)[:n[0]*2,:n[1]*2].reshape(n[0],2,n[1],2).mean((1,3));P=[p for p in mo.persistence(z6) if z6.flat[p[0]]>=300 and p[3]>=150];o['peaks_150']=len(P);o['mountains_apart']=sum(p[3]>=.5*z6.flat[p[0]] for p in P);o['passes']=sum(p[1] is not None and z6.flat[p[1]]>=100 for p in P)
    near=[];
    for p in P:
        y,x=divmod(p[0],n[1]);s=sl[max(0,2*y-10):2*y+12,max(0,2*x-10):2*x+12];near.append(float(np.median(s)))
    o['jagged_peaks']=int(sum(v>=35 for v in near))
    # steep ground
    for d in(45,50,55):o[f'steep{d}_ha']=float((dry&(sl>=d)).sum()*ha)
    fall=plunge(z,land,1.)                                                                                       # one way down, nowhere gentler than 45 degrees between neighbours 30 m apart
    for h in(100,200,300):lab,k,c=pieces(grow(fall>=h,90),1);o[f'faces_{h}m']=len(k)                              # faces closer than 180 m count as one
    o['highest_face_m']=float(fall.max());n_=[v//66 for v in z.shape];B=[np.median(v[w]) for a in range(n_[0]) for b in range(n_[1]) if (w:=dry[a*66:a*66+66,b*66:b*66+66]).mean()>.5 for v in(sl[a*66:a*66+66,b*66:b*66+66],)];o['slope_contrast']=float(np.ptp(np.percentile(B,[10,90]))) if len(B)>=5 else None      # 2 km blocks
    lab,k,c=pieces(land&(z>=.4*o['top_m']),1);o['main_range_share']=float(c[k].max()/c[k].sum()) if len(k) else None
    # ridges: a line of cells higher than the ground 120 m away on both sides
    def ridge(drop,r=4):
        m=np.zeros(z.shape,bool)
        for a,b in((0,1),(1,0),(1,1),(1,-1)):
            k=max(1,round(r/math.hypot(a,b)));f=lambda s:np.roll(z,(s*a,s*b),(0,1));m|=(z-f(k)>=drop)&(z-f(-k)>=drop)&(z>=f(1))&(z>=f(-1))
        return m&dry
    m=ridge(30.);lab,k,c=pieces(ndi.binary_closing(m,EIGHT,iterations=2)&dry,1);o['ridge_km']=float(m.sum()*H*1.1/1e3);e=[max(np.ptp(s[0].indices(10**6)[:2]) if 0 else s[0].stop-s[0].start,s[1].stop-s[1].start)*H/1e3 for s in ndi.find_objects(lab)] if len(k) else [0];o['longest_ridge_km']=float(max(e));o['ridges_2km']=int(sum(v>=2 for v in e));o['knife_ridge_km']=float(ridge(120.).sum()*H*1.1/1e3)
    # hollows with a gentle floor, open to one side only: cirques and amphitheatres. Flat basins shut in all round
    s5=np.degrees(np.arctan(np.hypot(*np.gradient(ndi.uniform_filter(z,3),H))));fl=land&(s5<15)&(z>=60)&~grow(sea,300);Y,X=np.nonzero(fl)
    if len(Y):
        r=rise(z,Y,X,16,20,120.)>20;a,b=arcs(r);m=np.zeros(z.shape,bool);g=(b>=1)&(b<=6)&(a==1);m[Y[g],X[g]]=True;lab,k,c=pieces(ndi.binary_opening(m,EIGHT),12);o['bowls']=len(k);o['bowls_high']=int(sum(v>=200 for v in np.atleast_1d(ndi.median(z,lab,k)))) if len(k) else 0
    else:o['bowls']=o['bowls_high']=0
    fl=land&(s5<6)&(z>=10);lab,k,c=pieces(ndi.binary_opening(fl,EIGHT),280);o['flat_basins']=0
    for i in k:
        p=np.argwhere(lab==i);p=p[np.linspace(0,len(p)-1,60).astype(int)];r=rise(z,p[:,0].astype(np.int64),p[:,1].astype(np.int64),16,67,150.)<=67;o['flat_basins']+=int(np.median(r.sum(1))>=12)
    # high gentle ground with an edge that drops away
    lab,k,c=pieces(ndi.binary_opening(land&(s5<10)&(z>=150),EIGHT),110);low=ndi.minimum_filter(z,9);o['plateaus']=0;o['shoulder_ha']=float((land&(s5<12)&(z>=.4*o['top_m'])).sum()*ha)
    for i in k:
        m=lab==i;e=m&~ndi.binary_erosion(m,EIGHT);o['plateaus']+=int((z[e]-low[e]>=60).mean()>=.3)
    rec,order,w,A,L=valleys(z,land,lake,sea,o)
    # lakes
    lab,k,c=pieces(lake,8);K=[];ob=ndi.find_objects(lab);ol={}
    st=sl>=45
    for i in k:
        s_=tuple(slice(max(0,v.start-8),v.stop+8) for v in ob[i-1]);m=lab[s_]==i;p=np.argwhere(m).astype(float);p-=p.mean(0);e=p@np.linalg.svd(p,full_matrices=False)[2].T;ext=np.sort(np.ptp(e,0)+1)[::-1]*H;il=len(pieces(ndi.binary_fill_holes(m)&~m,2)[1]);ring=ndi.binary_dilation(m,iterations=4)&~m;K.append((i,c[i]*ha,float(np.median(z[s_][m])),ext[0],c[i]*H*H/ext[0],il,float(st[s_][ring].mean()),float(ndi.distance_transform_edt(~sea)[s_][m].min()*H) if sea.any() else 1e9))
    a=np.array([v[1:] for v in K]).reshape(-1,7);lv=a[:,1];inland=a[:,6]>150;o['lakes_1ha']=int((a[:,0]>=1).sum());o['tarns']=int(((a[:,0]>=.7)&(a[:,0]<20)&(lv>=200)).sum());o['lakes_10ha']=int((a[:,0]>=10).sum());o['lakes_50ha']=int((a[:,0]>=50).sum());o['long_lakes']=int(((a[:,2]>=1000)&(a[:,2]>=4*a[:,3])).sum());o['lake_km2']=float(a[:,0].sum()/100);o['lakes_with_islands']=int((a[:,4]>0).sum());o['lakes_in_cliffs']=int((a[:,5]>=.3).sum());o['lagoons']=int(((a[:,6]<=300)&(lv<=3)).sum())
    at_=lab.ravel();inflow={};chain=0
    for i in order[::-1]:
        r=rec[i]
        if r<0 or at_[r]==0 or at_[i]==at_[r]:continue
        if A[i]>=.1:inflow[at_[r]]=inflow.get(at_[r],0)+1
    ids=set(int(v) for v in k);o['lakes_2_inflows']=int(sum(inflow.get(i,0)>=2 for i in ids));nxt={}
    for i in ids:
        j=np.flatnonzero((at_==i));r=rec[j];e=j[(r>=0)&(at_[np.maximum(r,0)]!=i)]
        if not len(e):continue
        p=rec[e[A[e].argmax()]];t=0
        while p>=0 and t<70 and L[p]:
            if at_[p] and int(at_[p]) in ids:nxt[i]=int(at_[p]);break
            p=rec[p];t+=1
    o['lake_links']=len(nxt);start=[i for i in nxt if i not in nxt.values()];o['lake_chains']=sum(1 for i in start if nxt.get(nxt[i]) is not None)
    # the shore
    shore=land&ndi.binary_dilation(sea,EIGHT);ring=shore.sum()*H*1.1/1e3;o['shore_km']=float(ring);hi=ndi.maximum_filter(z,5);o['sea_cliff_30m']=float((hi[shore]>=30).mean()) if shore.any() else None;o['sea_cliff_60m']=float((hi[shore]>=60).mean()) if shore.any() else None
    far=ndi.distance_transform_edt(~sea)*H;hi=land&(z>=300)&(far<=1000);lab,k,c=pieces(grow(hi,1000)&shore,17);o['range_to_sea']=len(k)
    oth=(~sea)&~land&(z>0)&(ndi.distance_transform_edt(~land)*H<=3000);lab,k,c=pieces(oth,8,1111);o['islets']=len(k)
    for r,nm in((120,'coves'),(300,'bays'),(750,'inlets')):
        g=shrink(grow(land,r),r)&sea;lab,k,c=pieces(ndi.binary_opening(g,EIGHT) if r>120 else g,int(.5*math.pi*r*r/H/H));o[nm]=len(k);f=0
        if r==750:
            top=ndi.maximum_filter(z[::2,::2],33);top=np.repeat(np.repeat(top,2,0),2,1)[:z.shape[0],:z.shape[1]]
            if top.shape!=z.shape:top=np.pad(top,[(0,z.shape[i]-top.shape[i]) for i in(0,1)],mode='edge')
            for i in k:
                p=np.argwhere(lab==i).astype(float);p-=p.mean(0);e=np.sort(np.ptp(p@np.linalg.svd(p,full_matrices=False)[2].T,0)+1)[::-1]*H;f+=int(e[0]>=3*c[i]*H*H/e[0] and e[0]>=2000 and np.median(top[lab==i])>=300)
            o['fjords']=f
        g=land&~grow(shrink(land,r),r);lab,k,c=pieces(ndi.binary_opening(g,EIGHT) if r>120 else g,int(.5*math.pi*r*r/H/H));o[dict(coves='points',bays='headlands',inlets='capes')[nm]]=len(k)
    return o
def real(part,parts,log=None):
    import rasterio,urllib.request,urllib.error;from rasterio.warp import reproject,Resampling,transform;from rasterio.transform import from_origin;from rasterio.windows import Window;from rasterio.features import rasterize
    os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',VSI_CACHE='TRUE');I=W+'/../isl/';L=json.load(open(I+os.environ.get('FRAME','frame1.json')));L=[q for q in L if 80<=q['area']<=318];L=[L[i] for i in np.random.default_rng(20270102).permutation(len(L))];miss=set()          # half to double the size of ours, in random order, so that any first part of the list is a fair sample
    def src(i,j):
        n='Copernicus_DSM_COG_10_%s%02d_00_%s%03d_00_DEM'%('N' if i>=0 else 'S',abs(i),'E' if j>=0 else 'W',abs(j));u=f'https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif'
        if (i,j) in miss:return None
        try:return rasterio.open('/vsicurl/'+u)
        except rasterio.errors.RasterioIOError:
            try:urllib.request.urlopen(urllib.request.Request(u,method='HEAD'),timeout=30)
            except urllib.error.HTTPError as e:
                if e.code==404:miss.add((i,j));return None
                raise
            raise
    def grid(q,m=3500):
        lon,lat=q['lon'],q['lat'];epsg=(32600 if lat>=0 else 32700)+int((lon+180)//6)+1;P=np.array(q['poly']);px=np.where(P[:,0]>180,P[:,0]-360,P[:,0]);X,Y=map(np.array,transform('EPSG:4326',f'EPSG:{epsg}',px.tolist(),P[:,1].tolist()));x0=math.floor((X.min()-m)/60)*60;y1=math.ceil((Y.max()+m)/60)*60;nx=2*int(math.ceil((X.max()+m-x0)/60));ny=2*int(math.ceil((y1-Y.min()+m)/60));T=from_origin(x0,y1,H,H);z=np.zeros((ny,nx),'f4');wet=np.zeros((ny,nx),'f4')
        bx,by=transform(f'EPSG:{epsg}','EPSG:4326',[x0,x0,x0+H*nx,x0+H*nx],[y1,y1-H*ny,y1,y1-H*ny]);We,Ea,So,N=min(bx)-.01,max(bx)+.01,min(by)-.01,max(by)+.01
        for i in range(math.floor(So),math.floor(N)+1):
            for j in range(math.floor(We),math.floor(Ea)+1):
                s=src(i,j)
                if s is None:continue
                with s:
                    c0=max(0,int((max(We,s.bounds.left)-s.bounds.left)/s.transform.a)-1);c1=min(s.width,int((min(Ea,s.bounds.right)-s.bounds.left)/s.transform.a)+2);r0=max(0,int((s.bounds.top-min(N,s.bounds.top))/-s.transform.e)-1);r1=min(s.height,int((s.bounds.top-max(So,s.bounds.bottom))/-s.transform.e)+2)
                    if c1-c0<2 or r1-r0<2:continue
                    w=Window(c0,r0,c1-c0,r1-r0);a=s.read(1,window=w).astype('f4');t=s.window_transform(w);nd=s.nodata
                if nd is not None:a[a==nd]=np.nan
                f=np.zeros(a.shape,bool);e=a[:,1:]==a[:,:-1];f[:,1:]|=e;f[:,:-1]|=e;g=a[1:]==a[:-1];h=np.zeros(a.shape,bool);h[1:]|=g;h[:-1]|=g;f&=h;lab,n=ndi.label(f);c=np.bincount(lab.ravel());flat=f&(c[lab]>=12)&(a>0)      # lakes are edited to one level
                for v,o,how in((a,z,Resampling.bilinear),(flat.astype('f4'),wet,Resampling.average)):
                    r=np.full((ny,nx),np.nan,'f4');reproject(v,r,src_transform=t,src_crs='EPSG:4326',dst_transform=T,dst_crs=f'EPSG:{epsg}',src_nodata=np.nan,dst_nodata=np.nan,resampling=how);ok=np.isfinite(r);o[ok]=np.maximum(o[ok],r[ok])
        poly=rasterize([({'type':'Polygon','coordinates':[list(zip(X.tolist(),Y.tolist()))]},1)],(ny,nx),transform=T).astype(bool);z=np.maximum(z,0);up=z>.05;lab,n=ndi.label(up);c=np.bincount(lab[poly&up],minlength=n+1);c[0]=0;land=lab==c.argmax();return z,ndi.binary_fill_holes(land),(wet>=.5),~up
    out=[]
    for q in L[part::parts]:
        for t in range(3):
            try:
                z,land,lake,sea=grid(q);sea&=~land;r=measure(z,land,lake&land,sea);r['edge']=bool(land[0].any()|land[-1].any()|land[:,0].any()|land[:,-1].any());break
            except Exception as e:r=dict(error=repr(e)[:200])
        r.update(id=q['id'],coast=q['coast'],lat=q['lat'],lon=q['lon'],area=q['area']);out.append(r);log and (log.write(json.dumps(r,default=float)+'\n'),log.flush());print(q['id'],q['coast'],round(q['area']),r.get('error') or [r[k] for k in('land_km2','top_m','peaks_150','bowls','lakes_1ha','fjords')],flush=True)
    return out
def ours(f):
    """A saved island on 30 m cells: heights read every 10 m from the triangles, then averaged."""
    import feat
    a=np.load(f);xy,T,b,w=a['xy'],a['tri'].astype(np.int64),a['f_bed'].astype(float),a['l_w'].astype(float);oc=a['l_ocean']==1;lk=(a['l_mode']==2)&~oc&(w-b>.08);s=np.where(lk,w,b);s=np.where(oc,np.minimum(b,-.5),np.maximum(s,.3));lo=xy.min(0);n=int(np.ptp(xy,0).max()//30)*3;x,y=(xy-lo).T/10.
    z=np.nan_to_num(feat.paint(x,y,T,s,n),nan=-50.)[::-1];k=np.nan_to_num(feat.paint(x,y,T,lk.astype(float),n))[::-1];return cells(z,k)
def cells(z,k):
    """10 m heights (sea below zero) and lake flags to 30 m cells, rows from the north."""
    n=len(z)//3;m=lambda v:v.reshape(n,3,n,3).mean((1,3));up=m((z>0).astype('f4'))>=.5;z=m(np.maximum(z,0));lab,c=ndi.label(up);c=np.bincount(lab.ravel());c[0]=0;land=ndi.binary_fill_holes(lab==c.argmax());return z.astype('f4'),land,(m(k)>=.5)&land,~up&~land
if __name__=='__main__':
    if sys.argv[1]=='real':real(int(sys.argv[2]),int(sys.argv[3]),open(sys.argv[4],'a'))
    else:json.dump(measure(*ours(sys.argv[2])),open(sys.argv[3],'w'),indent=1,default=float)
