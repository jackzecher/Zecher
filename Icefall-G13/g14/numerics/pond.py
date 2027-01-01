"""Extract the water-only candidate and test it against the unchanged G13 kernels."""
import argparse
import difflib
import gc
import hashlib
import inspect
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

from build import LAB,ROOT,once,transform

for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
os.environ.pop('LANDSO',None)
import material


def generate():
    # Use the actual tested operators to generate a standalone form.py patch.
    # No C++ dependency, event-clock or avalanche changes are included.
    original=(ROOT/'engine/form.py').read_text()
    changed=transform(original,{'fresh','shield'})
    changed=once(changed,'import material\n','')
    changed=once(changed,'material.shore_width(', 'shore_width(')
    changed=once(changed,'material.pond_head(', 'pond_head(')
    methods='\n'+inspect.getsource(material.shore_width)+'\n'+inspect.getsource(material.pond_head)+'\n'
    changed=once(changed,'class Island:\n',methods+'class Island:\n')
    compile(changed,'engine/form.py','exec')
    patch=''.join(difflib.unified_diff(original.splitlines(True),changed.splitlines(True),
                                       fromfile='a/engine/form.py',tofile='b/engine/form.py',n=2))
    (LAB/'pond-review.patch').write_text(patch)
    dest=LAB/'pond-only/engine'
    dest.mkdir(exist_ok=True,parents=True)
    for name in ('land.so','world.py'):
        shutil.copyfile(LAB/'control/engine'/name,dest/name)
    (dest/'form.py').write_text(changed)
    return dest


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('release',type=Path)
    p.add_argument('--extract-only',action='store_true')
    args=p.parse_args()
    engine=generate()
    if args.extract_only:
        raise SystemExit
    os.environ['ICE_RECURRENCE_ENGINE']=str(engine)
    sys.path.insert(0,str(ROOT/'validation'))
    import recurrence as R
    import numpy as np
    from summary import outcome
    from functools import lru_cache
    import world
    world.Geology=lru_cache(maxsize=1)(world.Geology)
    assert R.ENGINE==engine
    report=dict(source={k:R.hashfile(engine/k) for k in ('land.so','form.py','world.py')},
                patch_sha256=R.hashfile(LAB/'pond-review.patch'),runs={})
    for seed in (321492,281115):
        world.Geology.cache_clear()
        path=args.release/str(seed)/'stage5.npz'
        reference=json.loads((LAB/f'fresh-{seed}-levels.json').read_text())
        assert R.hashfile(path)==reference['source_sha256']
        runs=[]
        changes=[]
        with np.load(path) as state:
            area=state['area']
            xy=state['xy']
        last=None
        with tempfile.TemporaryDirectory(dir=LAB) as td:
            for n in (1,2,4,8):
                wall,cpu=time.monotonic(),time.process_time()
                record,current=R.branch(path,Path(td)/str(n),[500./n]*n)
                dt=time.monotonic()-wall
                elapsed=time.process_time()-cpu
                signature=hashlib.sha256(json.dumps(record['hashes'],sort_keys=True).encode()).hexdigest()
                match=None
                if n<=2:
                    match=signature==next(r['final_hash'] for r in reference['runs'] if r['subdivisions']==n)
                    if not match:
                        raise ArithmeticError(('pond-only independent mismatch',seed,n))
                runs.append(dict(calls=n,final_hash=signature,matching_probe=match,wall_s=dt,cpu_s=elapsed,
                                 max_engine_residual=max(abs(q['solid_residual_engine_fraction']) for q in record['steps'])))
                if last is not None:
                    diff=R.difference(last,current,xy,area)
                    diff['levels']=[n//2,n]
                    changes.append(outcome(diff))
                    print('standalone',seed,n,changes[-1]['common_nonmarine']['abs_bed_delta_p50_95_99_max_m'],flush=True)
                last=current
                del current
                gc.collect()
        del last
        gc.collect()
        assert R.hashfile(path)==reference['source_sha256']
        report['runs'][seed]=dict(levels=runs,comparisons=changes,unchanged=True)
        (LAB/'pond-review.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
