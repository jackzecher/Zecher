"""Verify T1 traces and digest the complete rows without the raw meshes."""
from pathlib import Path
import gzip, hashlib, json, math, sys
import numpy as np
from trace import STAGES, CLASSES, ROOT


def read(folder):
    with (folder/'trace.jsonl').open() as f:
        rows = [json.loads(line) for line in f]
    original = np.load(folder/'history/bed.npy',mmap_mode='r')
    with (folder/'history/records.jsonl').open() as f:
        records = [json.loads(line) for line in f]
    assert len(rows)==len(records)==332 and original.shape[0]==333
    for n,(r,record) in enumerate(zip(rows,records),1):
        assert n==r['step']==record['step']
        assert hashlib.sha256(original[n].tobytes()).hexdigest()==r['bed']
        assert record['bed']==r['bed'][:16] and record['ledger'][20]==r['original']
        assert record['ledger'][6]==r['residual']
    return rows


def archive(source,dest):
    dest.mkdir(exist_ok=False,parents=True)
    for seed in (281115,321492):
        for draw in (0,1):
            name = f't{seed}_{draw}'
            folder = source/name
            partial = None
            if (source/'retry'/name).exists():
                partial = (folder/'trace.jsonl').read_bytes()
                folder = source/'retry'/name
                assert (folder/'trace.jsonl').read_bytes().startswith(partial)
            rows = read(folder)
            prior = ROOT/(('history' if seed==281115 else 'paired')+str(draw))
            h = hashlib.sha256((folder/'history/bed.npy').read_bytes()).hexdigest()
            assert hashlib.sha256((prior/'bed.npy').read_bytes()).hexdigest()==h
            x = dict(setup=json.loads((folder/'history/setup.json').read_text()),
                     elapsed_s=json.loads((folder/'history/records.jsonl').read_text().splitlines()[-1])['wall'],
                     archive_sha256=h,rows=rows)
            if partial is not None:
                x['repeat'] = dict(prefix_rows=len(partial.splitlines()),
                                   prefix_sha256=hashlib.sha256(partial).hexdigest())
            blob = json.dumps(x,separators=(',',':'),allow_nan=False).encode()+b'\n'
            (dest/(name+'.json.gz')).write_bytes(gzip.compress(blob,mtime=0))


def validate(rows):
    assert len(rows)==332
    for n,x in enumerate(rows,1):
        assert n==x['step']
        seen = np.zeros((2,2))
        prev = np.zeros((2,2))
        for index,k in enumerate(STAGES):
            if k not in x['processes']:
                assert k=='dump'
                continue
            p = x['processes'][k]
            bad = np.array(p['bad'])
            assert (bad[0]>=bad[1]).all() and bad[0,0]<=x['links']
            assert np.allclose(np.sum(p['fate'],axis=0),bad[1],rtol=5e-13,atol=1.e-7)
            np.testing.assert_allclose(prev+p['enter']-np.array(p['leave']),bad,rtol=1.e-10,atol=2.e-5)
            assert np.all(np.asarray(p['first'])<=np.asarray(p['enter'])+1.e-6)
            seen += np.array(p['first'])
            prev = bad
        assert prev[1,1]/max(x['flow'],1.e-9)==x['original']
        assert np.allclose(seen,x['ever'],rtol=5.e-13,atol=1.e-7)
        for label in ('first_final','last_final'):
            assert np.allclose(np.sum(x[label],axis=1),prev,rtol=5.e-13,atol=1.e-7)


def summarize(rows):
    q = np.array([r['flow'] for r in rows])
    links = sum(r['links'] for r in rows)
    def total(pair):
        a = np.array(pair)
        return [int(a[:,0].sum()),float(a[:,1].sum()/q.sum()),
                float(np.mean(a[:,1]/np.maximum(q,1.e-9)))]
    out = dict(dates=len(rows),links=links,flow=float(q.sum()),nonzero=int((q>0).sum()),
               ledger=max(abs(r['residual']) for r in rows))
    for threshold,label in enumerate(('nonpositive','warning')):
        def one(r,k):
            p = r['processes']
            if k!='dump' or k in p:
                return p[k]['bad'][threshold]
            return p['fluvial13']['bad'][threshold]
        for metric in ('bad','first','first_final','last_final'):
            def value(r,k,index):
                if metric=='bad':
                    return one(r,k)
                if metric=='first':
                    return r['processes'][k]['first'][threshold] if k in r['processes'] else [0,0.]
                return r[metric][threshold][index]
            out[label+'_'+metric] = {k:total([value(r,k,n) for r in rows])
                                       for n,k in enumerate(STAGES)}
    out['fate'] = {k:total([r['processes']['spread_pc']['fate'][n] for r in rows])
                   for n,k in enumerate(CLASSES)}
    out['max_rise'] = max((p['deepest'],r['step'],k,p.get('worst'))
                          for r in rows for k,p in r['processes'].items())
    return out


def check(dest):
    result = {}
    for p in sorted(dest.glob('t*.json.gz')):
        d = json.loads(gzip.decompress(p.read_bytes()))
        rows = d.pop('rows')
        validate(rows)
        d['whole'] = summarize(rows)
        d['first292'] = summarize(rows[:292])
        d['last30'] = summarize(rows[-30:])
        d['last166'] = summarize(rows[-166:])
        result[p.name.split('.')[0]] = d
    assert set(result)=={f't{s}_{d}' for s in (281115,321492) for d in (0,1)}
    return result


if __name__=='__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    if len(sys.argv)==3:
        archive(Path(sys.argv[2]),Path(sys.argv[1]))
    print(json.dumps(check(Path(sys.argv[1])),indent=1,allow_nan=False))
