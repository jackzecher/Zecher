"""120 m and 60 m native operators plus stiffer 20 m-equivalent and early-step tests.
This isolates numerical conditioning, not generation of a new fine terrain.
"""
import numpy as np
import json,argparse
from pathlib import Path
from bench import compare,ct
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('folder',type=Path)
p.add_argument('--out',type=Path)
args=p.parse_args()
lib=ct.CDLL(str((args.folder/'pc.so').resolve()))
results=[]
for f in sorted(args.folder.glob('*.npz'),key=lambda x:x.name.split('_')[1]):
    pitch=float(f.stem.split('_')[1][:-1])
    with np.load(f) as s:o={k:s[k] for k in s.files}
    for dest,dt in ([(120.,5000.),(120.,25000.)] if pitch==120. else [(60.,5000.),(20.,400.),(20.,5000.)]):
        r=dest/pitch
        a={**o,'L':o['L']*r,'fw':o['fw']*r,'A':o['A']*r*r,'dt':dt}
        v=compare(a,lib.spread_pc,1.,1)
        keep='niter active edges ties error tol cpu relative_conservation negative_cover'.split()
        row=dict(source=f.name,spacing=dest,dt=dt,scaled=r!=1,**{k:v[k] for k in keep})
        print(json.dumps(row),flush=True)
        results.append(row)
        assert 0<=row['niter']<900 and row['error']<row['tol'] and row['relative_conservation']<1e-10
if args.out:args.out.write_text(json.dumps(results,indent=2)+'\n')
