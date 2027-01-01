"""Inspect the closing ground without feeding the surveyed water back into it."""
import sys,json
from pathlib import Path
import numpy as np
from trace import BUILD,REF,history,fresh
from minimax import mesh,spill,flux_error
from basins import Basins
from seagate import root,accumulate
from island11 import digest
from record import lines


def main_stem(p,q,marine):
    # Maximum outlet by mean discharge. Ties go to the smallest vertex id.
    outlet = int(np.argmax(np.where(marine,q,-1.)))
    if q[outlet]<=0:
        raise ValueError('no supplied outlet')
    donor = np.full(len(q),len(q),int)
    best = np.zeros_like(q)
    i, = np.where((~marine)&(q>0))
    np.maximum.at(best,p[i],q[i])
    match = i[q[i]==best[p[i]]]
    np.minimum.at(donor,p[match],match)
    path = [outlet]
    while donor[path[-1]]!=len(q):
        path.append(int(donor[path[-1]]))
        if len(path)>len(p):
            raise ValueError('cycle')
    return np.array(path[::-1])


def runoff(form,M,x,ocean):
    H = x['H']
    gw = x['gw'].copy()
    old = H.copy()
    cold = form.world.cold(float(x['t']))
    run,drought,quick = [np.empty(M.N) for _ in range(3)]
    book = np.zeros(9)
    v,d = form.v,form.d
    form.lib.yield13(M.N,*map(v,(M.area,x['rain'],x['bed'],x['sed'],H,ocean)),
                     d(float(x['sea'])),d(cold),d(1.),
                     *map(v,(gw,old,run,drought,quick,book,M.p,M.nb)))
    assert run.min()>=0. and np.all(run[ocean>0]==0.)
    assert abs(book[8])<=1.e-10*book[0] and book[4]==book[5]==0.
    np.testing.assert_allclose(book[3]-book[7],(gw-x['gw'])@M.area,rtol=1.e-10,atol=1.e-5)
    return run*M.area,book

def survey(form,M,x,u,v,length):
    z,H,sea = x['bed'],x['H'],float(x['sea'])
    terrain = z+H
    ocean,head,p,L,order = fresh(np,form,M,z,H,sea)
    marine = ocean!=0
    i = np.arange(M.N)
    assert np.all((p==i)==marine) and np.all(head>=head[p])
    other,w = spill(M.N,u,v,M.rim,z,H,sea)
    np.testing.assert_array_equal(other,marine)
    np.testing.assert_allclose(w,head,rtol=0.,atol=1.e-8)
    source,book = runoff(form,M,x,ocean)
    totals = accumulate(p,np.c_[source,M.area*(~marine)])
    q,area = totals.T.copy()
    native = np.empty(M.N)
    form.lib.accum(M.N,*map(form.v,(p,order,source,native)))
    np.testing.assert_allclose(q,native,rtol=1.e-12,atol=1.e-6)
    err,net = flux_error(p,q,source)
    assert max(abs(err),abs(net))<1.e-11*source.sum()
    routes = root(p)
    assert marine[routes].all()
    for supply,acc in ((source,q),(M.area*(~marine),area)):
        received = np.bincount(routes,weights=supply,minlength=M.N)
        np.testing.assert_allclose(received,acc*marine,rtol=1.e-11,atol=1.e-6)
    b = Basins(terrain,M.area,sea,marine,u,v,length)
    d = np.maximum(0.,head-terrain)*(~marine)
    np.testing.assert_allclose(d,b.limit,rtol=0.,atol=1.e-7)
    pond,balance = b.fill(source)
    back,reverse = b.fill(source,reverse=True)
    np.testing.assert_allclose(pond,back,rtol=0.,atol=1.e-7)
    alt = Basins(terrain,M.area,sea,marine,u,v,length,flip=True)
    flip,tie = alt.fill(source)
    old = x['rec']
    inland = (x['ocean']==0)&(x['mode']==0)
    elig = inland&inland[old]&(old!=i)
    flag = elig&(z<z[old]-.08)
    route = main_stem(p,q,marine)
    assert np.all(p[route[:-1]]==route[1:]) and np.all(np.diff(q[route])>=0.)
    ends = int(route[-1])
    a,j = route[:-1],route[1:]
    gap = (~marine[j])&(terrain[a]+pond[a]<terrain[j]-1.e-8)
    lost = np.maximum(0.,terrain[j]-terrain[a]-pond[a])*(~marine[j])
    info = dict(bed=digest(z),outlet=ends,source=int(route[0]),nodes=len(route),
                route_km=float(L[a].sum()/1.e3),outlet_m3s=float(q[ends]/3.156e7),
                upstream_km2=float(area[ends]/1.e6),land_km2=float(M.area[~marine].sum()/1.e6),
                ice=int((H>0).sum()),uphill=int((z[a]<z[j]-.08).sum()),
                annual_gaps=int(gap.sum()),shortfall_m=float(lost.max(initial=0.)),
                ponds=int((d[a]>.05).sum()),book=book.tolist(),local_error_m3=err,net_error_m3=net,
                ponds_m3=b.volume,annual=balance,tie_m=float(abs(flip-pond).max()),
                reverse_m=float(abs(back-pond).max()),flux_m3=float(q[marine].sum()),
                flagged=[int(flag.sum()),float(x['Q'][flag].sum())],
                flow=float(x['Q'][elig].sum()),rerouted=int((elig&(p!=old)).sum()))
    return info,dict(rec=p,sea_mask=ocean,Q=q,source=source,area=area,capacity=d,
                     pond=pond,alternative=flip,main=route)


def inspect(folder,seed,dest,dates):
    np_,form,_ = history.setup(BUILD,REF,0)
    M = mesh(form,seed)
    with np.load(folder/'start.npz') as file:
        for name in ('xy','area','tri'):
            np.testing.assert_array_equal(file[name],getattr(M,name))
    i = np.repeat(np.arange(M.N),np.diff(M.p))
    use = i<M.nb
    u,v,L = i[use],M.nb[use],M.L[use]
    ledger = {r['k']:r for r in lines(folder/'steps.jsonl') if r['j']==r['n']}
    dest.mkdir(parents=True,exist_ok=False)
    for k in dates:
        row = ledger[k]
        assert row['seed']==seed
        with np.load(folder/f'ground{k}.npz') as f:
            x = dict(f)
        assert digest(x['bed'])==row['bed'] and x['t']==row['ledger'][0]
        assert x['stock'].sum()==row['stock_m3'] and x['sea']==row['ledger'][1]
        info,arrays = survey(form,M,x,u,v,L)
        p = arrays['rec']
        nodes = np.arange(M.N)
        edges = i.astype(np.int64)*M.N+M.nb
        for receivers in (p,x['rec']):
            live = nodes!=receivers
            assert np.all(np.isin(nodes[live]*M.N+receivers[live],edges))
        assert info['flagged']==row['current'] and info['flow']==row['flow']
        with (dest/f'water{k}.npz').open('xb') as out:
            np.savez_compressed(out,**arrays)
        info.update(step=k,seed=seed,n=row['n'])
        print(json.dumps(info,allow_nan=False,separators=(',',':')),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    inspect(Path(sys.argv[1]),int(sys.argv[2]),Path(sys.argv[3]),
            list(map(int,sys.argv[4:])) or list(range(320,333)))
