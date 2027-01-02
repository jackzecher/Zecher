"""Capture a closed downstream domain from an exact rerun of the unchanged S1 water account."""
from pathlib import Path
import json,argparse,sys,ctypes as ct
from types import SimpleNamespace as NS
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'seasons'))
import model,run

def mesh(path,lib):
    with np.load(path,allow_pickle=False) as f:
        g=NS(**{k:f[k] for k in ['p','nb','L','fw','rim','f_bed','area','l_rec','l_ocean','l_ord','l_mode','l_H','l_w']})
        if f['t']!=0:raise ValueError('sea level assumption requires the present day')
    g.n=len(g.area);g.route=ct.CDLL(str(lib.resolve())).route
    g.ix=np.flatnonzero(g.l_mode==1)
    g.initial=np.where(g.l_H>5.,g.l_H,0.)
    if not np.array_equal(g.ix,np.flatnonzero(g.initial)):raise ValueError('marine ice')
    for k in ['p','nb','l_rec','l_ord']:
        if getattr(g,k).dtype!=np.int32:raise TypeError(k)
    for k in ['f_bed','L','fw','area','l_w','l_H']:
        if getattr(g,k).dtype!=np.float64:raise TypeError(k)
    assert g.rim.dtype==np.uint8
    return g

def flood(g,pressure):
    if pressure.shape!=(g.n,) or pressure.dtype!=np.float64 or np.min(pressure)<0:raise ValueError('head')
    sea=np.empty(g.n,'u1');w=np.empty(g.n);rec=np.empty(g.n,'i4')
    order=np.empty_like(rec);length=np.empty_like(w)
    def addr(v):
        if not v.flags.c_contiguous:raise ValueError('CSR layout')
        return ct.c_void_p(v.ctypes.data)
    k=g.route(g.n,*map(addr,[g.p,g.nb,g.L,g.f_bed,pressure,g.rim]),ct.c_double(0.),*map(addr,[sea,w,rec,length,order]))
    if k!=g.n or not np.array_equal(sea,g.l_ocean):raise ArithmeticError('boundary changed')
    return w,rec,order

def domain(g):
    """Include the full wet and dry influence cone, its neighbors, flats and seaward closure."""
    frozen=flood(g,g.initial)
    for a,b in zip(frozen,[g.l_w,g.l_rec,g.l_ord]):np.testing.assert_array_equal(a,b)
    bottom,rd,_=flood(g,np.zeros(g.n))
    if (bottom>g.l_w).any():raise ArithmeticError('head not monotone')
    moving=(bottom!=g.l_w)|(g.initial>0.)
    def around(i):return g.nb[g.p[i]:g.p[i+1]]
    A=set(np.flatnonzero(moving))
    for i in list(A):A.update(around(i))
    # Flat spill parents depend on discovery order, even when levels match.
    todo=list(A)
    while todo:
        i=todo.pop()
        for j in around(i):
            if j in A or g.l_ocean[j]:continue
            if bottom[i]<=g.l_w[j] and bottom[j]<=g.l_w[i]:
                todo.append(j);A.add(j)
    if any(i not in A for i in np.flatnonzero(rd!=g.l_rec)):raise ValueError('not closed at endpoint')
    U=set(A)
    for i in A:U.update(around(i))
    todo=list(U)
    while todo:
        i=todo.pop()
        for j in (rd[i],g.l_rec[i]):
            if j not in U:todo.append(j);U.add(j)
    idx=np.array(sorted(U),'i4')
    inside=np.zeros(g.n,bool);inside[idx]=True
    incoming=np.flatnonzero((~inside)&inside[g.l_rec]).astype('i4')
    assert np.all(inside[g.l_rec[idx]]) and np.all(inside[rd[idx]])
    return idx,incoming,np.array(sorted(A),'i4'),bottom

def collect(release,supply,source,build,out,seed):
    r=source/str(seed);d=out/str(seed);d.mkdir(exist_ok=True,parents=True)
    raw=release/str(seed)/'stage6.npz'
    plan=json.loads((r/'plan.json').read_text())
    lib=build/'engine'/'land.so'
    g=mesh(raw,lib);idx,inc,active,bottom=domain(g)
    print('domain',len(idx),len(inc),'front',len(active),'starting ice',len(g.ix),flush=True)
    ix=g.ix
    if len(idx)>5000:raise ValueError('storage review')
    del g
    m=model.terrain(raw,supply/f'{seed}-new.npz',seed)
    np.testing.assert_array_equal(ix,np.flatnonzero(m.ice0))
    if plan['input_sha256']!=m.info['input_sha256'] or plan['years']!=5 or plan['steps']!=1 or plan['instant'] or plan['dry'] or plan['reverse'] or plan['mobility']!=1.:
        raise ValueError('requires the S1 control')
    if plan['first']!=m.first:raise ValueError('different annual source')
    year0=model.start(m);work=model.scratch(m);series=model.weather.weather(5,plan['weather'])
    with np.load(r/'sites.npz') as old:
        np.testing.assert_array_equal(series,old['met'])
        np.testing.assert_array_equal(m.obs,old['ids'])
    # Include whole level pools, even where an unaffected external branch
    # contributes to the same store before reaching our sample.
    roots=m.root[inc][(m.root[inc]>=0)&(m.root[inc]!=inc)]
    if len(roots):
        idx=np.union1d(idx,np.flatnonzero(np.isin(m.root,roots))).astype('i4')
        inside=np.zeros(len(m.area),bool);inside[idx]=True
        inc=np.flatnonzero((~inside)&inside[m.rec]).astype('i4')
        assert np.all(inside[m.rec[idx]])
        print('whole pools',len(np.unique(roots)),len(idx),len(inc),flush=True)
    if np.any((m.root[inc]>=0)&(m.root[inc]!=inc)):
        # A shared pond extending beyond a graph cut invalidates a naive node budget.
        raise ValueError('pond straddles inflow boundary')
    info=dict(seed=seed,first=int(m.first),sites=len(idx),incoming=len(inc),front=len(active),
              ice=len(ix),sha=m.info['input_sha256'],mesh=model.sha(lib),years=[])
    np.savez(d/'domain.npz',idx=idx,inc=inc,active=active,ix=ix,initial=m.ice0[ix],mouths=plan['mouths'],
        old_pool=m.root[idx],old_store=m.volume[idx],old_area=m.footprint[idx],old_width=m.sill[idx],
        annual=m.annual[idx],pet=m.pet[idx],bottom=bottom[idx],native_area=m.area_in[idx])
    for yr in range(5):
        dest=d/f'inputs-{yr}.npz'
        if dest.exists():
            with np.load(dest) as prev:
                if str(prev['state'])!=info['sha']:raise ValueError('stale')
                np.testing.assert_array_equal(prev['idx'],idx)
            run.restore(r/f'state-{yr}.npz',year0)
        else:
            Q=np.load(r/f'q-{yr}.npy',mmap_mode='r')
            with np.load(r/f'year-{yr}.npz') as z:ledger=z['budgets']
            wet=np.empty((365,len(ix)))
            local=np.empty((365,len(idx)));ref=np.empty_like(local);edges=np.empty((365,len(inc)))
            for a in range(365):
                day=365*yr+a
                q,t=model.advance(m,year0,work,series[day],day)
                model.verify(t)
                np.testing.assert_array_equal(t,ledger[a])
                np.testing.assert_array_equal(q[m.obs].astype('f4'),Q[a])
                wet[a]=year0.ice[ix]
                local[a]=work.quick[idx]+work.returns[idx]
                ref[a]=work.q[idx]
                edges[a]=work.q[inc]
                if a%60==0:print(seed,yr+1,a+1,'ice',float(wet[a].max()),flush=True)
            with np.load(r/f'state-{yr}.npz') as f:
                for k,v in vars(year0).items():np.testing.assert_array_equal(v,f[k])
            t=dest.with_suffix('.tmp.npz')
            np.savez_compressed(t,idx=idx,state=info['sha'],wet=wet,local=local,ref=ref,edges=edges)
            t.replace(dest)
        info['years'].append(dict(year=yr+1,archive=model.sha(dest),baseline=model.sha(r/f'q-{yr}.npy')))
        (d/'matched.json').write_text(json.dumps(info,indent=1)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['release','supply','source','build','out']:p.add_argument(k,type=Path)
    p.add_argument('seed',type=int)
    collect(**vars(p.parse_args()))
