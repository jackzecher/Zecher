"""Pair the complete rock fields and material response before erosion."""
from pathlib import Path
import argparse, json, importlib.util
import numpy as np
from build import stage,edit

def geology(f):
    spec=importlib.util.spec_from_file_location('paired_world',f)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.Geology

def check(build,seed):
    raw=stage.BASE/'engine/world.py'
    case=build/'engine/world.py'
    if edit(raw.read_text())!=case.read_text():raise ValueError('changed draw source')
    a=geology(raw)(seed)
    b=geology(case)(seed)
    eq=[]
    for k in a.keys:
        if k=='corr':continue
        x,y=getattr(a,k),getattr(b,k)
        if not np.array_equal(x,y):raise ArithmeticError(k)
        eq.append(k)
    if not (a.strike==b.strike and len(a.faults)==len(b.faults)):raise ValueError('nonpaired structure')
    for i,j in zip(a.faults,b.faults):
        for k in i:
            np.testing.assert_array_equal(i[k],j[k])
    x,y=a.corr,b.corr
    def stats(v):
        return dict(maximum=float(v.max()),mean=float(v.mean()),positive=float((v>0).mean()),
                    q=np.percentile(v,[50,90,95,99,99.9]).tolist())
    if not (np.isfinite(y).all() and np.any(y!=x)):raise ArithmeticError('missing treatment')
    return dict(seed=seed,matched=eq,faults=len(a.faults),shape=x.shape,reference=stats(x),alternative=stats(y),
                weaker_cells=int((y>x).sum()),stronger_cells=int((y<x).sum()))
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('build',type=Path)
    a.add_argument('seed',type=int,choices=[321492,281115])
    p=a.parse_args()
    print(json.dumps(check(p.build,p.seed),indent=1))
