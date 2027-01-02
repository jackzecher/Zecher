"""Registered views of the archived surface. North up. All samples use native faces."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
from numba import njit
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'ecology'))
from observer import COVERS, Field

PIGMENT = dict(forest=(48,93,72),shrub=(112,138,87),grass=(195,192,111),
               wet=(87,142,131),bare=(174,160,139))
LIGHTS = (315,45)

@njit
def light(z, spacing, east, elev=38.):
    """Directional, unexaggerated normals and a horizon sweep at 45° or 315°."""
    if abs(east)!=1 or spacing<=0 or not (0.<elev<90.):raise ValueError('bad light')
    c=np.cos(np.radians(elev))/np.sqrt(2.)
    s=np.sin(np.radians(elev))
    rise=s*spacing/c
    h,w=z.shape
    shade=np.empty_like(z)
    last=z[0].copy()
    for y in range(h):
        current=z[y].copy()
        for x in range(w):
            l,r=max(0,x-1),min(w-1,x+1)
            t,b=max(0,y-1),min(h-1,y+1)
            sx=(z[y,r]-z[y,l])/((r-l)*spacing)
            sy=(z[t,x]-z[b,x])/((b-t)*spacing)
            dot=(s-c*(sx*east+sy))/np.sqrt(1.+sx*sx+sy*sy)
            occ=0.
            if y>0 and 0<=x+east<w:
                above=last[x+east]-rise
                current[x]=max(current[x],above)
                occ=min(1.,max(0.,(above-z[y,x])/(spacing*.5)))
            # Relative to the same pigment on unobstructed level ground.
            shade[y,x]=np.sqrt((.17+max(0.,dot)*(1.-.86*occ))/(.17+s))
        last=current
    return shade

def ramp(a,knots,colours):
    return np.stack([np.interp(a,knots,q).astype('f4') for q in zip(*colours)],axis=-1)

def write(out,name,rgb):
    a=Image.fromarray(np.uint8(np.clip(rgb+.5,0,255)))
    a.save(out/(name+'.webp'),quality=93,method=4)
    a.thumbnail((880,880),Image.Resampling.LANCZOS)
    a.save(out/(name+'.jpg'),quality=93)

def render(root,seed,out,dx=10):
    with np.load(root/str(seed)/'stage6.npz',allow_pickle=False) as f:
        xy,tri,bed,sed,stage,mode,sea=(f[k] for k in
           ('xy','tri','f_bed','f_sed','l_w','l_mode','l_ocean'))
        sea=sea.astype(bool)
        if int(f['seed'])!=seed or float(f['t'])!=0:raise ValueError('modern state')
    with (root/str(seed)/'stage6.npz').open('rb') as fp:
        identity=hashlib.file_digest(fp,'sha256').hexdigest()
    # Keep the native square window unless the actual land requires more.
    margin=float(abs(xy[~sea]-19200.).max())
    half=max(12800,int(np.ceil((margin+150)/dx))*dx)
    n=2*half//dx
    origin=19200.-half
    field=Field(xy,tri,origin=origin,n=n,dx=float(dx))
    def project(x):return field(x).astype('f4')
    print(seed,'registered',n,dx,origin,flush=True)
    z=project(bed)
    sea_fraction=project(sea)
    ocean=sea_fraction>=.5
    ice=(mode==1)&~sea
    frozen=project(ice)>=.5
    lake=(~sea)&(~ice)&(stage-bed>=.05)
    pond=project(lake)>=.5
    water=pond|ocean
    # The observer measures bare terrain, not water surface slope.
    height=project(np.where(sea,0.,np.where(lake,stage,bed)))
    relief=ramp(z,[0,40,250,700,1300,2000],[(136,151,141),(163,175,161),
          (190,190,163),(198,176,148),(217,207,187),(245,245,237)])
    az=light(height,dx,-1)
    sea_rgb=ramp(z[water],[-500,-120,-25,-5,0,25],
          [(12,31,47),(15,49,69),(28,81,98),(44,108,120),(70,136,139),(70,136,139)])
    sea_rgb[pond[water]]=[63,136,159]
    def composite(rgb,name,shade):
        rgb=rgb*shade[...,None]
        rgb[water]=sea_rgb
        write(out,name,rgb)
    composite(relief,'nw',az)
    composite(relief,'ne',light(height,dx,1))
    del relief
    with np.load(out/'cover.npz',allow_pickle=False) as f:
        if f['input_sha256'].item()!=identity:raise ValueError('vegetation mismatch')
        pigment=np.zeros((len(xy),3),np.float32)
        for name in COVERS:pigment+=f[name][:,None]*np.array(PIGMENT[name],'f4')
        np.testing.assert_allclose(sum(f[k] for k in COVERS),1.,atol=2.e-7,rtol=0.)
        # Land cover is undefined on the sea mask. Normalize the terrestrial fraction
        # when interpolating a shoreline face.
        pigment[sea]=0.
        pigment[ice]=[223,236,238]
    rgb=np.stack([project(p) for p in pigment.T],axis=-1)
    rgb/=np.maximum(.5,1.-sea_fraction)[...,None]
    composite(rgb,'habitat',az)
    del rgb
    # Map sediment thickness without changing the ground or the measurement basis.
    cover=project(sed)
    if np.nanmin(cover)<-1.e-5:raise ValueError('negative layer')
    colour=ramp(cover,[0,.1,.5,2.,10.,50.,150.],
             [(69,75,88),(106,104,110),(152,132,109),(207,165,106),
              (233,201,145),(244,229,187),(252,248,223)])
    composite(colour,'sediment',az)
    meta=dict(seed=seed,origin=origin,world=2*half,dx=dx,width=n,palette=PIGMENT,
        lights=LIGHTS,altitude=38,ice_pixels=int(frozen.sum()),lake_pixels=int(pond.sum()),
        ocean_pixels=int(ocean.sum()),identity=identity)
    (out/'raster.json').write_text(json.dumps(meta,indent=1)+'\n')
    print(seed,'done',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('seed',type=int)
    p.add_argument('out',type=Path)
    p.add_argument('--dx',type=int,default=10,choices=(10,20))
    render(**vars(p.parse_args()))
