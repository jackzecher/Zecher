"""Terrain types and potential habitat. Reads final conditions, never edits terrain.

Usage: python engine/kinds.py stage6.npz [ground.png] [--json diagnostics.json]
"""
import numpy as np
import world
import habitat
from scipy.spatial import cKDTree

NAMES=['open sea','lagoon, estuary, lake','tidal flat and salt marsh','beach','dunes','river bed','floodplain','swamp and bog','gravel plain and fan','forest ground','scrub and tussock','bare rock and scree','open grassland']
COL=np.array([[38,84,124],[92,160,190],[150,150,110],[243,226,170],[226,196,120],[120,170,205],[168,196,110],[96,128,104],[196,190,150],[74,112,66],[150,152,96],[176,170,164],[229,195,100]],float)

def slopes(M,b):
    """Least-squares plane on the irregular one-ring. Return slope and
    north-facing fraction of the unit normal. A flat floor has zero aspect.
    """
    src=np.repeat(np.arange(M.N),np.diff(M.p))
    dx=(M.xy[M.nb,0]-M.xy[src,0])/M.L
    dy=(M.xy[M.nb,1]-M.xy[src,1])/M.L
    dz=(b[M.nb]-b[src])/M.L
    def sums(a):
        return np.bincount(src,weights=a,minlength=M.N)
    xx,xy,yy=sums(dx*dx),sums(dx*dy),sums(dy*dy)
    xz,yz=sums(dx*dz),sums(dy*dz)
    det=np.maximum(xx*yy-xy*xy,1.e-12)
    gx=(xz*yy-yz*xy)/det
    gy=(yz*xx-xz*xy)/det
    grade=np.hypot(gx,gy)
    return src,grade,-gy/np.sqrt(1.+grade*grade)

def kinds(I, with_habitat=False):
    M=I.mesh
    f,L=I.f,I.last
    b=f['bed']
    sea=world.sealevel(I.t)
    h=b-sea
    src,grade,north=slopes(M,b)
    deg=np.degrees(np.arctan(grade))
    ocean=L['ocean']==1
    ice=L['mode']==1
    lake=(~ocean)&(~ice)&(L['w']-b>=.05)
    wet=ocean|lake|ice
    sed=f['sed']
    Q=np.maximum(0.,L['Q']/3.156e7)
    # Fractional channel footprint, even for narrow perennial threads.
    river_fraction=np.minimum(1.,7.8*np.sqrt(Q/np.maximum(M.area,1.)))
    river_fraction[Q<.03]=0.
    shore=np.zeros(M.N,bool)
    marine_edge=ocean[M.nb]&~ocean[src]
    shore[src[marine_edge]]=True
    ex=np.zeros(M.N)
    np.maximum.at(ex,src[marine_edge],I.expo[M.nb[marine_edge]])
    spray=np.zeros(M.N)
    coast=np.flatnonzero(shore)
    low=np.flatnonzero((h<160.)&~wet)
    if coast.size and low.size:
        dist,j=cKDTree(M.xy[coast]).query(M.xy[low])
        spray[low]=np.clip(ex[coast[j]],0,1)*np.exp(-dist/180.-np.maximum(0,h[low])/23.)
    # Development states without coupled hydrology can be visualized, but
    # absence of a field must be explicit in the diagnostic report.
    r=np.maximum(I.rainN,0.)
    depth=f.get('wtdepth')
    if depth is None:
        depth=(.4+sed*.55)*(1+grade)/(.25+r*.5)
    drought=f.get('drought')
    if drought is None:
        drought=np.clip(1-r/.8,0.,1.)
    flood=f.get('floodfreq',0.)
    blanket=f.get('overbank',0.)
    shift=-getattr(I,'par',{}).get('dT',7.5)*world.cold(I.t)**.8+(2.5 if I.t<-2.7e6 else 0.)
    eco=habitat.succession(elevation=h,grade=grade,northness=north,sediment=sed,
       rain=r,depth=depth,drought=drought,submerged=river_fraction,
       floodfreq=flood,floodage=f.get('floodage',1.e6),scarage=f.get('scar',1.e6),
       overbank=blanket,spray=spray,water=wet,climate_shift=shift)
    # A single kind map prioritizes physical substrates and standing water.
    # The separate fractional layer retains vegetation on depositional land.
    K=np.take([9,10,12,7,11],np.argmax([eco[k] for k in ('forest','shrub','grass','wet','bare')],axis=0))
    K[(sed>4)&(deg<9)&(h>0)&(eco['wet']<.5)]=8
    # Require one day per year of modeled exposure plus documented deposition.
    K[(flood>=1./365.)&(blanket>0.)&(h>0)&(eco['wet']<.5)]=6
    K[(f.get('dune',0.)>.5)&~wet]=4
    K[(Q>.4)&~wet]=5
    K[shore&(h<2.6)&(sed>.5)&(ex>.1)&~wet]=3
    K[lake]=1
    K[ice]=11
    K[ocean]=0
    K[ocean&(I.expo<.06)&(h>-25)&(h<=-1)]=1
    # Filled height is the minimum downstream spill stage. Exclude flats
    # separated from the sea by a sill higher than modelled high tide.
    tidal=(h>-1.)&(L['w']<=sea+1.)&(sed>.4)&(np.where(ocean,I.expo,ex)<.08)&~lake&~ice
    K[tidal]=2
    if with_habitat:
        return K,h,ocean,eco
    return K,h,ocean

def diagnostic(I,eco):
    """Metric grids follow the 23.04 km evaluation area. Report terrestrial
    fractions with flooded cells excluded. Never infer lake extent from color.
    """
    m=I.mesh
    def grid(v):
        return m.grid(1920,v)[384:1536,384:1536]
    truth=['wtdepth','drought','floodfreq','floodage','overbank']
    absent=[k for k in truth if k not in I.f]
    z=grid(I.f['bed'])-world.sealevel(I.t)
    depth=grid(np.where(I.last['mode']==1,0.,np.maximum(0.,I.last['w']-I.f['bed'])))
    gr=grid(eco['grass'])
    def mean60(v):
        return v.reshape(384,3,384,3).mean((1,3))
    return dict(interpretation='potential fractional cover, uncalibrated',missing_drivers=absent,
                grid20=habitat.metrics(z,depth,gr,20),
                grid60=habitat.metrics(mean60(z),mean60(depth),mean60(gr),60))

def table(I,K,h,oc):
    A=I.mesh.area; T=A[(~oc)|(K==2)].sum(); return {n:(A[K==i].sum()/1e6,100*A[K==i].sum()/T) for i,n in enumerate(NAMES) if i}
def shoreline(I,K,h):
    """Share of the open shoreline by what stands behind it"""
    M=I.mesh;src=np.repeat(np.arange(M.N),np.diff(M.p));oc=I.last['ocean']==1;e=(oc[src])&(~oc[M.nb]);ln=np.bincount(M.nb[e],M.fw[e],M.N);k=np.flatnonzero(ln);from scipy.spatial import cKDTree
    t=cKDTree(M.xy);top=np.array([h[j].max() for j in t.query_ball_point(M.xy[k],90.)]); c=np.where(np.isin(K[k],[3,4]),0,np.where(np.isin(K[k],[2]),1,np.where(top>60,2,np.where(top>15,3,4)))); w=np.bincount(c,ln[k],5); return dict(zip(['sand','marsh and flat','cliff over 60 m','bluff 15 to 60 m','low rock and gravel'],100*w/w.sum()))
def draw(I,K,o,n=1920,crop=(320,1600)):
    from plate import shade; from PIL import Image,ImageDraw; M=I.mesh; b=M.grid(n,I.f['bed'])-world.sealevel(I.t); t,wa,wb=M.maps[n]; f=M.tri[t]; pick=np.where((wa>=wb)&(wa>=1-wa-wb),f[:,0],np.where(wb>=1-wa-wb,f[:,1],f[:,2])); k=K[pick].reshape(n,n); dx=38400/n
    s=.35+.85*shade(np.maximum(b,-60)*1.3,dx,315,40)[...,None]; im=COL[k]*s; d=np.clip(-b/120,0,1)[...,None]; im=np.where((k==0)[...,None],COL[0]*(1-.55*d),im); a,c=crop; im=np.clip(im[a:c,a:c][::-1],0,255).astype('u1'); im=Image.fromarray(im).resize((1280,1280)); D=ImageDraw.Draw(im); from PIL import ImageFont
    try: F=ImageFont.truetype('DejaVuSans.ttf',19)
    except OSError: F=ImageFont.load_default()
    for i,nm in enumerate(NAMES): D.rectangle([14,14+27*i,36,34+27*i],fill=tuple(int(q) for q in COL[i]),outline=(255,255,255)); D.text((44,13+27*i),nm,fill=(255,255,255),font=F)
    im.save(o)
if __name__=='__main__':
    import json, argparse
    from pathlib import Path
    import form
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('state')
    parser.add_argument('image',nargs='?')
    parser.add_argument('--json')
    args=parser.parse_args()
    I=form.Island.load(args.state,Path(args.state).parent)
    with np.load(args.state,allow_pickle=False) as z:
        I.last={k[2:]:z[k] for k in z.files if k.startswith('l_')}
        I.rainN=I.mesh.node(I.R)
        I.expo=z['expo']
    K,h,oc,e=kinds(I,with_habitat=True)
    tb=table(I,K,h,oc)
    for key,val in tb.items():
        print('%-28s %7.2f km2 %6.1f %%'%(key,*val))
    sh=shoreline(I,K,h)
    print('shoreline:',{k:round(float(x),1) for k,x in sh.items()})
    if args.image: draw(I,K,args.image)
    if args.json:
        out=diagnostic(I,e)
        out['surface_type_km2']={k:float(v[0]) for k,v in tb.items()}
        out['shoreline_pct']={k:float(v) for k,v in sh.items()}
        Path(args.json).write_text(json.dumps(out,indent=2,allow_nan=False))
        print(out['grid60'])
