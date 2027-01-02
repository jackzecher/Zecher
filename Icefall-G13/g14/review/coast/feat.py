"""Coastal features counted the same way on formed and surveyed ground.  Heights on a 1 m grid, sea level at zero, 60 m rim left out.

Every definition is a shape on the ground. Nothing here knows how the ground was made, and nothing feeds back into the model."""
import sys,json,heapq,numpy as np,where
from scipy import ndimage as ndi
from numba import njit
RIM=60;EIGHT=np.ones((3,3),bool)
def disk(r):y,x=np.mgrid[-r:r+1,-r:r+1];return y*y+x*x<=r*r
def grow(a,r):return ndi.distance_transform_edt(~a)<=r                 # all ground within r metres
def shrink(a,r):return ndi.distance_transform_edt(np.pad(a,1,constant_values=True))[1:-1,1:-1]>r
def pieces(a,least):
    lab,n=ndi.label(a,EIGHT)
    if not n:return lab,np.array([],int),np.array([],int)
    c=np.bincount(lab.ravel(),minlength=n+1);k=np.nonzero(c>=least)[0];k=k[k>0];return lab,k,c[k]
def sea_of(z):
    lab,k,c=pieces(z<0,1);return lab==k[c.argmax()] if len(k) else np.zeros(z.shape,bool)
@njit(cache=True)
def walk(p,s):
    """Steps of a pair of dividers opened s metres, walked along one line."""
    n=0;x,y=p[0];i=1
    while i<len(p):
        if (p[i,0]-x)**2+(p[i,1]-y)**2>=s*s:
            ax,ay=p[i-1];bx,by=p[i];lo,hi=0.,1.
            for _ in range(30):
                m=.5*(lo+hi)
                if (ax+m*(bx-ax)-x)**2+(ay+m*(by-ay)-y)**2<s*s:lo=m
                else:hi=m
            x,y=ax+hi*(bx-ax),ay+hi*(by-ay);n+=1
        else:i+=1
    return n*s+np.sqrt((p[-1,0]-x)**2+(p[-1,1]-y)**2)
@njit(cache=True)
def highest(z,Y,X,r):
    o=np.empty(len(Y),np.float32)
    for k in range(len(Y)):
        m=np.float32(-9)
        for a in range(max(0,Y[k]-r),min(z.shape[0],Y[k]+r+1)):
            for b in range(max(0,X[k]-r),min(z.shape[1],X[k]+r+1)):
                if (a-Y[k])**2+(b-X[k])**2<=r*r and z[a,b]>m:m=z[a,b]
        o[k]=m
    return o
@njit(cache=True)
def fill(z):
    """Water surface if every hollow filled to its rim."""
    ny,nx=z.shape;w=np.full(z.shape,np.float32(1e9));done=np.zeros(z.shape,np.bool_);h=[(np.float32(0),0,0)];h.pop()
    for i in range(ny):
        for j in range(nx):
            if i==0 or j==0 or i==ny-1 or j==nx-1 or z[i,j]<=-8:w[i,j]=z[i,j];heapq.heappush(h,(w[i,j],i,j))
    while h:
        v,i,j=heapq.heappop(h)
        if done[i,j]:continue
        done[i,j]=True
        for a in(-1,0,1):
            for b in(-1,0,1):
                y,x=i+a,j+b
                if 0<=y<ny and 0<=x<nx and not done[y,x]:
                    n=max(v,z[y,x])
                    if n<w[y,x]:w[y,x]=n;heapq.heappush(h,(n,y,x))
    return w
def shoreline(z,sea):
    """The shore as lines: the main shore and every islet."""
    import contourpy
    y=np.where(sea|(z<0),np.minimum(z,-1e-3),np.maximum(z,1e-3));y=np.where((z<0)&~sea,1e-3,y);return contourpy.contour_generator(z=y).lines(0.)
def measure(z):
    """z: 1 m heights, sea level zero."""
    z=z.astype('f4');sea=sea_of(z);land=~sea;c=(slice(RIM,-RIM),)*2;o={};ha=land[c].sum()/1e4
    line=[q for q in shoreline(z[c],sea[c]) if len(q)>3];ruler=lambda s:sum(walk(q,float(s)) for q in line if np.ptp(q,0).max()>=s);coast=ruler(200)/1e3;o['coast_km']=coast;o['land_ha']=ha
    for s in(3,10,20,40,80):o[f'shore_{s}m']=ruler(s)/1e3/coast          # how crooked the shore is
    lab,k,n=pieces(land,1);main=lab==k[n.argmax()];edge=ndi.binary_dilation(sea)&land;edge[:RIM]=edge[-RIM:]=edge[:,:RIM]=edge[:,-RIM:]=False
    # rocks standing off the shore
    isl=[]
    for q,a in zip(k,n):
        if a<4 or a>5000 or q==k[n.argmax()]:continue
        isl.append((q,a))
    top=ndi.maximum(z,lab,[q for q,_ in isl]) if isl else [];cen=ndi.center_of_mass(lab>0,lab,[q for q,_ in isl]) if isl else []
    inside=[RIM<=y<z.shape[0]-RIM and RIM<=x<z.shape[1]-RIM for y,x in cen];I=[(a,t) for (_,a),t,i in zip(isl,top,inside) if i]
    o['islets']=sum(t>=1 for a,t in I)/coast;o['stacks']=sum(t>=5 and t>=np.sqrt(a/np.pi) for a,t in I)/coast                # a stack: at least 5 m tall and at least as tall as its half-width
    # narrow inlets and narrow points: what closing or opening the land by a disc removes, at least as deep as half the width
    for r in(10,20,40):
        shut=shrink(grow(main,r),r)&sea;l,q,a=pieces(shut[c],int(2*r*r*.5));o[f'inlets_{2*r}m']=len(q)/coast
        kept=grow(shrink(main,r),r);off=main&~kept;l,q,a=pieces(off[c],int(2*r*r*.5));o[f'points_{2*r}m']=len(q)/coast
    # cliffs at the shore
    E=edge[c];m=E.sum();yy,xx=np.nonzero(edge);hi={r:highest(z,yy,xx,r) for r in(10,20,45)}
    o['cliff_5_in_10']=float((hi[10]>=5).mean());o['cliff_10_in_20']=float((hi[20]>=10).mean());o['cliff_10_in_45']=float((hi[45]>=10).mean());o['cliff_20_in_20']=float((hi[20]>=20).mean())
    gy,gx=np.gradient(z);sl=np.degrees(np.arctan(np.hypot(gx,gy)));L=land&(ndi.distance_transform_edt(land)>2);near=L&(ndi.distance_transform_edt(~sea)<=300)
    for d in(30,45,60,70):o[f'steep_{d}']=float((sl[c][near[c]]>=d).mean())                                                      # share of the ground within 300 m of the sea
    o['flat_rim']=float(((z>=-.0)&(z<2)&(sl<6)&land)[c].sum()/1e3/coast)                                                      # low flat ground at sea level (platform or beach), m2 per m of coast
    # re-entrants cut into the 10 m and 30 m contours: gullies and small valleys reaching the coast
    for h in(10,30):
        hl,hk,hn=pieces(z>=h,1)
        if not len(hk):o[f'gullies_{h}']=0.;continue
        H=hl==hk[hn.argmax()];shut=shrink(grow(H,10),10)&~H;l,q,a=pieces((shut&land)[c],100);o[f'gullies_{h}']=len(q)/coast
    # hollows that would hold water between the tide marks
    zone=land&(z<2.5);f=z.copy();f[sea]=-9;dep=(fill(f)-z)*zone;l,q,a=pieces((dep>.1)[c],4);o['pools']=len(q)/coast
    # roughness, as the project's own test does it: height left after removing a 2 m or 10 m blur, by slope
    good=land&(ndi.distance_transform_edt(land)>40);good[:RIM]=good[-RIM:]=good[:,:RIM]=good[:,-RIM:]=False;w=land.astype('f4')
    def blur(s):return ndi.gaussian_filter(np.where(land,z,0),s)/np.maximum(ndi.gaussian_filter(w,s),1e-6)
    a=blur(5);y,x=np.gradient(a);band=np.degrees(np.arctan(np.hypot(x,y)))
    for s in(2,10):
        r=np.abs(z-blur(s))
        for lo_,hi_ in((0,10),(10,20),(20,30),(30,40),(40,60)):
            k=good&(band>=lo_)&(band<hi_);o[f'rough{s}_{lo_}']=float(np.percentile(r[k],75)) if k.sum()>=500 else None
    return o
def coarse(z,cell):
    """The same ground as a mesh of points this far apart would hold it: cell means, joined by straight lines."""
    n=z.shape[0];m=int(round(n/cell));s=n/m;e=np.linspace(0,n,m+1);C=np.pad(np.cumsum(np.cumsum(z.astype('f8'),0),1),((1,0),(1,0)));i=np.arange(n+1)
    A=ndi.map_coordinates(C,np.meshgrid(e,e,indexing='ij'),order=1);q=(A[1:,1:]-A[:-1,1:]-A[1:,:-1]+A[:-1,:-1])/s/s;g=(np.arange(n)+.5)/s-.5
    return ndi.map_coordinates(q,np.meshgrid(g,g,indexing='ij'),order=1,mode='nearest').astype('f4')
@njit(cache=True)
def paint(x,y,tri,f,n):
    """Heights at the centres of 1 m cells, straight lines across each triangle."""
    o=np.full((n,n),np.float32(np.nan))
    for k in range(len(tri)):
        i,j,l=tri[k];ax,ay,bx,by,cx,cy=x[i],y[i],x[j],y[j],x[l],y[l];a0=max(0,int(np.ceil(min(ax,bx,cx)-.5-1e-9)));a1=min(n-1,int(np.floor(max(ax,bx,cx)-.5+1e-9)));b0=max(0,int(np.ceil(min(ay,by,cy)-.5-1e-9)));b1=min(n-1,int(np.floor(max(ay,by,cy)-.5+1e-9)))
        if a0>a1 or b0>b1:continue
        ux,uy,vx,vy=bx-ax,by-ay,cx-ax,cy-ay;q=ux*vy-uy*vx
        if q==0:continue
        for b in range(b0,b1+1):
            for a in range(a0,a1+1):
                px,py=a+.5-ax,b+.5-ay;B=(px*vy-py*vx)/q;G=(ux*py-uy*px)/q
                if B>=-1e-9 and G>=-1e-9 and B+G<=1+1e-9:o[b,a]=f[i]+B*(f[j]-f[i])+G*(f[l]-f[i])
    return o
def formed(p,field='f_bed'):
    z=np.load(p);b=z['box'];xy=z['xy'];v=z[field] if isinstance(field,str) else field(z);return paint(xy[:,0]-b[0],xy[:,1]-b[1],z['tri'],v.astype('f8'),int(b[2]-b[0]))
def surveyed(i,cell=0):
    z=np.load(where.WORK/'real/coasts.npy',mmap_mode='r')[i].astype('f4')+.3;z=np.where(np.isnan(z),-1.7,z);return coarse(z,cell) if cell else z
if __name__=='__main__':
    import os,time;what=sys.argv[1];out=sys.argv[2];t=time.time()
    if what=='real':
        R=[]
        for a in sys.argv[3:]:
            i,c=a.split(':');R.append(dict(coast=int(i),cell=float(c),**measure(surveyed(int(i),float(c)))))
        json.dump(R,open(out,'w'))
    else:json.dump(measure(formed(what)),open(out,'w'),indent=1)
    print(what,'%.0f s'%(time.time()-t))
