"""Random 1.92 km squares of real coast that meet the rule used for our own: 35-65% land, the rest open sea, at least 30% of the
shore rising 10 m within about 45 m, at least 10% of it low. The draw uses the same number, 20270102."""
import json,os,numpy as np,rasterio
from scipy import ndimage as ndi
from concurrent.futures import ThreadPoolExecutor
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tiff')
U='https://nz-elevation.s3.ap-southeast-2.amazonaws.com/southland/southland_2020-2023/dem_1m/2193/'
R=np.load('prev.npy',allow_pickle=True);b=np.array([r[2] for r in R if np.isnan(r[3]).any()]);x0,y0,x1,y1=b[:,0].min(),b[:,1].min(),b[:,2].max(),b[:,3].max()   # as sea.py
ny,nx=int((y1-y0)/32)+1,int((x1-x0)/32)+1;Z=np.full((ny,nx),np.nan,'f4')
for t,k,b,a in R:
    a=a[::2,::2];i,j=int(round((y1-b[3])/32)),int(round((b[0]-x0)/32))
    if i<0 or j<0 or i>=ny or j>=nx:continue
    Z[i:i+a.shape[0],j:j+a.shape[1]]=a[:ny-i,:nx-j]
del R
G=np.load('glo.npy');gap=np.isnan(Z)
open_=gap&(np.abs(G)<.01);sea=ndi.binary_propagation(open_,mask=open_|(Z<-.3))   # the survey also covers some water; mean sea level is near -0.3 m in its height system
ground=(~gap)&~sea
top=ndi.maximum_filter(np.where(ground,Z,-99),3);shore=ground&ndi.binary_dilation(sea);n_=60;S=lambda a:ndi.uniform_filter(a.astype('f4'),n_,mode='constant')
land,water,ns=S(ground),S(sea),S(shore);rise,low=shore&(top>=10),shore&(top<4);print('shore cells',shore.sum(),'rising %.2f low %.2f'%(rise.sum()/shore.sum(),low.sum()/shore.sum()))
rows=[];h=n_//2
for i in range(h,ny-h,7):
    for j in range(h,nx-h,7):
        if not(.35<=land[i,j]<=.65 and land[i,j]+water[i,j]>.97 and ns[i,j]*n_*n_>=30):continue
        w=(slice(i-h,i+h),slice(j-h,j+h));m=shore[w].sum();c,f=rise[w].sum()/m,low[w].sum()/m
        if c<.3 or f<.1:continue
        ci,cj=[int(v) for v in ndi.center_of_mass(sea[w])];ci+=i-h;cj+=j-h;op=0                 # share of 32 directions with 9 km of open water
        for d in np.arange(32)*np.pi/16:
            r=np.arange(1,9000//32);p,q=(ci+np.rint(np.sin(d)*r)).astype(int),(cj+np.rint(np.cos(d)*r)).astype(int);k=(p>=0)&(p<ny)&(q>=0)&(q<nx);op+=not ground[p[k],q[k]].any()
        rows.append((i,j,float(land[i,j]),float(c),float(f),op/32))
print('real squares that qualify',len(rows));rows=[r for r in rows if r[5]>=.25];print('and with 9 km of open water over a quarter of all directions',len(rows))
o=np.random.default_rng(20270102).permutation(len(rows));use=[]
for k in o:
    if all(max(abs(rows[k][0]-rows[u][0]),abs(rows[k][1]-rows[u][1]))>=n_ for u in use):use.append(k)
    if len(use)==20:break
T=np.load('prev.npy',allow_pickle=True);T=[(r[0],r[2]) for r in T]
def read(k):
    i,j=rows[k][:2];X0,Y1=x0+(j-h)*32,y1-(i-h)*32;z=np.full((1920,1920),np.nan,'f4')
    for t,b in T:
        if b[2]<=X0 or b[0]>=X0+1920 or b[3]<=Y1-1920 or b[1]>=Y1:continue
        with rasterio.open('/vsicurl/'+U+t+'.tiff') as s:
            c0,c1=max(0,int(X0-b[0])),min(s.width,int(X0+1920-b[0]));r0,r1=max(0,int(b[3]-Y1)),min(s.height,int(b[3]-Y1+1920));a=s.read(1,window=((r0,r1),(c0,c1))).astype('f4');a[a==s.nodata]=np.nan
            z[int(Y1-b[3])+r0:int(Y1-b[3])+r1,int(b[0]-X0)+c0:int(b[0]-X0)+c1]=a
    return dict(x0=X0,y1=Y1,land=rows[k][2],cliff=rows[k][3],low=rows[k][4],open=rows[k][5]),np.round(z,2)
with ThreadPoolExecutor(5) as p:Q=list(p.map(read,use))
np.save('coasts.npy',np.array([q[1] for q in Q]));json.dump([q[0] for q in Q],open('coasts.json','w'),indent=1)
for q in Q:print({k:round(v,2) for k,v in q[0].items()},'lowest %.2f highest %.0f empty %.2f'%(np.nanmin(q[1]),np.nanmax(q[1]),np.isnan(q[1]).mean()))
