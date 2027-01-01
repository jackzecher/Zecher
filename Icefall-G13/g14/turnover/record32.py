"""Compare 16 and 32 complete advances with independent ocean and route checks."""
from pathlib import Path
from types import SimpleNamespace
import sys,json
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from record19 import level,SEEDS,DATES,check,read,frozen,digest,distance,HERE


def ocean(M,b,H,sea):
    rim = np.any((M.xy==0.)|(M.xy==38400.),axis=1)
    wet = rim|((b<sea)&(H<1.12*(sea-b)))
    keep = wet[M.u]&wet[M.v]
    graph = csr_matrix((np.ones(keep.sum(),bool),(M.u[keep],M.v[keep])),
                       shape=(len(b),len(b)))
    _,ids = connected_components(graph,directed=False)
    return np.isin(ids,ids[rim])


def check_bed(M,x,p,r,sea):
    with np.load(p) as f:
        bed = f['bed']
        assert digest(bed)==r['sha256'] and f['sed'].min()>=0.
        wet = ocean(M,bed,f['H'],sea)
        if 'water' in f:
            np.testing.assert_array_equal(wet,f['water'])
    dry = (x['mode']==0)&(x['ocean']==0)
    rec,Q = x['rec'],x['Q']
    ok = dry&dry[rec]&(rec!=np.arange(len(Q)))
    bad = ok&(bed<bed[rec]-.08)
    final = r['final']
    assert [int(bad.sum()),float(Q[bad].sum())]==final['bad']
    assert float(Q[ok].sum())==final['flow']
    assert abs(M.area[~wet].sum()/1.e6-final['area_km2'])<1.e-8
    return bed,wet


def assemble(work,mid,src,seed,dates):
    with np.load(work/f'display{seed}'/'mesh.npz') as f:
        M = SimpleNamespace(**dict(f))
    end = read(HERE/'chronicles',f'late{seed}')
    middle = read(HERE/'sampling',f'middle{seed}')
    cases = []
    for k in dates:
        assert k in DATES
        dated, = [r for r in end if r['step']==k and r['clock']=='dated']
        survey, = [c for c in middle if c['k']==k]
        half = survey['rows'][1]
        start = [dated,half]
        old = [work/f'sync_{seed}_late_73'/f'{k}_16_dated.npz',mid/f'bed{k}_16.npz']
        with np.load(work/f'display{seed}'/f'state{k}.npz') as f:
            x = {q:f[q] for q in ('mode','ocean','rec','Q')}
            sea = float(f['sea'])
        rows,refine = [],[]
        for i in (0,1):
            row = json.loads((src/f'case{k}_{i}.json').read_text())
            a = check_bed(M,x,old[i],start[i],sea)
            b = check_bed(M,x,src/f'ground{k}_{i}.npz',row,sea)
            rows.append(row)
            refine.append(distance(M,a,b))
        cases.append(dict(k=k,rows=rows,refinement=refine))
    return cases


def audit(seed,cases):
    dates = [c['k'] for c in cases]
    assert dates and len(set(dates))==len(dates)
    for c in cases:
        k = c['k']
        assert k in DATES and len(c['rows'])==len(c['refinement'])==2
        t, = [v for v in read(HERE/'sampling',f'middle{seed}') if v['k']==k]
        for i,(row,d) in enumerate(zip(c['rows'],c['refinement'])):
            assert (row['pos'],row['step'],row['seed'],row['turns'])==(i,k,seed,32)
            check(row)
            assert row['endpoint']==t['rows'][1]['endpoint']
            assert row['final']['flow']==t['rows'][1]['final']['flow']
            assert len(row['samples'])==32*i
            for j,r in enumerate(row['records']):
                tau = r['ledger'][0]-i*12500./32
                sea = r['ledger'][1]
                assert sea==r['marine']['records'][0]['sea']
                if tau<-2700000.:
                    assert abs(sea-level(tau))<1.e-10
                else:
                    assert tau==-2700000. and sea==row['endpoint']
                if i:
                    assert row['samples'][j]==[tau,sea,max(0.,-sea/125.)]
            assert abs(d['signed_m3'])<=d['abs_m3']+1.e-5
            assert min(d['max_m'],d['sea_delta_km2'],d['changed_km2'])>=0.
            print(seed,k,i,'area, volume, peak, original',
                  d['sea_delta_km2'],d['abs_m3']/1.e9,d['max_m'],
                  100*row['final']['bad'][1]/row['final']['flow'])


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    path,*args = sys.argv[1:]
    dest = Path(path)
    if args:
        work,mid,src = map(Path,args[:3])
        seed = int(args[3])
        assert seed in SEEDS
        cases = assemble(work,mid,src,seed,list(map(int,args[4:])) or list(DATES))
        audit(seed,cases)
        dest.mkdir(exist_ok=True,parents=True)
        frozen(dest,f'fine{seed}',cases)
        assert read(dest,f'fine{seed}')==cases
    else:
        for seed in SEEDS:
            audit(seed,read(dest,f'fine{seed}'))
