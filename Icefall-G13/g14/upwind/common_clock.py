"""Replay the original flow-weighted grade diagnostic on the shared C13 clock."""
import csv,gzip,io,json,sys
from pathlib import Path
import numpy as np
from grade_history import records

def shared(root,destination):
    seed=281115
    dirs={f'{model}_{j}':root/folder for j in range(2) for model,folder in [
        ('C2',f'h{j}'),('C7',f'c7/history{j}'),('C13',f'c13/281115-{j}')]}
    rows={k:records(d/'records.jsonl') for k,d in dirs.items()}
    n=min(map(len,rows.values()))
    assert 0<n<=332
    C=[]
    for k in dirs:
        j=int(k[-1])
        cfg=json.loads((dirs[k]/'setup.json').read_bytes())
        ref=json.loads((dirs[f'C2_{j}']/'setup.json').read_bytes())
        for attr in ('seed','binary','draw','initial','steps'):
            assert cfg[attr]==ref[attr]
        assert cfg['seed']==seed and cfg['steps']==332 and cfg['draw']==j
        for step,h in enumerate(rows[k][:n],1):
            assert h['step']==step
            a=h['ledger']
            assert a[:3]==rows['C2_0'][step-1]['ledger'][:3]
            assert a[0]==-11000000+25000*step and a[2]==25000
            assert 0<=a[7]<=1 and 0<=a[20]<=1 and np.isfinite(a).all()
            C.append([k,step,int(a[0]),a[7],a[20],a[8],a[6],a[14]])
    table=io.StringIO()
    writer=csv.writer(table,lineterminator='\n')
    writer.writerow(['method','step','model_year','post_channel','end_advance','limiter_m3','rock_relative','km2_nonmarine'])
    writer.writerows(C)
    path=destination/'shared.csv.gz'
    path.write_bytes(gzip.compress(table.getvalue().encode(),mtime=0))
    return check(destination)

def check(folder):
    with gzip.open(folder/'shared.csv.gz','rt') as f:table=list(csv.DictReader(f))
    state={}
    for name in sorted(set(a['method'] for a in table)):
        rows=[r for r in table if r['method']==name]
        assert [int(r['step']) for r in rows]==list(range(1,len(rows)+1))
        assert all(int(r['model_year'])==-11000000+25000*int(r['step']) for r in rows)
        summary={'dates':len(rows)}
        for key in ('post_channel','end_advance'):
            x=np.array([float(r[key]) for r in rows])
            assert ((x>=0)&(x<=1)).all()
            summary[key]=dict(active=int((x>0).sum()),max=float(x.max()),peak_step=int(x.argmax()+1),
                mean=float(x.mean()),last=float(x[-1]),final30=float(x[-30:].mean()),
                peak_extent=float(rows[x.argmax()]['km2_nonmarine']))
        summary['clip_sum_m3']=sum(float(r['limiter_m3']) for r in rows)
        summary['max_abs_rock_ratio']=max(abs(float(r['rock_relative'])) for r in rows)
        state[name]=summary
    assert len(state)==6 and len({v['dates'] for v in state.values()})==1
    result=folder/'shared.json'
    if result.exists():assert json.loads(result.read_bytes())==state
    else:result.write_text(json.dumps(state,indent=1,allow_nan=False)+'\n')
    for key,v in state.items():
        print(key,v['dates'],*(round(v[k][m]*100,5) for k in ('post_channel','end_advance') for m in ('mean','max')),
              round(v['clip_sum_m3'],5))

if __name__=='__main__':
    if len(sys.argv)==2:check(Path(sys.argv[1]))
    else:shared(*map(Path,sys.argv[1:]))
