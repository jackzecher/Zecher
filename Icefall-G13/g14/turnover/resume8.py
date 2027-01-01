"""Recover interrupted T8 data into a new directory after verifying the overlap."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from record import lines,read
from record8 import archive,audit
from pulses5 import frozen


def join(base,restart,out):
    meta, = lines(restart/'segment.json')
    start = meta['first']
    assert meta['n']==8 and meta['tag']=='moving' and meta['stop']==332
    head, = lines(base/'history/setup.json')
    new, = lines(restart/'history/setup.json')
    assert head['steps']==332 and head['seed']==meta['seed']
    # layer_history annotates the header in finally, missed by SIGKILL.
    # Verify the restarted column against the actual binary. Retain the
    # interrupted header exactly and distinguish missing metadata in replay.
    from trace import ROOT
    assert new['operator']=='C7'
    assert new['column']==hashlib.sha256((ROOT/'column0.so').read_bytes()).hexdigest()
    assert set(new)-set(head) in (set(),{'column','operator'})
    assert {k:dict(new,steps=new['steps']+start)[k] for k in head}==head
    a,b = (lines(d/'history/records.jsonl') for d in (base,restart))
    x,y = (lines(d/'motion.jsonl') for d in (base,restart))
    assert len(a)==len(x) and len(b)==len(y)==332-start
    assert start<len(a)<332
    left,right = (np.load(p/'history/bed.npy',mmap_mode='r') for p in (base,restart))
    assert left[0].tobytes()==right[0].tobytes()
    checkpoint = base/f'after{start}.npz'
    with np.load(checkpoint) as f:
        assert f['field_bed'].tobytes()==left[start].tobytes()
        assert f['attr_step']==start and f['attr_boundary_stock'].sum()==y[0]['initial_m3']
    for k in range(start,len(a)):
        assert left[k+1].tobytes()==right[k-start+1].tobytes()
        assert x[k]==y[k-start]
        r = b[k-start]
        assert dict(r,wall=a[k]['wall'],step=r['step']+start)==a[k]
    for k,r in enumerate(b,1):
        assert r['step']==k
        r['step'] += start
        r['wall'] += a[start-1]['wall']
    out.mkdir(parents=True,exist_ok=False)
    h = out/'history'
    h.mkdir()
    with (h/'setup.json').open('x') as f:
        print(json.dumps(head),file=f)
    target = np.lib.format.open_memmap(h/'bed.npy',mode='w+',dtype=left.dtype,shape=left.shape)
    target[:start+1] = left[:start+1]
    target[start+1:] = right[1:]
    target.flush()
    for path,rows in ((h/'records.jsonl',a[:start]+b),(out/'motion.jsonl',x[:start]+y)):
        with path.open('x') as f:
            for r in rows:
                print(json.dumps(r,allow_nan=False,separators=(',',':')),file=f)
    return dict(start=start,stopped=len(a),verified=len(a)-start,
                checkpoint=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
                restart_operator=new['operator'],restart_column=new['column'],
                missing_header_keys=sorted(set(new)-set(head)),exit=137)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('require assertions')
    base,restart,out,dest = map(Path,sys.argv[1:5])
    result = join(base,restart,out)
    data = archive(out,332)
    data.update(replay=result)
    audit(data)
    dest.mkdir(exist_ok=True,parents=True)
    frozen(dest,out.name,data)
    audit(read(dest,out.name))
    print(result)
