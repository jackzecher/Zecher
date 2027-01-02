"""Encode a closed evaluation raster for review without any connection to formation."""
from pathlib import Path
import argparse,zlib
from hashlib import sha256
import numpy as np
from scipy import ndimage as ndi
from audit import SEEDS,digest,write
from gauge import read
from observe_draw import ROSTER


def qualify(mask,n):
    label,count=ndi.label(mask,np.ones((3,3)))
    size=np.bincount(label.ravel(),minlength=count+1)
    size[0]=0
    return size[label]>=n,int(size.max()),int(count)

def material(w,s,src):
    from cover import snapshot,Survey
    from observer import block
    archive=w/'audits'/str(s)
    land=read(archive/'cover.json')
    assert land['input_sha256']==src
    a=snapshot(w/'primary',s)
    survey=Survey(a)
    with np.load(archive/'cover.npz') as f:
        assert str(f['input_sha256'])==src
        fraction=block(survey.field(f['grass'].astype(float)))
    counts=land['experiments']['mobile_wind']['grass60']
    raw=survey.low60&(fraction>=.5)
    seen,largest,n=qualify(raw,3)
    # A compact cover archive is rounded to binary32. Verify whether any
    # classification could depend on this quantization.
    margin=float(np.abs(fraction[survey.low60]-.5).min())
    if margin<2.e-7:return None,'cover precision at threshold'
    if (largest!=round(counts['largest_km2']/.0036) or raw.sum()!=round(counts['km2']/.0036)
        or counts['patches']!=n):raise ValueError('habitat disagreement')
    return (survey.low60,seen,largest,margin),None

def encode(w,s,out):
    a=w/'audits'/str(s)
    raw=w/'primary'/str(s)/'stage6.npz'
    src=digest(raw)
    meta=read(raw.with_suffix('.json'))
    assert src==meta['files'][raw.name] and meta['time']==0 and meta['step']==865
    report=read(a/'screens.json')
    assert src==report['file_sha256']
    grid=a/'supports.npz'
    assert digest(grid)==report['support_sha256']
    with np.load(grid) as f:
        z,sea,water=f['bed'],f['sea'],f['water']
        assert z.shape==(384,384) and f['dx']==60.
    dry=(~sea)&(water<.05)
    y,x=np.gradient(np.maximum(0.,z),60.)
    slope=np.rad2deg(np.arctan(np.hypot(x,y)))
    # Bits denote sea, inland water, the two original patch criteria, the
    # separate habitat lowland mask and the hectare grass result.
    bits=sea.astype('u1')|((~sea&~dry).astype('u1')<<1)
    for name,mask,n,flag in [('gentle',dry&(z>=0)&(z<=200)&(slope<8.),278,4),
                             ('steep',dry&(slope>50.),3,8)]:
        seen,largest,count=qualify(mask,n)
        ref=report['mixed'][name]
        assert mask.sum()==ref['cells'] and count==ref['components'] and largest==ref['largest_cells']
        bits[seen]|=flag
    m,reason=material(w,s,src) if (a/'cover.json').exists() else (None,'missing cover')
    grass=margin=None
    if m is not None:
        lower,lawn,grass,margin=m
        bits[lower]|=16
        bits[lawn]|=32
    assert np.isfinite(z).all()
    zbytes=z.astype('<f4').tobytes()
    delta=np.max(np.abs(z-z.astype('<f4')))
    payload=zbytes+bits.tobytes()
    zpack=zlib.compress(payload,9)
    assert zlib.decompress(zpack)==payload
    out.mkdir(parents=True,exist_ok=True)
    with (out/f'{s}.bin').open('xb') as f:f.write(zpack)
    record=dict(seed=s,terrain=src,grid=digest(grid),packed=sha256(zpack).hexdigest(),
            decoded=sha256(payload).hexdigest(),bytes=len(zpack),zerror_m=delta,
            n=384,dx=60,grass=grass,margin=margin,exclusion=reason,code=digest(Path(__file__)),
            counts=[int(np.sum((bits&i)>0)) for i in (1,2,4,8,16,32)])
    write(out/f'{s}.json',record)
    print(s,delta,grass,margin,reason,len(zpack))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=(*SEEDS,*ROSTER))
    p.add_argument('out',type=Path)
    encode(**vars(p.parse_args()))
