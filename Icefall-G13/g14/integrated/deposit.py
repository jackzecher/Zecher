"""Reconstruct a physical response on the original I4 triangles."""
import argparse
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
from audit import SEEDS,YEAR,digest,write
from gauge import read
from mosaic import stitch,crossing

def run(w,s,label,output):
    home=w/'slide'/str(s)/label
    source=w/'primary'/str(s)/'stage6.npz'
    m=read(home/'mobile.json')
    identity=digest(source)
    if identity!=m['raw'] or m['seed']!=s or m['mode']!='mobile' or m['archive']!=digest(home/'mobile.npz'):
        raise ValueError('mobile archive mismatch')
    n=m['n']
    if n not in (2,4,8):raise ValueError('unsupported chart')
    with np.load(home/'mobile.npz') as file,np.load(source) as raw,np.load(w/'supply'/f'{s}-new.npz') as g:
        if identity!=str(g['input_sha256']):raise ValueError('annual input')
        tri=raw['tri']
        r=stitch(tri,raw['xy'],raw['f_bed'],raw['f_sed'],n,file['rows'])
        # The old edge observer expresses weights over 32. Re-express
        # numerators exactly, without changing or adding a measurement.
        val=r.unique.copy()
        val[:,2:4]*=32//n
        edge_copy=NS(unique=val,change=r.change,opening=r.opening,vertex=r.vertex)
        edges=crossing(edge_copy,tri,raw['l_rec'],g['Q']/YEAR,raw['l_ocean']>0)
    if abs(r.info['net_m3']+m['account']['receipt'])>1.e-5:raise ArithmeticError('boundary loss')
    output.mkdir(exist_ok=False,parents=True)
    ids=np.flatnonzero(r.change!=0.)
    with (output/'mesh.npz').open('xb') as f:
        np.savez_compressed(f,seed=s,input=identity,n=n,added=r.added,owner=r.owner,retired=r.faces,
            vertex=r.neighbors,bary=r.bary,ids=ids,changes=r.change[ids])
    info=dict(seed=s,raw=identity,source=m['archive'],code=digest(Path(__file__)),
              mesh=digest(output/'mesh.npz'),survey=r.info,crossing=edges)
    write(output/'mesh.json',info)
    print(s,r.info,edges['above_30Ls'],edges['new_rise_over_8cm'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('label')
    p.add_argument('output',type=Path)
    run(**vars(p.parse_args()))
