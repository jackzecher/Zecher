"""Hold the same grade test on the same date across six alternate histories."""
from pathlib import Path
import sys,json
import numpy as np
from record19 import spill,SEEDS,read,HERE,digest,frozen
from types import SimpleNamespace


def histories(work,mid,src,seed,k):
    data, = [c for c in read(HERE/'sampling',f'middle{seed}') if c['k']==k]
    for i,(n,name) in enumerate(((8,'middle'),(16,'late'))):
        row, = [r for r in read(HERE/'chronicles',name+str(seed))
                if r['step']==k and r['clock']=='dated']
        yield row,work/f'sync_{seed}_{name}_73'/f'{k}_{n}_dated.npz'
        yield data['rows'][i],mid/f'bed{k}_{n}.npz'
    for j in (0,1):
        yield json.loads((src/f'case{k}_{j}.json').read_text()),src/f'ground{k}_{j}.npz'


def track(work,mid,src,seed):
    k = 150
    folder = work/f'display{seed}'
    with np.load(folder/'mesh.npz') as f:
        M = SimpleNamespace(**dict(f))
    with np.load(folder/f'state{k}.npz') as f:
        rec,Q,sea = f['rec'],f['Q'],float(f['sea'])
        dry = (f['mode']==0)&(f['ocean']==0)
    i = np.flatnonzero(dry&dry[rec]&(rec!=np.arange(len(Q))))
    j,q = rec[i],Q[i]
    rim = np.any((M.xy==0.)|(M.xy==38400.),axis=1)
    flags,clear,levels,stats = [],[],[],[]
    for row,path in histories(work,mid,src,seed,k):
        with np.load(path) as f:
            b,h = f['bed'],f['H']
        assert digest(b)==row['sha256']
        sea_mask,head = spill(len(b),M.u,M.v,rim,b,h,sea)
        bad = b[i]<b[j]-.08
        assert [int(bad.sum()),float(q[bad].sum())]==row['final']['bad']
        assert float(q.sum())==row['final']['flow'] and not h.any()
        emerged = (~sea_mask)&(head-b<=.05)
        flags.append(bad)
        levels.append(b[j]-b[i])
        clear.append(emerged[i]&emerged[j])
        stats.append([row['sha256'],int(bad.sum()),float(q[bad].sum())])
    flags,clear = np.array(flags),np.array(clear)
    all_bad,sometimes = flags.all(axis=0),flags.any(axis=0)
    exposed = all_bad&clear.all(axis=0)
    hist = np.bincount(flags.sum(axis=0),weights=q,minlength=7)
    assert abs(hist.sum()-q.sum())<1.e-10*q.sum()
    def total(mask):
        return [int(mask.sum()),float(q[mask].sum())]
    sites = np.flatnonzero(exposed)
    sites = sites[np.argsort(-q[sites],kind='stable')][:5]
    return dict(seed=seed,k=k,sea=sea,flow=float(q.sum()),states=stats,by_count=hist.tolist(),
                ever=total(sometimes),always=total(all_bad),exposed=total(exposed),
                links=[[int(i[v]),int(j[v]),float(q[v]),np.array(levels)[:,v].tolist()] for v in sites])


def audit(r):
    assert r['seed'] in SEEDS and r['k']==150 and len(r['states'])==6
    scale = r['flow']
    assert abs(sum(r['by_count'])-scale)<1.e-10*scale
    assert abs(r['by_count'][6]-r['always'][1])<1.e-10*scale
    assert abs(scale-r['by_count'][0]-r['ever'][1])<1.e-10*scale
    for i in (0,1):
        assert 0<=r['exposed'][i]<=r['always'][i]<=r['ever'][i]
        assert all(r['always'][i]<=s[1+i]<=r['ever'][i] for s in r['states'])
    print(r['seed'],'percent ever, always, exposed',
          *[100*r[k][1]/scale for k in ('ever','always','exposed')])
    for a,b,q,z in r['links']:
        assert len(z)==6 and min(z)>.08 and q>=0.
        print(a,b,q,min(z),max(z))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    dest,*args = sys.argv[1:]
    path = Path(dest)
    if args:
        seed = int(args[3])
        r = track(*map(Path,args[:3]),seed)
        audit(r)
        path.mkdir(exist_ok=True,parents=True)
        frozen(path,f'links{seed}',r)
        assert read(path,f'links{seed}')==r
    else:
        for seed in SEEDS:
            audit(read(path,f'links{seed}'))
