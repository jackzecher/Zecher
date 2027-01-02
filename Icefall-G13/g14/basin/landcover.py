"""Modern vegetation response to the same head and discharge as the map."""
import sys, json, hashlib, argparse
from pathlib import Path
from copy import copy
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'ecology'))
from observer import baseline, snapshot, Survey, COVERS
from storms import Weather, Scenario, succession

def run(root,work,seed,out):
    out.mkdir(exist_ok=True,parents=True)
    a=snapshot(root,seed)
    raw=root/str(seed)/'stage6.npz'
    with raw.open('rb') as f:
        identity=hashlib.file_digest(f,'sha256').hexdigest()
    with np.load(work/f'{seed}-new.npz',allow_pickle=False) as supply:
        if supply['input_sha256'].item()!=identity:raise ValueError('wrong island')
        depth,Q=supply['depth'],supply['Q']
    s=Survey(a)
    orig,ref=baseline(a)
    stats={'original':s.reproduce(seed,ref)}
    print('baseline reproduced',seed,flush=True)
    del ref
    b=copy(a)
    b.f=dict(a.f,wtdepth=depth)
    b.last=dict(a.last,Q=Q)
    inp,plain=baseline(b)
    changed=sorted(k for k in inp if not np.array_equal(inp[k],orig[k]))
    if not set(changed)<=set(('depth','submerged')):raise ValueError(changed)
    if not np.array_equal(inp['depth'],depth):raise ValueError('absent depth transfer')
    q=Q/31560000.
    footprint=np.minimum(1.,7.8*np.sqrt(q/np.maximum(1.,a.mesh.area)))
    footprint[q<.03]=0.
    np.testing.assert_allclose(inp['submerged'],footprint,rtol=0.,atol=1.e-13)
    stats['outlet_free']=s.stats(plain)
    del plain
    weather=Weather(a)
    _,(tree,shrub)=next(weather.hazards({'central':Scenario()}))
    unchanged=succession(orig,tree,shrub)
    stats['wind']=s.stats(unchanged)
    del unchanged
    joint=succession(inp,tree,shrub)
    stats['coupled']=s.stats(joint)
    # Diagnostic swap at constant head to isolate the channel-area effect.
    prior=succession(dict(inp,submerged=orig['submerged']),tree,shrub)
    stats['coupled_old_footprint']=s.stats(prior)
    w=s.weights
    delta=dict(changed_nodes=int((orig['submerged']!=footprint).sum()),
               altered_gentle_km2=float(w[orig['submerged']!=footprint].sum()),
               absolute_grass_change_km2=float(w@abs(joint['grass']-prior['grass'])))
    print(seed,stats['coupled']['grass60'],delta,flush=True)
    np.savez_compressed(out/'cover.npz',input_sha256=identity,
                        **{k:joint[k].astype('<f4') for k in COVERS})
    record=dict(seed=seed,input_sha256=identity,changed_inputs=changed,
                area_km2=float(w.sum()),experiments=stats,channel_effect=delta)
    (out/'cover.json').write_text(json.dumps(record,allow_nan=False,indent=1)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('supply',type=Path)
    p.add_argument('seed',type=int)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    run(args.root,args.supply,args.seed,args.out)
