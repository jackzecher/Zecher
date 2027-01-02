"""Random 1.92 km squares of real river country that meet the same three rules as our own. Discharge is not surveyed, so a river counts by its catchment:
our rivers of 0.1, 0.5 and 1 m3/s drain 0.64, 3.2 and 6.4 km2 (middle runoff 4.9 m a year). Mountain and steep squares come from eastern Fiordland, which is wet, glaciated hard rock like the island."""
import numpy as np,json,os,rasterio
from scipy import ndimage as ndi
from concurrent.futures import ThreadPoolExecutor
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tiff')
U='https://nz-elevation.s3.ap-southeast-2.amazonaws.com/southland/southland_2020-2023/dem_1m/2193/'
Z=np.load('lidar32.npy');A=np.load('area32.npy');x0,y1=1146400.,5046000.;ny,nx=Z.shape;n=60;box=lambda a:ndi.uniform_filter(a.astype('f4'),n,mode='constant')[::8,::8]
cov=box(np.isfinite(Z));z=np.where(np.isfinite(Z),Z,0);b80=ndi.uniform_filter(z,3);gy,gx=np.gradient(b80,32.);tilt=np.degrees(np.arctan(np.hypot(gx,gy)));flat=(ndi.maximum_filter(z,3)-ndi.minimum_filter(z,3)<.05);G=box(tilt<6);lake=box(flat)
km=lambda t:box((A>=t)&~flat)*n*n*32*1.2/1e3                                  # cells on rivers, in km (a diagonal step is longer)
r1,r2,r3=km(.64),km(3.2),km(6.4);J,I=np.meshgrid(np.arange(0,nx,8),np.arange(0,ny,8));X,Y=x0+J*32,y1-I*32;ok=(cov>.999)&(lake<.1)
hi=ndi.percentile_filter(z[::4,::4],98,15)[::2,::2];lo=ndi.percentile_filter(z[::4,::4],2,15)[::2,::2];H=(hi-lo)[:I.shape[0],:I.shape[1]]
west=(X<1195000)&(Y>4905000)
P=dict(mountain=ok&west&(r2>=1.5)&(H>=300),steep=ok&west&(r1>=1.5)&(H>=600)&(G<=.1),lowland=ok&(r3>=1.5)&(G>=.5)&(box(A>300)==0))    # no river far larger than any on the island
g=np.random.default_rng(20270102);T=[(r[0],r[2]) for r in np.load('../../real/prev.npy',allow_pickle=True)];D=[]
for k,m in P.items():
    c=np.argwhere(m);c=c[g.permutation(len(c))];use=[]
    for i,j in c:
        if all(max(abs(i-a),abs(j-b))*8>=n for a,b in use):use.append((i,j))
        if len(use)==12:break
    print(k,'places that qualify',len(c),'drawn',len(use));D+=[dict(kind=k,x0=float(x0+(j*8-n//2)*32),y1=float(y1-(i*8-n//2)*32),relief=float(H[i,j]),gentle=float(G[i,j]),km=[float(q[i,j]) for q in(r1,r2,r3)],lake=float(lake[i,j])) for i,j in use]
def read(d):
    X0,Y1=d['x0'],d['y1'];q=np.full((1920,1920),np.nan,'f4')
    for t,b in T:
        if b[2]<=X0 or b[0]>=X0+1920 or b[3]<=Y1-1920 or b[1]>=Y1:continue
        with rasterio.open('/vsicurl/'+U+t+'.tiff') as s:
            c0,c1=max(0,int(X0-b[0])),min(s.width,int(X0+1920-b[0]));r0,r1_=max(0,int(b[3]-Y1)),min(s.height,int(b[3]-Y1+1920));a=s.read(1,window=((r0,r1_),(c0,c1))).astype('f4');a[a==s.nodata]=np.nan
            q[int(Y1-b[3])+r0:int(Y1-b[3])+r1_,int(b[0]-X0)+c0:int(b[0]-X0)+c1]=a
    return np.round(q,2)
with ThreadPoolExecutor(8) as p:Q=list(p.map(read,D))
np.save('rivers.npy',np.array(Q));
for d,q in zip(D,Q):d['empty']=float(np.isnan(q).mean());i,j=int(round((y1-d['y1'])/32)),int(round((d['x0']-x0)/32));d['ij']=[i,j]
rec=np.load('rec32.npy',mmap_mode='r')
for d in D:                                                                    # rivers that cross into the square, as (metres from the north edge, metres from the west edge, km2)
    i,j=d['ij'];y,x=np.mgrid[i-1:i+61,j-1:j+61];k=(y*nx+x).ravel();r=rec[k];inn=lambda q:(q//nx>=i)&(q//nx<i+60)&(q%nx>=j)&(q%nx<j+60);m=~inn(k)&(r>=0);m[m]=inn(r[m]);d['inflow']=[[float((b//nx-i+.5)*32),float((b%nx-j+.5)*32),float(A[a//nx,a%nx])] for a,b in zip(k[m],r[m]) if A[a//nx,a%nx]>=.005]
json.dump(D,open('rivers.json','w'),indent=1)
for k in P:print(k,'relief',[round(d['relief']) for d in D if d['kind']==k],'gentle',[round(d['gentle'],2) for d in D if d['kind']==k],'empty',max(d['empty'] for d in D if d['kind']==k))
