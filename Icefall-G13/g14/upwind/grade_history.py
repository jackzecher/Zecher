"""C13. Audit completed terrain samples and pack the exposure histories."""
import gzip,hashlib,json,sys,csv,io
from pathlib import Path
import numpy as np
from stages import compare,digest


def records(p):
    # Only closed records count. A process stopped mid-call writes no sample.
    return [json.loads(x) for x in p.read_bytes().splitlines(keepends=True) if x.endswith(b'\n')]


def summarize(rows):
    if not rows:return dict(completed=0)
    for r in rows:
        assert r['ok'] and 0<=r['beyond']<=r['new']<=r['eligible']
        assert r['max_abs_m3']<.0001 and r['peak_m']<1e-9
        assert r['limiter_m3']<1e-5 and r['min_sed_m']>=0 and abs(r['ledger_m3'])<1e-5
        assert r['over_m3']<=1e-6 and 0<=r['n']<=64
        assert r['year']==-11000000+r['step']*25000
    return dict(completed=len(rows),year=rows[-1]['year'],
                cumulative={k:sum(x[k] for x in rows) for k in ('eligible','new','beyond','limiter_m3','flood_m3','seconds')},
                maximum={k:max(abs(x[k]) for x in rows) for k in ('n','passes','peak_m','ledger_m3','over_m3','exposure_m','reverse')},
                first_adverse=next((x['step'] for x in rows if x['new']),None),
                steps_with_fresh_reversal=sum(x['new']>0 for x in rows),
                steps_with_new_over_8cm=sum(x['beyond']>0 for x in rows),
                max_stage_ratio=max(abs(x['ratio']) for x in rows),
                terminal_bed=rows[-1]['terminal_bed'],elapsed_s=rows[-1]['wall'])


def verify(dst):
    for f in dst.glob('*-stages.json'):
        d=json.loads(f.read_bytes())
        for label,s in d['arms'].items():
            path=dst/f'{label}.jsonl.gz'
            rows=[json.loads(x) for x in gzip.decompress(path.read_bytes()).splitlines()]
            assert all(a['step']==j for j,a in enumerate(rows,1))
            assert summarize(rows)==s['stats']
        for label,a in d['comparisons'].items():
            with gzip.open(dst/f'{label}.csv.gz','rt') as q:rows=list(csv.DictReader(q))
            assert len(rows)==a['common']+1
            assert float(rows[-1]['mean_abs_m'])==a['end_mean_abs_m']
            for height,trigger in a['first_over_m'].items():
                assert next((int(v['step']) for v in rows if float(v['peak_m'])>float(height)),None)==trigger
        print(d['seed'],[s['stats']['completed'] for s in d['arms'].values()],
              [(k,v['first_over_m']['1.0'],v['end_peak_m']) for k,v in d['comparisons'].items()])


def pack(src,model,dst):
    dst.mkdir(exist_ok=True,parents=True)
    stamp=hashlib.sha256((src/'c12/joint.so').read_bytes()).hexdigest()
    for seed in (281115,321492):
        arms={}; comparisons={}; beds={}
        with np.load(model/str(seed)/'stage1.npz') as z:area=z['area']
        for j in (0,1):
            label=f'{seed}-{j}'
            path=src/'c13'/label
            if not (path/'records.jsonl').exists():continue
            ref=src/(f'h{j}' if seed==281115 else f'repeat321/original{j}')
            setup=json.loads((path/'setup.json').read_bytes())
            assert setup['seed']==seed and setup['draw']==j and setup['steps']==332
            assert setup['binary']==json.loads((ref/'setup.json').read_bytes())['binary']
            history=records(path/'records.jsonl');reports=records(path/'response.jsonl')
            n=len(history)
            assert len(reports)>=n
            bed=np.load(path/'bed.npy',mmap_mode='r')[:n+1]
            baseline=np.load(ref/'bed.npy',mmap_mode='r')[:n+1]
            np.testing.assert_array_equal(baseline[0],bed[0])
            assert digest(bed[0])==setup['initial']
            rows=[]
            for t,h in enumerate(history,1):
                a=reports[t-1]
                assert t==h['step']==a['step'] and digest(bed[t])==h['bed']
                assert a['reverse']==h['ledger'][7] and a['limiter_m3']==h['ledger'][8]
                assert a['passes']==h['ledger'][9]
                rows.append({**a,'terminal_bed':h['bed'],'wall':h['wall'],'ratio':h['ledger'][6]})
            (dst/f'{label}.jsonl.gz').write_bytes(gzip.compress(b''.join(
                json.dumps(r,allow_nan=False).encode()+b'\n' for r in rows),mtime=0))
            e=arms[label]=dict(setup=setup,stats=summarize(rows),complete=(n==332),unpaired_calls=len(reports)-n)
            if (path/'binary.json').exists():
                assert json.loads((path/'binary.json').read_bytes())['column']==stamp
                e['column_verified_at_exit']=True
            elif n==332:raise ValueError('missing binary attestation')
            else:e['column_verified_at_exit']=False
            for failure in ('failed.json','failure.json'):
                if (path/failure).exists():e[failure]=json.loads((path/failure).read_bytes())
            beds[j]=bed
            def record(label,one,two):
                size=min(len(one),len(two))
                data,buf=compare(one[:size],two[:size],area)
                comparisons[label]=dict(common=size-1,**data)
                (dst/f'{label}.csv.gz').write_bytes(gzip.compress(buf.getvalue().encode(),mtime=0))
            record(label+'-against-c2',baseline,bed)
        if len(beds)==2:
            record(f'{seed}-builds',beds[0],beds[1])
        result=dict(seed=seed,joint_binary=stamp,arms=arms,comparisons=comparisons)
        (dst/f'{seed}-stages.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    verify(dst)


if __name__=='__main__':
    if len(sys.argv)==2:verify(Path(sys.argv[1]))
    else:pack(*map(Path,sys.argv[1:]))
