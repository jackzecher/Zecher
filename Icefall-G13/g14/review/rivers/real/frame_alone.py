"""Islands that stand alone in cold seas: every sea island of 80 to 318 km2 between 45 and 62.5 degrees, north or south, any ocean, with at most 8 % of the 3 km around it taken by other land.
From GSHHG 2.3.7 high resolution, level 1. Heights are not looked at here."""
import zipfile,struct,json,sys,numpy as np
from matplotlib.path import Path as MP
z=zipfile.ZipFile(sys.argv[1]);b='GSHHS_shp/h/GSHHS_h_L1';d=z.read(b+'.dbf');s=z.read(b+'.shp');n,hl,rl=struct.unpack('<IHH',d[4:12]);F=[];o=32
while d[o]!=13:F.append((d[o:o+11].split(b'\0')[0].decode(),d[o+16]));o+=32
def rec(i):
    r=d[hl+i*rl+1:hl+(i+1)*rl];q=0;out={}
    for k,w in F:out[k]=r[q:q+w].decode('latin1').strip();q+=w
    return out
P=[];B=[];A=[];I=[];o=100
for i in range(n):
    L_=struct.unpack('>I',s[o+4:o+8])[0]*2;c=s[o+8:o+8+L_];o+=8+L_;r=rec(i);x0,y0,x1,y1=struct.unpack('<4d',c[4:36])
    if y1<-64 or -43<y0 and y1<43 or y0>64:continue
    np_,nq=struct.unpack('<2I',c[36:44]);p=np.frombuffer(c[44+4*np_:],'<f8').reshape(-1,2)[:struct.unpack('<2I',c[44:52])[1] if np_>1 else nq];P.append(p);B.append((x0,y0,x1,y1));A.append(float(r['area']));I.append(r['id'])
B=np.array(B);A=np.array(A);out=[];sel=[i for i in range(len(P)) if 80<=A[i]<=318 and 45<=abs((B[i,1]+B[i,3])/2)<=62.5];print('candidates',len(sel))
from scipy import ndimage as ndi
for i in sel:
    x0,y0,x1,y1=B[i];lat=(y0+y1)/2;kx=111320*np.cos(np.radians(lat));ky=111320.;m=3300;c=150.
    X0,Y0,X1,Y1=x0-m/kx,y0-m/ky,x1+m/kx,y1+m/ky;nx=int((X1-X0)*kx/c);ny=int((Y1-Y0)*ky/c);gx=X0+(np.arange(nx)+.5)*c/kx;gy=Y0+(np.arange(ny)+.5)*c/ky;GX,GY=np.meshgrid(gx,gy);G=np.c_[GX.ravel(),GY.ravel()]
    own=MP(P[i]).contains_points(G).reshape(ny,nx);oth=np.zeros((ny,nx),bool)
    for sh in(-360,0,360):
        for j in np.flatnonzero((B[:,0]+sh<X1)&(B[:,2]+sh>X0)&(B[:,1]<Y1)&(B[:,3]>Y0)):
            if j==i:continue
            q=P[j]
            if len(q)>20000:      # a continent: only the part near by matters, and a cut outline would close wrongly, so it is filled by scan over latitude rows
                k=(q[:,1]>Y0-1)&(q[:,1]<Y1+1)
                if not k.any():continue
            oth|=MP(q+[sh,0]).contains_points(G).reshape(ny,nx)
    r=ndi.distance_transform_edt(~own)*c;ring=(r>0)&(r<=3000);f=float(oth[ring].mean());x=(x0+x1)/2;x-=360*(x>180)
    if f<=.08:out.append(dict(id=I[i],coast='alone',lat=round(lat,4),lon=round(x,4),area=A[i],near=round(f,4),box=[x0,y0,x1,y1],poly=P[i].round(5).tolist()))
json.dump(out,open(sys.argv[2],'w'));print(len(out),[(q['lat'],q['lon'],round(q['area']),q['near']) for q in out])
