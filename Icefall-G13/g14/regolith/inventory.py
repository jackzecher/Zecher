"""Independent native soil-depth census at the six saved stages."""
import argparse
from pathlib import Path
import json
import resource
import time
import numpy as np

from audit import BANDS, singleton, sha


def graph(pointer,adj,take):
    """Induced subgraph mapped into compact native indices."""
    ids = np.flatnonzero(take)
    degree = np.diff(pointer)
    local = np.full(len(take),-1,np.int32)
    local[ids] = np.arange(len(ids))
    src = np.repeat(local,degree)
    dest = local[adj]
    use = (src>=0) & (dest>=0) & (src<dest)
    return ids,degree[ids],src[use],dest[use]


def patterns(ids, deg, l, r, z):
    # z is native loose-cover thickness, heights and areas are elsewhere.
    x = np.exp(-np.maximum(0.,z)/.09)
    h, b, a, c = singleton(ids,deg,np.r_[l,r],np.r_[r,l],x)
    use = (deg>=4) & (np.bincount(np.r_[l,r], minlength=len(ids))==deg)
    sharp = ((z[l]<=.03)&(z[r]>=.15)) | ((z[r]<=.03)&(z[l]>=.15))
    return dict(nodes=int(len(ids)), directed_degree_mean=float(deg.mean()),
                edges=len(l), sharp=int(sharp.sum()), jump=len(a), full=int(use.sum()),
                higher=int(h.sum()), lower=int(b.sum()), thin_nodes=int((z<=.03).sum()),
                thick_nodes=int((z>=.15).sum()), median_m=float(np.median(z)))


def bands(h,soil,sed,area,p,adj):
    index = np.searchsorted([200.,600.,1000.],h,side='right')
    out = {}
    for k,name in enumerate(BANDS):
        take = soil & (index==k)
        if not take.any():
            out[name] = None
            continue
        ids,deg,l,r = graph(p,adj,take)
        z = sed[ids]
        data = patterns(ids,deg,l,r,z)
        w = area[ids]
        data.update(area_km2=float(w.sum()/1.e6), cover_m3=float(w@z),
                    thin_km2=float(w[z<=.03].sum()/1.e6),
                    thick_km2=float(w[z>=.15].sum()/1.e6),
                    empty_km2=float(w[z==0.].sum()/1.e6))
        out[name] = data
    return out


def one(src):
    with np.load(src,allow_pickle=False) as z:
        stock = z['f_sed']
        assert stock.min()>=-1.e-9
        mode = z['l_mode']
        sea = float(z['led'][-1,1])
        soil = (mode==0) & (z['l_ocean']==0)
        height = z['f_bed']-sea
        report = bands(height,soil,stock,z['area'],z['p'],z['nb'])
        return dict(seed=int(z['seed']),time=int(z['t']),sea_m=sea,
                    pitch_m=float(z['pitch']),step_yr=float(z['led'][-1,2]),
                    bands=report)


def main(src, dest):
    result = {}
    for seed in (321492,281115):
        start = time.monotonic()
        rows = []
        for stage in range(1,7):
            file = src/str(seed)/f'stage{stage}.npz'
            data = one(file)
            data['sha256'] = sha(file)
            data['stage'] = stage
            hills = data['bands']['hills']
            print(seed,stage,hills,flush=True)
            rows.append(data)
        expected = json.loads((Path(__file__).resolve().parents[1]/
                               'succession'/f'V1-{seed}.json').read_text())
        for band,data in rows[-1]['bands'].items():
            prior = expected['pattern']['bands'][band]
            assert data['edges']==prior['edges']
            assert data['full']==prior['full_rings']
            assert (data['higher'],data['lower']) == (
                prior['soil_only_singletons']['higher'],prior['soil_only_singletons']['lower'])
        result[seed] = dict(stages=rows,wall_s=time.monotonic()-start,
                            peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (dest/'stages.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('src',type=Path)
    p.add_argument('dest',type=Path)
    main(**vars(p.parse_args()))
