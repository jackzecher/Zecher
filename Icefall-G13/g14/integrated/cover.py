"""Couple the annual supply calculation to exposure and fractional habitat on I1."""
import sys, argparse, json
from pathlib import Path
from copy import copy
import numpy as np
from audit import HOME,SEEDS,digest,write
sys.path.insert(0,str(HOME/'g14/ecology'))
from observer import baseline,snapshot,Survey,COVERS,check
from storms import Weather,Scenario,succession

def run(root,supply,seed,out):
    raw=root/str(seed)/'stage6.npz'
    identity=digest(raw)
    with np.load(supply/f'{seed}-new.npz',allow_pickle=False) as g:
        if str(g['input_sha256'])!=identity:raise ValueError('stale annual state')
        depth,q=g['depth'],g['Q']
    a=snapshot(root,seed)
    survey=Survey(a)
    original,ref=baseline(a)
    # The archived G13 vegetation fractions are a different island. Reproduce
    # the baseline twice on this mesh and keep the comparison in the output.
    reference=survey.stats(ref)
    duplicate=baseline(a)[1]
    for k in COVERS:np.testing.assert_array_equal(ref[k],duplicate[k])
    del ref,duplicate
    b=copy(a)
    b.f=dict(a.f,wtdepth=depth)
    b.last=dict(a.last,Q=q)
    inp,plain=baseline(b)
    changes=[k for k in inp if not np.array_equal(inp[k],original[k])]
    if not set(changes)<=set(('depth','submerged')):raise ValueError(changes)
    np.testing.assert_array_equal(inp['depth'],depth)
    flow=q/31560000.
    fraction=np.minimum(1.,7.8*np.sqrt(flow/np.maximum(1.,a.mesh.area)))
    fraction[flow<.03]=0.
    np.testing.assert_allclose(inp['submerged'],fraction,rtol=0.,atol=1.e-13)
    print(seed,'baseline and new water inputs checked',flush=True)
    result={'baseline':reference,'mobile':survey.stats(plain)}
    del plain
    _,(tree,shrub)=next(Weather(a).hazards({'central':Scenario()}))
    result['wind']=survey.stats(succession(original,tree,shrub))
    joint=succession(inp,tree,shrub)
    check(joint,inp)
    result['mobile_wind']=survey.stats(joint)
    out.mkdir(exist_ok=True,parents=True)
    with (out/'cover.npz').open('xb') as f:
        np.savez_compressed(f,input_sha256=identity,**{k:joint[k].astype('<f4') for k in COVERS})
    write(out/'cover.json',dict(seed=seed,input_sha256=identity,changed=changes,experiments=result,
         lowland_km2=survey.weights.sum(),nodes=len(q),same_bed=identity==digest(raw)))
    print(seed,result['mobile_wind'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('supply',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
