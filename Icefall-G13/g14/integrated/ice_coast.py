"""Read-only survey of glacial exposure on moving and present shores."""
from pathlib import Path
import argparse,tempfile,hashlib
from types import SimpleNamespace as NS
import numpy as np
from scipy.spatial import cKDTree
from audit import digest,write,SEEDS
from gauge import read
from spatial import connected

def state(folder,n):
    path=folder/f'stage{n}.npz'
    header=read(folder/f'stage{n}.json')
    expected=header['files'][path.name]
    keys='xy area p nb f_bed f_sed l_ocean l_H f_glac f_peakice'.split()
    def fetch(src):
        with np.load(src,allow_pickle=False) as f:
            assert f['step']==header['step'] and f['t']==header['time'] and int(f['seed'])==int(folder.name)
            if hashlib.sha256(f['f_bed'].tobytes()).hexdigest()!=header['bed_sha256']:raise ValueError('bed')
            return NS(**{k:f[k] for k in keys},sha=expected,meta=header)
    if path.exists():
        assert digest(path)==expected
        return fetch(path)
    import zstandard
    with tempfile.TemporaryFile() as data,path.with_suffix('.npz.zst').open('rb') as src:
        zstandard.ZstdDecompressor().copy_stream(src,data)
        data.seek(0)
        assert hashlib.file_digest(data,'sha256').hexdigest()==expected
        data.seek(0)
        return fetch(data)

def distribution(x,a):
    if not len(x):return None
    assert np.isfinite(x).all() and (a>0.).all()
    i=np.argsort(x,kind='stable')
    w=np.cumsum(a[i])
    return x[i[np.searchsorted(w,w[-1]*np.array([.5,.9,.99,1.]))]]

def geometry(b):
    sea=b.l_ocean.astype(bool)
    nodes=np.repeat(np.arange(len(sea),dtype=np.int32),np.diff(b.p))
    edge=np.zeros(len(sea),bool)
    edge[nodes[sea[nodes]!=sea[b.nb]]]=True
    d=np.full(len(sea),np.inf)
    if sea.any() and not sea.all():
        d[~sea]=cKDTree(b.xy[sea]).query(b.xy[~sea],workers=1)[0]
        d[sea]=cKDTree(b.xy[~sea]).query(b.xy[sea],workers=1,distance_upper_bound=1001.)[0]
    return NS(sea=sea,edge=edge,dist=d)

def regions(g):
    land=~g.sea
    return dict(first200=land&(g.dist<=200.),first1000=land&(g.dist<=1000.),
                inland=land&(g.dist>2000.),shelf=g.sea&(g.dist<=1000.))

def observe(b,m):
    a=b.area[m]
    r=dict(vertices=m.sum(),km2=a.sum()/1.e6)
    for name,raw,cut in [('ice',b.l_H,5.),('peak',b.f_peakice,1.),('excavated',b.f_glac,1.)]:
        x=raw[m]
        r[name]=dict(m=distribution(x,a),over_km2=a[x>cut].sum()/1.e6)
    return r

def survey(b,g,now,index):
    land=~g.sea
    icy=land&(b.l_H>5)
    sea=b.meta['survey_sea']
    m=icy&g.edge
    def frame(groups):return {k:observe(b,x) for k,x in groups.items()}
    return dict(step=b.meta['step'],time=b.meta['time'],pitch=b.meta['pitch'],sea=sea,
        physical_sea=b.meta['step_sea'],input=b.sha,land_km2=b.area[land].sum()/1.e6,
        ice_km2=b.area[icy].sum()/1.e6,neighbors_icy=m.sum(),max_coastal_H_m=b.l_H[m].max(initial=0.),
        nearest_ice_m=g.dist[icy].min() if icy.any() and g.sea.any() else None,
        dated=frame(regions(g)),today=frame({k:v[index] for k,v in regions(now).items()}))

def drowned(b,g):
    depth=b.meta['survey_sea']-b.f_bed+b.f_sed
    bed=depth>0.
    below=(~g.sea)&bed
    groups,size=connected(bed,b.p,b.nb,b.area)
    marine=groups[g.sea&bed]
    accessible=below&np.isin(groups,np.unique(marine))
    shelf=regions(g)['shelf']
    def measures(m):
        v=b.area[m]
        return dict(n=m.sum(),km2=v.sum()*1.e-6,dist_m=distribution(g.dist[m],v),
                    rock_depth_m=distribution(depth[m],v),loose_m=distribution(b.f_sed[m],v),
                    ice_cut_km2={str(k):v[b.f_glac[m]>k].sum()*1.e-6 for k in (1,10,50)})
    return dict(below=measures(below),connected=measures(accessible),shelf=measures(shelf))

def run(w,s,out):
    folder=w/'primary'/str(s)
    model=read(folder/'start.json')['model']
    assert model in ('I4','I5','I6')
    rows=[]
    last=state(folder,6)
    now=geometry(last)
    final=cKDTree(last.xy)
    for n in range(1,7):
        b=last if n==6 else state(folder,n)
        g=now if n==6 else geometry(b)
        if n==6:d,i=np.zeros(len(b.xy)),np.arange(len(b.xy))
        else:d,i=final.query(b.xy,workers=1)
        row=survey(b,g,now,i)
        row.update(max_match_m=d.max(),changed_side_km2=b.area[g.sea!=now.sea[i]].sum()/1.e6)
        rows.append(row)
        print(model,s,n,row['neighbors_icy'],row['nearest_ice_m'],row['today']['first200']['ice']['over_km2'],flush=True)
        del b,g
    for k in rows[-1]['dated']:
        for name in ('ice','peak','excavated'):
            np.testing.assert_equal(rows[-1]['dated'][k][name],rows[-1]['today'][k][name])
    report=drowned(last,now)
    write(out,dict(model=model,seed=s,script=digest(Path(__file__)),records=rows,rock=report))
    print(model,s,report['below']['km2'],report['connected']['km2'],report['shelf']['rock_depth_m'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
