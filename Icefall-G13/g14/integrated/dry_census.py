"""Read-only census at entry to the frozen I7 river call. No change to inputs or step logs."""
import argparse,ctypes as ct,json
from pathlib import Path
import numpy as np
import local_history as original
from audit import SEEDS,digest,write
from trial import array

def inspect(args):
    n=args[0]
    read=lambda k,t=ct.c_double:array(args[k],n,t)
    active=(read(5,ct.c_uint8)==0)&(read(6,ct.c_uint8)==0)
    q=read(8)
    ks=read(12)
    dry=active&(q<=.001)
    bare=dry&(read(19)==0.)
    def min_active(a):return float(np.min(a[active])) if active.any() else None
    return dict(active=int(active.sum()),floor=int(dry.sum()),bare=int(bare.sum()),
           no_local=int(np.sum(bare&(read(16)==0.))),min_q=min_active(q),
           min_relative=min_active(q/np.maximum(1.e-6,ks)))

def watch(run,f):
    class Reader(run):
        def call(self,args,profile):
            row=inspect(args)
            print(json.dumps(row,separators=(',',':')),file=f,flush=True)
            return super().call(args,profile)
    return Reader

def run(w,s,dest):
    original.verify(w)
    src=w/f'{s}-river-inputs.jsonl'
    if dest.exists() or (w/f'primary/{s}').exists():raise FileExistsError('use a fresh development history')
    with src.open('x') as f:
        prior=original.Checked
        try:
            original.Checked=watch(prior,f)
            original.run(w,s)
        finally:
            original.Checked=prior
    steps=w/'primary'/str(s)/'steps.jsonl'
    rows=[json.loads(z) for z in src.read_text().splitlines()]
    records=[json.loads(z) for z in steps.read_text().splitlines()]
    assert len(rows)==len(records)==865 and [r['step'] for r in records]==list(range(1,866))
    def smallest(k):
        v,i=min((r[k],i) for i,r in enumerate(rows,1) if r[k] is not None)
        return dict(step=i,value=v)
    result=dict(seed=s,build=digest(w/'local.json'),steps=digest(steps),log=digest(src),
        observer=digest(Path(__file__)),calls=len(rows),min_q=smallest('min_q'),min_relative=smallest('min_relative'),
        totals={k:sum(r[k] for r in rows) for k in ['active','floor','bare','no_local']},
        affected=[i for i,r in enumerate(rows,1) if r['floor']])
    write(dest,result)
    print('dry census',result['totals'],result['min_q'],flush=True)

def test(w):
    from io import StringIO
    from dry_identity import column,tree
    import test_local_history,tempfile
    original.verify(w)
    def address(v):
        return v.ctypes.data_as(ct.c_void_p) if isinstance(v,np.ndarray) else v
    for k,fn,target in [('covered',column,[1,1,0,0]),('bare',column,[1,1,1,1]),
                         ('live',column,[1,0,0,0]),('supply',column,[1,1,1,0]),
                         ('dry_fork',tree,[8,1,1,1]),('dry_tree',tree,[7,7,7,7])]:
        a=fn(0,k)[0]
        buf=[v.tobytes() for v in a if isinstance(v,np.ndarray)]
        r=inspect(list(map(address,a)))
        assert [r[x] for x in ('active','floor','bare','no_local')]==target,(k,r)
        assert buf==[v.tobytes() for v in a if isinstance(v,np.ndarray)]
    stream=StringIO()
    test_local_history.Checked=watch(original.Checked,stream)
    with tempfile.TemporaryDirectory() as t:
        target=Path(t)/'proof.json'
        test_local_history.check(w,target)
        assert digest(target)==digest(w/'check.json')
    probes=[json.loads(x) for x in stream.getvalue().splitlines()]
    assert len(probes)==96 and sum(r['floor'] for r in probes)==0
    print('six dry classifications and 96 unchanged controls')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('--seed',type=int,choices=SEEDS)
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.seed is None and a.out is None:test(a.w)
    elif a.seed and a.out:run(a.w,a.seed,a.out)
    else:p.error('give both seed and out or neither')
