"""Separate-process repetitions. No reroll, restart, tolerance or partial success."""
import argparse, os, sys, json, shutil, subprocess, filecmp
from pathlib import Path
from audit import SEEDS,write,digest

def read(p):return json.loads(p.read_text())

def test(root,w,seed,label):
    if seed not in SEEDS or label not in ('b','c'):raise ValueError('development repeat')
    destination=w/'repetition'/(str(seed)+label)
    original=w/'primary'/str(seed)
    if destination.exists():raise FileExistsError(destination)
    if any(os.environ.get(key)!='1' for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS',
                                                'NUMBA_NUM_THREADS','NUMEXPR_NUM_THREADS')):
        raise ValueError('reproduce thread counts')
    arm=read(w/'treatment.json')
    if arm['label']!='I4':raise ValueError('wrong arm')
    size=sum(p.stat().st_size for p in original.glob('*.npz'))
    if shutil.disk_usage(w).free<size+450_000_000:raise OSError('insufficient scratch')
    command=[sys.executable,'-Bu',str(Path(__file__).resolve().with_name('coastal.py'))]
    subprocess.run(command+['prepare',str(root),str(destination),'I4'],check=True)
    for name in ('receipt.json','treatment.json'):
        if read(destination/name)!=read(w/name):raise ValueError('preparation drift '+name)
    subprocess.run(command+['run',str(destination),str(seed)],check=True)
    new=destination/'primary'/str(seed)
    earlier=read(original/'start.json')
    later=read(new/'start.json')
    if earlier['restart'] is not None or later['restart'] is not None:raise ValueError('invalid restart')
    # Platform strings include the node release. Compare the complete persisted header.
    header=sorted(k for k in earlier.keys()|later.keys() if earlier.get(k)!=later.get(k))
    checks={}
    stages=[]
    duplicate=[]
    for k in range(1,7):
        name='stage%d.json'%k
        p=read(original/name)
        q=read(new/name)
        for m in (p,q):m.pop('elapsed_s')
        stages.append(dict(stage=k,step=p['step'],match=q==p))
        names={f'stage{k}{suffix}.npz' for suffix in ('','-hist','-restart')}
        if set(p['files'])!=names or set(q['files'])!=names:raise ValueError('archive set')
        for file in sorted(names):
            a,b=original/file,new/file
            if a.is_symlink() or b.is_symlink() or a.samefile(b):raise ValueError('independence')
            x,y=digest(a),digest(b)
            equal=(x==p['files'][file] and y==q['files'][file] and x==y and filecmp.cmp(a,b,shallow=False))
            checks[file]=dict(primary=x,replica=y,match=equal)
            duplicate.append(b)
    for file in ('steps.jsonl','littoral.csv'):
        a,b=original/file,new/file
        checks[file]=dict(primary=digest(a),replica=digest(b),match=filecmp.cmp(a,b,shallow=False))
    ok=not header and all(c['match'] for c in checks.values()) and all(m['match'] for m in stages)
    report=dict(seed=seed,replica=label,driver=digest(Path(__file__)),header_differences=header,
        header=digest(new/'start.json'),arm=arm,stages=stages,files=checks,matched=ok)
    write(destination/'verdict.json',report)
    if not ok:raise AssertionError('repetition failed, see verdict.json')
    for f in duplicate:
        if f.parent!=new or f.is_symlink() or f.stat().st_nlink!=1:raise ValueError('unexpected duplicate')
        f.unlink()
    print(seed,label,'all six stages identical',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('w',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('label',choices=['b','c'])
    test(**vars(p.parse_args()))
