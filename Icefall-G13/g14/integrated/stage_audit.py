"""Explain rejected annual inputs on the native archive. Do not repair or recompute any scores."""
from pathlib import Path
import argparse,tempfile,hashlib
from contextlib import contextmanager
import numpy as np
from audit import digest,write
from gauge import load,read
from recount import ids
D=Path(__file__).resolve().parent

@contextmanager
def unpack(f,h):
    if f.exists():
        assert digest(f)==h
        yield f
        return
    import zstandard
    with tempfile.TemporaryFile() as tmp,f.with_suffix('.npz.zst').open('rb') as src:
        zstandard.ZstdDecompressor().copy_stream(src,tmp)
        tmp.seek(0)
        assert hashlib.file_digest(tmp,'sha256').hexdigest()==h
        tmp.seek(0)
        yield tmp

def diagnosis(w,folder,s):
    p=folder/f'{s}.json'
    if not p.exists():return dict(seed=s,state='no packet')
    a=read(p)
    assert a['seed']==s
    with unpack(w/f'primary/{s}/stage6.npz',a['raw']) as src:
        b=load(src,keys='seed t area xy f_bed l_rec l_w l_H l_mode l_ocean l_Q'.split())
    assert int(b.seed)==s and float(b.t)==0
    z=b.f_bed
    water=b.l_w
    land=b.l_ocean==0
    # Equivalent piecewise definition from aquifer.network, written as masks.
    stage=np.zeros(len(z))
    pond=land&(water>z+.05)
    dry=land&~pond
    stage[pond]=water[pond]
    stage[dry]=z[dry]
    other=np.where(b.l_ocean==1,0.,np.where(water>z+.05,water,z))
    np.testing.assert_array_equal(stage,other)
    neg=stage<0
    idx=np.flatnonzero(neg)
    def example(i):
        j=b.l_rec[i]
        return dict(node=i,xy=b.xy[i],area=b.area[i],bed=z[i],water=water[i],ice=b.l_H[i],mode=b.l_mode[i],
           stage=stage[i],pond=bool(pond[i]),outflow_m3yr=b.l_Q[i],downstream=j,
           next_water=water[j],next_bed=z[j],next_marine=bool(not land[j]))
    return dict(seed=s,raw=a['raw'],annual='annual' in a,minimum_m=stage[land].min(),
           count=len(idx),affected_m2=b.area[neg].sum(),below_sea_terrestrial=np.sum(land&(z<0)),
           standing=int(np.sum(neg&pond)),exposed_rule=int(np.sum(neg&dry)),
           nonnegative_water=int(np.sum(neg&(water>=0))),ice=int(np.sum(neg&(b.l_mode==1))),
           coast=int(np.sum(neg&~land[b.l_rec])),
           first=[example(i) for i in idx[:5]],minimum=example(np.argmin(stage)) if len(idx) else None)

def run(w,folder,out,seeds):
    items=[]
    for s in seeds or ids:
        x=diagnosis(w,folder,s)
        print(s,x.get('annual'),x.get('count'),x.get('minimum_m'),x.get('affected_m2'),flush=True)
        items.append(x)
    write(out,dict(observer=digest(Path(__file__)),operator=digest(D.parent/'ecology/aquifer.py'),islands=items))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('w','folder','out'):p.add_argument(k,type=Path)
    p.add_argument('--seeds',type=int,choices=ids,nargs='+')
    run(**vars(p.parse_args()))
