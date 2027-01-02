#!/usr/bin/env python3
"""L1c. Read a local tile cache. No network, image exports or project execution."""
from argparse import ArgumentParser
from base64 import b64encode
import json
from pathlib import Path
import zlib
import numpy as np
from scipy import ndimage as ndi
import survey as s

# Window and tile parameters from 222b024, Icefall-G13/g14/review/real_islands.py
AREAS = {
    'Stewart':(-46.99,167.85,50,32758), 'Auckland':(-50.72,166.10,32,32758),
    'Great Barrier':(-36.20,175.42,26,32760), 'Arran':(55.58,-5.24,20,32630),
    'Mull':(56.43,-5.95,34,32629), 'Skye':(57.27,-6.20,50,32629), 'Flinders':(-40.,148.05,42,32755)}
RAW_SHA = 'a4e7b03a61946200bf3ef2a77f3ef57c5f55b38593b5cf5d32838b80ed7e0ef6'


def load(window, tiles, cache):
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.warp import reproject, Resampling, transform
    lat, lon, km, epsg = window
    crs = f'EPSG:{epsg}'
    (x,), (y,) = transform('EPSG:4326', crs, [lon], [lat])
    n = int(2*km*1000/60)
    grid = from_origin(x-km*1000, y+km*1000, 60, 60)
    z = np.zeros((n,n),np.float32)
    valid = np.zeros_like(z,bool)
    sha = {}
    with rasterio.Env(GDAL_CACHEMAX=32*1024**2, GDAL_NUM_THREADS='1', PROJ_NETWORK='OFF'):
        for name in tiles:
            file=cache/name
            s.verify(name==file.name and file.is_file() and file.suffix=='.tif', name)
            sha[name]=s.digest(file)
            q=np.full_like(z,np.nan)
            with rasterio.open(file) as src:
                reproject(rasterio.band(src,1),q,dst_crs=crs,dst_transform=grid,
                          dst_nodata=np.nan,resampling=Resampling.average,num_threads=1)
            valid |= np.isfinite(q)
            np.fmax(z,q,out=z)
    info=dict(sha256=sha, epsg=epsg, x=x, y=y, width=n, gdal=rasterio.__gdal_version__,
              rasterio=rasterio.__version__, uncovered=int((~valid).sum()))
    return z.astype(float),valid,info


def component(z):
    lab,_=ndi.label(z>.5,np.ones((3,3)))
    c=len(z)//2
    near=lab[c-8:c+9,c-8:c+9]
    s.verify((near>0).any(), 'centre is empty')
    return lab==np.bincount(near[near>0]).argmax()


def original(z,land,a):
    area=land & (a>=.05)
    low=area & (z<200)
    counts=s.histogram(np.searchsorted(s.BREAKS,a,side='right'),low)
    classes=[float(100*np.int64(k)/low.sum()) for k in counts]
    edges=(0,*s.BREAKS,91)
    i=int(np.argmax(np.divide(classes,np.diff(edges))))
    return dict(land_km2=round(float(area.sum()*.0036),1), highest=round(float(z[area].max())),
                low_km2=round(float(low.sum()*.0036),1), classes=[round(p,1) for p in classes],
                peak=f'{edges[i]} to {edges[i+1]}',
                gentle_share_of_land=round(float(100*(low & (a<8)).sum()/area.sum()),1),
                median_slope=round(float(np.median(a[area])),1))


def blocks(rows,cols,n):
    d=(n+23)//24
    bits=np.zeros(d*d,np.uint8)
    bits[d*(rows//24)+(cols//24)]=1
    return b64encode(zlib.compress(np.packbits(bits, bitorder='little').tobytes())).decode()


def stats(z,land,valid,a):
    bins=np.searchsorted(s.BREAKS,a,side='right')
    here=land & (z>=2) & (z<=200)
    out=dict(full=s.histogram(bins,here), border_occupied=int((land & ~s.inset(z.shape,1)).sum()))
    here &= s.inset(z.shape,24)
    near_gap=ndi.maximum_filter(~valid,49) & here
    out.update(eligible=int(here.sum()), near_gap=int(near_gap.sum()))
    context=s.parent(z,60)[2]
    rms=s.plane(z)
    h=ndi.minimum_filter(z,5)>=2
    y,x=np.nonzero(here)
    a1=np.abs(z[y+1,x]-z[y-1,x])
    a2=np.abs(z[y,x+1]-z[y,x-1])
    bounds={}
    for b in (2,4):
        lo=np.rad2deg(np.arctan(np.hypot(np.maximum(0.,a1-b),np.maximum(0.,a2-b))/120))
        hi=np.rad2deg(np.arctan(np.hypot(a1+b,a2+b)/120))
        bounds[str(b)]=np.stack(((lo>=4)&(hi<12),(hi>=4)&(lo<12),hi<8,lo<8))
    keys=context[y,x]
    rows={}
    for k in np.unique(keys):
        m=keys==k
        r,c=y[m],x[m]
        v=bins[r,c]
        row=dict(n=np.bincount(v,minlength=7).tolist(), blocks=blocks(r,c,len(z)), plane={},
                 near_gap=int(near_gap[r,c].sum()),
                 bounds={b:q[:,m].sum(axis=1).tolist() for b,q in bounds.items()})
        for band in (2,3,4):
            ok=(v==band) & h[r,c]
            if ok.any():
                rr,cc=r[ok],c[ok]
                row['plane'][str(band)]=[len(rr),round(float(rms[rr,cc].sum()),6),blocks(rr,cc,len(z))]
        rows[f'{k:03}']=row
    return dict(out,native=rows)


def observe(cache,src,out):
    from hashlib import sha256
    data=src.read_bytes().replace(b'\r\n',b'\n').rstrip(b'\n')
    s.verify(sha256(data).hexdigest()==RAW_SHA, 'expected real-islands.json at 222b024')
    old=json.loads(data)['real']
    s.verify(set(old)==set(AREAS),'island roster changed')
    for key,window in AREAS.items():
        d=dict(name=key,protocol='L1c',reader_sha256=s.digest(Path(__file__)),
               survey_sha256=s.digest(Path(s.__file__)))
        try:
            z,valid,d['meta']=load(window,old[key]['tiles'],cache)
            a=s.angles(z,60)
            land=component(z)
            d['original']=original(z,land,a)
            s.verify(d['original']=={k:v for k,v in old[key].items() if k!='tiles'},
                     'original result differs')
            d.update(stats(z,land,valid,a))
            del z, valid, a, land
        except (OSError, ValueError) as e:
            reason=str(e) if isinstance(e, ValueError) else 'tile unavailable'
            d.update(error=type(e).__name__,reason=reason.replace(str(cache),'CACHE')[:160])
        s.save(out/(key.replace(' ','')+'.json'),d)
        print(key,d.get('reason','verified'),d.get('eligible'),d.get('near_gap'),flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('original',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    observe(args.cache,args.original,args.out)
