"""More items of the list on whole islands, from heights on 30 m cells: river mouths, ground without rivers, spurs that close the view down a valley, and the valley shapes of whole.py. The same way on real islands and on ours.
more.py OUT.jsonl GRID.npz [...]     GRID: z and the masks land, lake, sea (or l, k, s), as keep.py and mosaic.py save them
more.py test                          shapes with a known answer"""
import sys,os,json,numpy as np
from scipy import ndimage as ndi
W=os.environ['COAST_WORK'];sys.path[:0]=[W+'/riv/code',W+'/code']
import riverfeat as R,whole
H=30.
def disk(r):y,x=np.indices((2*r+1,2*r+1))-r;return np.hypot(x,y)<=r
def measure(z,land,lake,sea):
    """River mouths: basins of 3 km2 or more. In an inlet: at most 30 % of the ground within 450 m is sea (54 degrees of open water to either side). On a low point: at least 55 % is sea and the land within 300 m stands below 12 m. Simple: neither."""
    o={};z=np.where(sea,0.,np.maximum(z,0.)).astype('f4');ny,nx=z.shape;rec,order,w,A,L=whole.valleys(z,land,lake,sea,o);S=sea.ravel()
    m=np.flatnonzero(L&(rec>=0)&S[np.maximum(rec,0)]&(A>=3));D15,D10=disk(15),disk(10);est=dlt=0;gy,gx=np.gradient(z,H);tilt=np.degrees(np.arctan(np.hypot(gx,gy)));o['mouth_list']=[]          # basin km2, share of sea, middle height and middle slope of the land within 300 m
    for i in m:
        y,x=divmod(int(i),nx);s=np.s_[max(0,y-15):y+16,max(0,x-15):x+16];d=D15[max(0,15-y):15+ny-y,max(0,15-x):15+nx-x];q=sea[s][d].mean();s2=np.s_[max(0,y-10):y+11,max(0,x-10):x+11];d2=D10[max(0,10-y):10+ny-y,max(0,10-x):10+nx-x]&land[s2];h=float(np.median(z[s2][d2]));est+=q<=.3;dlt+=(q>=.55)&(h<12);o['mouth_list'].append([round(float(A[i]),1),round(float(q),2),round(h,1),round(float(np.median(tilt[s2][d2])),1)])
    o['mouths_3km2']=len(m);o['estuaries']=int(est);o['deltas']=int(dlt);o['simple_mouths']=float(1-(est+dlt)/len(m)) if len(m) else None
    big=(A>=5)&L;o['far_from_rivers']=float((ndi.distance_transform_edt(~big.reshape(z.shape))[land]*H>1500).mean()) if big.any() else 1.
    # the view down a valley: from 15 m above the stream to 15 m above the same stream 600 m farther down. Closed where ground stands in the way
    cells,at,into=R.stems(np.where(L&S[np.maximum(rec,0)],-1,rec),order,np.where(L,A,0),1.);y,x=cells//nx,cells%nx;n=shut=0;lk=lake.ravel()
    for s,e in zip(at[:-1],at[1:]):
        if e-s<25:continue
        yy,xx,c=y[s:e].astype(float),x[s:e].astype(float),cells[s:e];zz=w[c];d=np.r_[0,np.cumsum(np.hypot(np.diff(xx),np.diff(yy)))]*H      # from the mouth up
        for k in range(20,e-s,3):
            if A[c[k]]>15 or zz[k]<30:continue
            j=int(np.searchsorted(d,d[k]-600.))
            if d[k]-d[j]<540 or lk[c[j]] or lk[c[k]]:continue
            t=np.linspace(0,1,21)[1:-1];v=ndi.map_coordinates(z,[yy[k]+(yy[j]-yy[k])*t,xx[k]+(xx[j]-xx[k])*t],order=1);n+=1;shut+=bool((v>zz[k]+(zz[j]-zz[k])*t+15).any())
    o['views']=n;o['closed_views']=float(shut/n) if n>=8 else None;return o
def grid(f):
    a=np.load(f);p=('land','lake','sea') if 'land' in a.files else tuple('lks');return a['z'].astype('f4')*(.1 if a['z'].dtype.kind=='i' else 1),*[a[k] for k in p]
def test():
    n=400;y,x=np.indices((n,n))*1.;ok=True
    def say(t,c):nonlocal ok;ok&=bool(c);print('pass' if c else 'FAIL',t)
    K=('mouths_3km2','estuaries','deltas','simple_mouths','views','closed_views','stream_km');short=lambda r:{k:r[k] if not isinstance(r[k],float) else round(r[k],2) for k in K}
    def island(coast,valley,side=3.,half=197):          # land north of the line y=coast(x), one river down the middle
        land=y<coast(x);z=np.where(land,2+(coast(x)-y)*.9+np.abs(x-valley(y))*side,0);land[:3]=False;land&=np.abs(x-200)<=half;z[~land]=0;return z,land,np.zeros((n,n),bool),~land
    r=measure(*island(lambda x:300+0*x,lambda y:200+0*y));say(f"straight shore: simple mouth, the whole river is followed {short(r)}",r['mouths_3km2']>=1 and r['simple_mouths']==1 and r['closed_views']==0 and 8.5<r['stream_km']<9.3)
    z,l,k,s=island(lambda x:300+0*x,lambda y:200+0*y);c=(np.abs(x-200)<=4)&(y>250);l=l&~c;s=~l;z=np.where(s,0,np.where(y<250,z,np.maximum(3+np.minimum(np.abs(x-200)-4,300-y)*3.,1)));r=measure(z,l,k,s);say(f"river into a narrow inlet {short(r)}",r['estuaries']==1)
    lobe=(np.hypot(x-200,y-300)<=14);z,l,k,s=island(lambda x:300+0*x,lambda y:200+0*y);l=l|lobe;s=~l;z=np.where(lobe&(y>=285),.3+(315-y)*.1+np.abs(x-200)*.05,z);z[s]=0;r=measure(z,l,k,s);say(f"river on a low lobe {short(r)}",r['deltas']==1)
    r=measure(*island(lambda x:300+0*x,lambda y:200+np.round(5*np.sin(2*np.pi*y/34)),20.,60));say(f"winding valley between spurs {short(r)}",r["closed_views"]>.7);r=measure(*island(lambda x:300+0*x,lambda y:200+np.round(5*np.sin(2*np.pi*y/160)),12.,60));say(f"gently bent valley {short(r)}",r['closed_views']<.3)
    say(f"far from rivers {r['far_from_rivers']:.2f}",0<r['far_from_rivers']<.9);sys.exit(0 if ok else 1)
if __name__=='__main__':
    if sys.argv[1]=='test':test()
    with open(sys.argv[1],'a') as f:
        for p in sys.argv[2:]:
            try:r=measure(*grid(p))
            except Exception as e:r=dict(error=repr(e))
            r['id']=os.path.basename(p)[:-4];f.write(json.dumps(r)+'\n');f.flush()
