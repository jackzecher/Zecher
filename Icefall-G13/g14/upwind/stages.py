"""Read complete stage-one bed histories. Require every sampled post-call hash."""
from pathlib import Path
import numpy as np
import csv,gzip,hashlib,io,json,sys


def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()[:16]


def arm(folder,baseline,seed,draw,changed,area):
    bed=np.load(folder/'bed.npy',mmap_mode='r')
    assert bed.shape==(333,len(area)) and np.isfinite(bed).all()
    raw=seed==281115 and not changed
    result=dict(seed=seed,draw=draw,method='C2' if changed else 'control',
                initial_bed=digest(bed[0]),last=digest(bed[-1]),max_m=float(bed[-1].max()),
                above_zero_km2=float(area[bed[-1]>0].sum()/1.e6))
    if raw:
        a=json.loads((folder/'audit.json').read_text())
        assert a['seed']==seed and a['steps']==332
        for pos,fields in a['epochs'].items():
            assert fields['bed']==digest(bed[int(pos)])
        result['binary']=a['binary']
    else:
        a=json.loads((folder/'setup.json').read_text())
        assert a['seed']==seed and a['steps']==332 and a['division']==1 and a['draw']==draw
        assert a['footprint']==('original' if changed else 'control')
        source=json.loads((baseline/f'full{draw}'/'audit.json').read_text())
        assert a['binary']==source['binary'] and a['initial']==result["initial_bed"]
        records=[json.loads(r) for r in (folder/'records.jsonl').read_text().splitlines()]
        assert len(records)==332
        for pos,r in enumerate(records,1):
            assert r['step']==pos and r['bed']==digest(bed[pos])
        result.update(binary=a['binary'],seconds=records[-1]['wall'],
                      max_ledger_ratio=max(abs(x['ledger'][6]) for x in records),
                      last_model_year=records[-1]['ledger'][0],
                      sea_datum_m=records[-1]['ledger'][1])
        if changed:
            c=[z for r in records for z in r['solves']]
            assert len(c)==len(records)
            result.update(max_net_m3=max(abs(z['balance_m3']) for z in c),
                peak_rock_m=max(z['rock_err_m'] for z in c),min_cover_m=min(z['min_s_m'] for z in c),
                max_residual_m=max(z['residual_m'] for z in c),
                peak_iterations=max(z['iterations'] for z in c),calls=len(c),
                solver_seconds=sum(z['seconds'] for z in c))
    return result,bed


def compare(left,right,area):
    raw=io.StringIO()
    wr=csv.writer(raw)
    wr.writerow(['step','peak_m','mean_abs_m','mean_signed_m','peak_id','vertices_over_cm','vertices_over_m','abs_volume_m3'])
    peaks=[]
    for step,(a,b) in enumerate(zip(left,right)):
        err=b-a
        delta=abs(err)
        peak=float(delta.max())
        peaks.append(peak)
        wr.writerow([step,peak,float(delta.mean()),float(err.mean()),int(np.argmax(delta)),
                     int((delta>.01).sum()),int((delta>1.).sum()),float(delta@area)])
    first={str(q):next((i for i,x in enumerate(peaks) if x>q),None) for q in (0,.001,.01,.1,1.,10.,100.)}
    return dict(first_over_m=first,end_mean_abs_m=float(delta.mean()),end_peak_m=peak,
                end_signed_m=float(err.mean()),peak_over_run_m=max(peaks),end_count_over_m=int((delta>1).sum())),raw


def run(root,reference,where,out,seed):
    count=4 if seed==281115 else 2
    paths={}
    out.mkdir(exist_ok=True,parents=True)
    with np.load(root/str(seed)/'stage1.npz') as a:area,expected=a['area'],a['f_bed']
    meta={}
    for i in range(count):
        for changed in [False,True]:
            key=('C2' if changed else 'legacy')+str(i)
            if seed==281115:folder=where/f'h{i}' if changed else reference/f'full{i}'
            else:folder=where/'repeat321'/(('original' if changed else 'control')+str(i))
            meta[key],paths[key]=arm(folder,reference,seed,i,changed,area)
        np.testing.assert_array_equal(paths[f'C2{i}'][0],paths[f'legacy{i}'][0])
    np.testing.assert_array_equal(paths['legacy0'][-1],expected)
    results={}
    for u,v in ([('legacy0','C20')]+[(k+'0',k+str(i)) for k in ('legacy','C2') for i in range(1,count)]):
        case=u+'_'+v
        results[case],buf=compare(paths[u],paths[v],area)
        (out/f'{seed}-{case}.csv.gz').write_bytes(gzip.compress(buf.getvalue().encode(),mtime=0))
    (out/f'{seed}-stage.json').write_text(json.dumps(dict(meta=meta,compare=results),indent=1,allow_nan=False)+'\n')
    print(seed,'completed',flush=True)


if __name__=='__main__':run(*map(Path,sys.argv[1:-1]),int(sys.argv[-1]))
