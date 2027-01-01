"""Compare the same contributing land, even when the largest basin changes."""
import sys
from pathlib import Path
import numpy as np
from record12 import compare,read,frozen,SEEDS,DATES
from seagate import root


def trace(a,b,area,xy):
    x,y = root(a['rec']),root(b['rec'])
    main = a['main']
    old,new = main[-1],b['main'][-1]
    land = (x==old)&(a['sea_mask']==0)
    weights = area*land
    q = a['source']*land
    assert abs(q.sum()-a['Q'][old])<q.sum()*1.e-10
    assert abs(weights.sum()-a['area'][old])<weights.sum()*1.e-10
    dry = b['sea_mask']==0
    share = np.bincount(y,weights=weights*dry,minlength=len(area))
    assert abs(share.sum()+weights[~dry].sum()-weights.sum())<1.e-10*weights.sum()
    chosen = int(share.argmax())
    assert share[chosen]>0 and b['sea_mask'][chosen]
    topo = np.linalg.norm(xy[y]-xy[old],axis=1)
    p = main[:-1]
    ranked = int(1+(b['Q'][~dry]>b['Q'][chosen]).sum())
    assert 1<=ranked<=np.count_nonzero(~dry)
    return dict(old=int(old),largest=int(new),heir=chosen,rank=ranked,
                old_km2=float(weights.sum()/1.e6),heir_km2=float(b['area'][chosen]/1.e6),
                same_stem=int((b['rec'][p]==main[1:]).sum()),edges=len(p),
                distance_m=float(np.linalg.norm(xy[chosen]-xy[old])),
                **{label:[float(m[mask].sum()/m.sum()) for mask in [
                    ~dry,dry&(y==chosen),dry&(y==new),dry&(topo<=120.),dry&(topo<=1000.)]]
                   for label,m in [('area',weights),('source',q)]})


def follow(folders):
    with np.load(folders[0]/'start.npz') as x:
        area,xy = x['area'],x['xy']
    rows = []
    for i,base in enumerate(folders[:-1]):
        for j,trial in enumerate(folders[i+1:],start=i+1):
            for d in compare(base,trial,DATES,8):
                k = d['k']
                with np.load(base/f'water/water{k}.npz') as x,np.load(trial/f'water/water{k}.npz') as y:
                    a,b = dict(x),dict(y)
                d.update(first=i,second=j,forward=trace(a,b,area,xy),back=trace(b,a,area,xy))
                rows.append(d)
    return rows


def audit(rows,seed):
    seen = {(i,j,k) for i in range(3) for j in range(i+1,4) for k in DATES}
    for d in rows:
        seen.remove((d['first'],d['second'],d['k']))
        a,b = d['forward'],d['back']
        assert a['old']==b['largest'] and b['old']==a['largest']
        for r in (a,b):
            for name in ('area','source'):
                lost,p,q,near,far = r[name]
                assert min(lost,p,q,near,far)>=0 and max(p,q,near,far)+lost<=1.+1.e-10
                assert near<=far
            assert r['area'][1]>=r['area'][2]-1.e-10
            assert 0<=r['same_stem']<=r['edges']
        if d['k']==332:
            print(seed,d['first'],d['second'],round(d['basin_iou'],4),a)
    assert not seen


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    dest = Path(sys.argv[1])
    if len(sys.argv)>2:
        seed = int(sys.argv[2])
        dirs = list(map(Path,sys.argv[3:]))
        assert seed in SEEDS and len(dirs)==4
        data = follow(dirs)
        audit(data,seed)
        frozen(dest,f'pair{seed}',data)
    else:
        for seed in SEEDS:
            audit(read(dest,f'pair{seed}'),seed)
