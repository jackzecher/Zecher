"""L1f. Cache-only observer for the eight additional reference windows. No network or model runs."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import survey as s
import islands

# Frame metadata from review bcea0c2, g14/review/hills.py. Cache names match real_islands.py.
HIGH={
    'Secretary':(-45.24,166.93,14,32758), 'Resolution':(-45.68,166.63,18,32758),
    'Rum':(57.,-6.34,12,32629), 'Moskenesoya':(67.97,13.,24,32633),
    'Arnoya':(70.13,20.55,20,32634), 'Uloya':(69.83,20.60,14,32634),
    'Kagen':(70.,20.90,12,32634), 'Yakushima':(30.34,130.51,18,32652)}
BANDS={'all':(0.,1e9),'low':(0.,200.),'middle':(200.,600.)}
HILLS='2aec144a481ae7586cefb39d7fa8fd1d05d852fe9897fdb3f405f8f8851b0f40'


def tiles(window):
    lat,lon,k,_=window
    u=k/111.2
    v=u/np.cos(np.deg2rad(lat))
    for i in range(int(np.floor(lat-u)),int(np.floor(lat+u))+1):
        for j in range(int(np.floor(lon-v)),int(np.floor(lon+v))+1):
            yield 'Copernicus_DSM_COG_10_{}{:02d}_00_{}{:03d}_00_DEM.tif'.format(
                'N' if i>=0 else 'S',abs(i),'E' if j>=0 else 'W',abs(j))


def med(a):
    return round(float(np.median(a)),2) if a.size>=20 else None


def box(z,k,i,j):
    m=(z.shape[0]-i)//k
    n=(z.shape[1]-j)//k
    return z[i:i+m*k,j:j+n*k].reshape(m,k,n,k).mean(axis=(1,3))


def profile(z,land):
    """Reproduce the source choice of diagonal block origins and at least 90% land."""
    table={}
    sizes={}
    for k in (1,2,4,8,16):
        groups={b:[] for b in BANDS}
        for start in range(0,k,max(1,k//4)):
            h=box(z,k,start,start)
            valid=box(land,k,start,start)>=.9
            grade=s.angles(h,60*k)
            for band,(lo,hi) in BANDS.items():
                groups[band].append(grade[valid&(h>=lo)&(h<hi)])
        pitch=str(k*60)
        table[pitch]={band:med(np.concatenate(v)) for band,v in groups.items()}
        sizes[pitch]={band:[int(a.size) for a in v] for band,v in groups.items()}
    area=float(land.sum()*.0036)
    summit=float(z[land].max())
    edge=int(land[[0,-1]].sum()+land[:,[0,-1]].sum())
    table['size']=[round(area,1),round(summit),round(summit/area**.5,1),edge]
    return table,sizes


def local(z,land,a):
    """Hold area fixed and test a change in height statistic and slope footprint."""
    area=float(land.sum()*.0036)
    q99=float(np.percentile(z[land],99))
    cross=ndi.generate_binary_structure(2,1)
    inland=ndi.binary_erosion(land,structure=cross)
    out={}
    for band,(lo,hi) in {**BANDS,'low2':(2.,200.),'upper':(600.,1e9)}.items():
        ok=land&(z>=lo)&(z<hi)
        strict=ndi.binary_erosion(ok,structure=cross)
        out[band]={}
        for key,v in (('all',ok),('land',ok&inland),('same',strict)):
            out[band][key]=[int(v.sum()),med(a[v])]
    return dict(area_km2=area,q99_m=q99,q99_per_km=q99/area**.5,bands=out)


def inventory(path):
    payload=path.read_bytes().replace(b'\r\n',b'\n').rstrip(b'\n')
    s.verify(sha256(payload).hexdigest()==HILLS,'expected hills.json at bcea0c2')
    return json.loads(payload)


def observe(cache,src,out):
    original=inventory(src)['real']
    for name,window in HIGH.items():
        row=dict(name=name,protocol='L1f',survey_sha256=s.digest(Path(s.__file__)),
                 reader_sha256=s.digest(Path(islands.__file__)),high_sha256=s.digest(Path(__file__)))
        try:
            full=list(tiles(window))
            present=[t for t in full if (cache/t).is_file()]
            row['absent_tiles']=[t for t in full if t not in present]
            s.verify(present,'no local source')
            z,valid,row['meta']=islands.load(window,present,cache)
            land=islands.component(z)
            row['original'],row['sizes']=profile(z,land)
            s.verify(original[name]==row['original'],'source reproduction differs')
            a=s.angles(z,60.)
            row['local']=local(z,land,a)
            row.update(islands.stats(z,land,valid,a))
            del z,land,a,valid
        except (OSError,ValueError) as e:
            row['error']=type(e).__name__
            row['reason']=str(e).replace(str(cache),'CACHE')[:120] if isinstance(e,ValueError) else 'I/O'
        s.save(out/(name+'.json'),row)
        print(name,row.get('reason','verified'),row.get('eligible'),row.get('near_gap'),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('cache',type=Path,help='existing GLO-30 TIFFs')
    cli.add_argument('source',type=Path,help='bcea0c2 g14/review/evidence/dry_slopes/hills.json')
    cli.add_argument('out',type=Path,help='fresh output directory for the eight reports')
    args=cli.parse_args()
    observe(args.cache,args.source,args.out)
