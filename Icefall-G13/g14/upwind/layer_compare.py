"""Compare C2 and C2+C7 on the same set of completed stage-one steps."""
from pathlib import Path
import gzip,json,sys,hashlib
import numpy as np
from stages import compare,digest

def evaluate(release,base,reference,dest,seed=281115):
    folders=[base/'h0',base/'h1',base/'c7/history0',base/'c7/history1']
    if int(seed)==321492:
        folders=[base/'repeat321'/f'original{d}' for d in range(2)]+[base/'c7'/f'paired{d}' for d in range(2)]
    prefix=['C20','C21','C70','C71']
    with np.load(release/str(seed)/'stage1.npz') as b:area=b['area']
    data=[[json.loads(l) for l in (folder/'records.jsonl').read_text().splitlines()] for folder in folders]
    length=min(map(len,data))
    assert 1<=length<=332
    result=dict(steps=length,final_year=-11000000+25000*length,complete=length==332,meta={},compare={})
    paths={}
    for i,(key,folder,rows) in enumerate(zip(prefix,folders,data)):
        setup=json.loads((folder/'setup.json').read_text())
        assert setup['steps']==332 and setup['division']==1 and setup['seed']==int(seed) and setup['draw']==i%2
        assert setup['binary']==json.loads((reference/f'full{i%2}'/'audit.json').read_text())['binary']
        bed=np.load(folder/'bed.npy',mmap_mode='r')[:length+1]
        assert digest(bed[0])==setup['initial'] and np.isfinite(bed).all()
        for pos,r in enumerate(rows[:length],1):
            assert r['step']==pos and r['bed']==digest(bed[pos])
        current=rows[:length]
        meta=dict(source=setup,terminal=digest(bed[-1]),completed_records=len(rows),seconds=current[-1]['wall'],
                  peak_land_km2=max(r['land'] for r in current),terminal_land_km2=current[-1]['land'],
                  ledger_max_ratio=max(abs(r['ledger'][6]) for r in current))
        paths[key]=bed
        if i>=2:
            np.testing.assert_array_equal(paths[prefix[i-2]][0],bed[0])
            if result['complete']:
                library=base/f'c7/column{i-2}.so'
                assert setup['column']==hashlib.sha256(library.read_bytes()).hexdigest()
                calls=json.loads((folder/'calls.json').read_text())
                assert len(calls)==332 and all(w['step']==j+1 and w['solid'][5]==0 for j,w in enumerate(calls))
                meta.update(max_pass_index=max(w['passes'] for w in calls),
                            limiter_total_m3=sum(w['solid'][4] for w in calls))
        result['meta'][key]=meta
    dest.mkdir(exist_ok=True,parents=True)
    for a,b in [('C70','C71'),('C20','C70'),('C21','C71'),('C20','C21')]:
        label=a+'_'+b
        result['compare'][label],stream=compare(paths[a],paths[b],area)
        (dest/f'{label}.csv.gz').write_bytes(gzip.compress(stream.getvalue().encode(),mtime=0))
        print(label,result['compare'][label]['first_over_m'],flush=True)
    (dest/'response.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')

if __name__=='__main__':evaluate(*map(Path,sys.argv[1:5]),*map(int,sys.argv[5:]))

