"""Compare integrated experiments at exactly the same fine clock and coordinates."""
from pathlib import Path
import sys
import numpy as np
from pulses5 import frozen
from pairs12 import trace
from record import SEEDS,read,lines
from account13 import DAYS
from island11 import digest

HERE = Path(__file__).resolve().parent


def check(path,seed,kind):
    src = lines(path/'steps.jsonl')
    if kind=='atlas':
        a = read(HERE/'atlas-data','rivers%d'%seed)['cases']['16']['steps']
    elif kind=='plume':
        a = read(HERE/'arrival','coast%d_16'%seed)['steps']
    else:
        a = read(HERE/'banks','bank%d_16_%s'%(seed,kind))['updates']
    assert a==src and len(src)==208
    return src


def pair(a,b,area,xy):
    za,wa = a
    zb,wb = b
    land = (wa['sea_mask']==0)|(wb['sea_mask']==0)
    dz = zb-za
    mag = abs(dz)
    peak = int(np.argmax(mag))
    def mask(sel):
        return float(area[sel].sum()/1.e6)
    return dict(peak=peak,low=float(dz.min()),high=float(dz.max()),maximum=float(mag[peak]),
        quantile=np.percentile(mag[land],[50,95,99]).tolist(),
        changed_km2=mask(wa['sea_mask']!=wb['sea_mask']),
        above10_km2=mask(land&(mag>10)),land_km2=mask(land),
        signed_m3=float(dz@area),unsigned_m3=float(mag@area),
        path_m=float(mag[wa['main']].max()),path_back_m=float(mag[wb['main']].max()),
        forward=trace(wa,wb,area,xy),back=trace(wb,wa,area,xy))


def collect(seed,models,paths):
    trials = dict(zip(models,paths,strict=True))
    data = {name:check(path,seed,name) for name,path in trials.items()}
    with np.load(paths[0]/'start.npz') as start:
        for path in paths[1:]:
            with np.load(path/'start.npz') as x:
                for field in start.files:
                    np.testing.assert_array_equal(start[field],x[field])
        area,xy = start['area'],start['xy']
    sources = read(HERE/'atlas-data','rivers%d'%seed)
    point, = [q['peak_id'] for q in sources['contrast'] if q['n']==16 and q['k']==332]
    out = []
    for k in DAYS:
        worlds = {}
        for label,path in trials.items():
            with np.load(path/('ground%d.npz'%k)) as f,np.load(path/('water/water%d.npz'%k)) as w:
                z = f['bed']
                j = (k-319)*16-1
                assert digest(z)==data[label][j]['bed']
                worlds[label] = z,dict(w)
        pairs = {}
        for i,x in enumerate(models):
            for y in models[i+1:]:
                pairs[x+'_'+y] = pair(worlds[x],worlds[y],area,xy)
        points = sorted({point}|{r['peak'] for r in pairs.values()})
        heights = {str(i):{key:float(z[i]) for key,(z,_) in worlds.items()} for i in points}
        out.append(dict(k=k,pairs=pairs,heights=heights))
    return dict(seed=seed,point=point,models=models,dates=out)


def audit(item,models):
    assert item['models']==models and [r['k'] for r in item['dates']]==list(DAYS)
    assert item['seed'] in SEEDS
    for day in item['dates']:
        assert str(item['point']) in day['heights']
        assert set(day['pairs'])=={x+'_'+y for i,x in enumerate(models) for y in models[i+1:]}
        for key,d in day['pairs'].items():
            x,y = key.split('_')
            z = day['heights'][str(d['peak'])]
            assert d['maximum']==max(-d['low'],d['high'])==abs(z[y]-z[x])
            assert 0<=d['above10_km2']<=d['land_km2']
            assert max(d['quantile']+[d['path_m'],d['path_back_m']])<=d['maximum']
            assert abs(d['signed_m3'])<=d['unsigned_m3']+1.e-4
            for r in (d['forward'],d['back']):
                assert 0<=r['same_stem']<=r['edges']
                for name in ('source','area'):
                    lost,heir,main,near,far = r[name]
                    assert min(r[name])>=0 and near<=far
                    assert lost+max(heir,main,far)<=1.+1.e-10
            assert d['forward']['old']==d['back']['largest']
            if day['k']==332:
                print(item['seed'],key,'median, p95, peak, area>10, path, same outlet land',
                    *d['quantile'][:2],d['maximum'],d['above10_km2'],d['path_m'],d['forward']['area'][1])
        if day['k']==332:
            print(item['point'],day['heights'][str(item['point'])])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    label = sys.argv[1]
    models = {'arrival':['atlas','plume'],'banks':['atlas','spread','shared','both']}[label]
    dest = Path(sys.argv[2])
    if len(sys.argv)>3:
        seed = int(sys.argv[3])
        record = collect(seed,models,list(map(Path,sys.argv[4:])))
        audit(record,models)
        dest.mkdir(exist_ok=True,parents=True)
        frozen(dest,'fine%d'%seed,record)
    else:
        for seed in SEEDS:
            a = read(dest,'fine%d'%seed)
            assert a['seed']==seed
            audit(a,models)
