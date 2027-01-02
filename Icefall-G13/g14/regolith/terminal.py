"""Terminal-step stocks, budgets and independent replays on archived support."""
import os
import resource
resource.setrlimit(resource.RLIMIT_AS, (975000000,975000000))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
for env in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS',
            'OMP_NUM_THREADS','OMP_THREAD_LIMIT','NUMBA_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[env]='1'
os.environ.pop('LANDSO',None)

import argparse
import ctypes as ct
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import time
import numpy as np
from audit import cohort, content, sha, used
from inventory import bands


def surface(release,succession,work,seed):
    folder = work/str(seed)
    build = (work/'build').resolve()
    ref = json.loads((folder/'replay.json').read_text())
    for name,digest in ref['code'].items():
        assert sha(build/'engine'/name)==digest
    sys.path.insert(0,str(build/'engine'))
    import form
    ids,groups,checks = cohort(release,succession,seed)
    for key,value in checks.items():
        assert ref[key]==value
    m = SimpleNamespace(folder=folder,seed=seed,form=form,
        trace=ref['trace'], identity=ref['equal'], entire_ledger=all(
            len(row['unequal'])==0 for row in ref['advances']))
    with np.load(release/str(seed)/'stage6.npz') as z:
        assert float(z['led'][-1,1])==0. and float(z['led'][-1,2])==400.
        for key in ('p','nb','area','L','fw','xy'):
            setattr(m,key,z[key])
        m.soil = (z['l_mode']==0)&(z['l_ocean']==0)
        m.h = z['f_bed']
        m.s = z['f_sed']
        m.N = len(m.s)
    assert np.array_equal(ids,np.flatnonzero(m.soil&(m.h>=200.)&(m.h<600.)))
    m.groups = {k:ids[v] for k,v in groups.items()}
    m.groups['hills'] = ids
    m.samples = {k:int(i.min()) for k,i in m.groups.items() if k in ('barer','vegetated')}
    for key in ('p','nb','area','L','fw','xy'):
        x = getattr(m,key)
        assert x.flags.c_contiguous and x.dtype==('i4' if key in ('p','nb') else 'f8')
    m.observer = ct.CDLL(str(build/'observer.so'))
    m.observer.repose.restype = ct.c_double
    return m


def inputs(m, name):
    record = m.trace[name]
    src = m.folder/(name+'.npz')
    assert sha(src)==record['input_sha256']
    with np.load(src) as z:
        data = {k:z[k] for k in z.files}
    for k,x in data.items():
        if x.ndim:
            assert x.shape==(m.N,) and x.flags.c_contiguous
            assert x.dtype==dict(skip='u1',zone='?').get(k,'f8')
            if x.dtype=='f8':
                assert np.isfinite(x).all()
    return data


def call(m,name,data,observe=False):
    src = m.observer if observe else m.form.lib
    v,d = m.form.v,m.form.d
    a = m.area
    n = m.N
    kernel = [n,v(m.p),v(m.nb),v(m.L)]
    bed,soil = data['bed'].copy(),data['sed'].copy()
    args = []
    extra,meta = {},{}
    if name=='creep':
        if observe:
            extra = dict.fromkeys(('made','limited','sent','got','demand'))
            for k in extra:
                extra[k] = np.zeros(n)
            args = list(map(v,extra.values()))
        src.creep(*kernel,v(m.fw),v(a),v(data['skip']),v(data['prod']),v(data['Dc']),
                  d(float(data['Sc'])),d(float(data['dt'])),int(data['sub']),v(bed),v(soil),*args)
        meta = {k:float(data[k]) for k in ('Sc','dt','sub')}
    elif name=='repose':
        if observe:
            extra = dict.fromkeys(('sent','got','exhausted','multi','times','narrow','limit'))
            for k in extra:
                extra[k] = np.zeros(n)
            sweeps = np.zeros(60)
            args = [v(m.fw),*map(v,extra.values()),v(sweeps)]
        total = src.repose(*kernel,v(a),d(0.),d(.68),d(.12),60,v(bed),v(soil),v(data['root']),*args)
        meta = dict(moved_m3=total)
        if observe:
            meta['sweep_m3'] = sweeps.tolist()
    else:
        assert name=='spread' and not observe
        metrics = np.zeros(8)
        pot = m.form.shoreface(m,None,bed,0.,data['zone'],20.)
        it = src.spread_pc(*kernel,v(m.fw),v(a),v(data['mob']),v(pot),d(400.),900,
                           v(bed),v(soil),d(1.),v(metrics))
        assert it>=0 and metrics[3]<metrics[4]
        meta = dict(metrics=metrics.tolist())
    return bed,soil,extra,meta


def mass(m,z0,z,h0,h):
    """No sediment density factor. Net flux excludes within-column production."""
    dz = z - z0
    dh = h - h0
    assert min(np.min(h0),np.min(h))>=-1.e-9
    residual = m.area*dh
    pos = residual[residual>0].sum()
    neg = -residual[residual<0].sum()
    return dict(net_surface_m3=float(m.area@dz), net_stock_m3=float(residual.sum()),
                net_cut_m3=float(neg), net_fill_m3=float(pos),
                relative=float(abs(residual.sum())/max(1.,.5*(pos+neg))),
                rock_interface_error_m=float(abs(dz-dh).max()),
                min_stock_m=float(h.min()), min_change_m=float(dh.min()),
                max_change_m=float(dh.max()),
                potential_change_m4=float(m.area@(dz*(z0+.5*dz))))


def grade(m,z):
    # Symmetric maximum grade reproduces the possible production penalty.
    loc = np.empty(m.N)
    m.form.lib.g14_maxgrade(m.N,m.form.v(m.p),m.form.v(m.nb),m.form.v(m.L),
                             m.form.v(z),m.form.v(loc))
    # Positive outgoing maximum uses the actual edge to each lower neighbour.
    q = (np.repeat(z,np.diff(m.p))-z[m.nb])/m.L
    downhill = np.maximum(0.,np.maximum.reduceat(q,m.p[:-1]))
    return loc,downhill


def group_summary(m,name,data,extra,z,h):
    z0,h0 = data['bed'],data['sed']
    loc,down = grade(m,z0)
    out = {}
    for k,i in m.groups.items():
        def mean(x):
            return float(x.mean())
        def count(x):
            return int(np.count_nonzero(x))
        row = dict(n=len(i),mean_A_m2=mean(m.area[i]),mean_loc_grade=mean(loc[i]),
                   mean_down_grade=mean(down[i]),pre_m=mean(h0[i]),post_m=mean(h[i]),
                   bare=int(count(h[i]<=0.)),stripped=count((h0[i]>0.)&(h[i]<=0.)),
                   thin_to_thick=count((h0[i]<=.03)&(h[i]>=.15)),
                   thick_to_thin=count((h0[i]>=.15)&(h[i]<=.03)))
        def metric(field):
            return extra[field][i]
        if name!='spread':
            row.update(sent_nodes=count(metric('sent')),got_nodes=count(metric('got')),
                       sent_m=mean(metric('sent')/m.area[i]),got_m=mean(metric('got')/m.area[i]))
        if name=='creep':
            prod = metric('made')-h0[i]
            row.update(skip=count(data['skip'][i]),limited=count(metric('limited')),
                       all_limited=count(metric('limited')==int(data['sub'])),
                       demanded_m=mean(metric('demand')/m.area[i]),
                       conversion_m=mean(prod),bare_mm_y=mean(data['prod'][i]*1000.),
                       net_mm_y=mean(prod*(1000./float(data['dt']))),
                       p99_mm_y=float(np.quantile(prod*(1000./float(data['dt'])),.99)),
                       Dc=mean(data['Dc'][i]),supercritical=count(loc[i]>.97*float(data['Sc'])))
        elif name=='repose':
            threshold = .68+data['root'][i]*np.exp(-h0[i]/1.5)
            row.update(repeated=count(metric('times')>=2),exhausted=count(metric('exhausted')),
                      multi=count(metric('multi')),pre_unstable=count(down[i]>threshold),
                      narrow=count(metric('narrow')),narrow_m=mean(metric('narrow')/m.area[i]),
                      mean_threshold=mean(threshold),
                      redeposited=count((metric('exhausted')>0.)&(h[i]>0.)))
        elif name=='spread':
            mob = data['mob'][i]
            row.update(active=count((mob>.03)&(mob*400.>.05*m.area[i])&(h0[i]>1.e-4)),
                       shore=count(data['zone'][i]),
                       mobile=count(mob>0.),affected=count(abs(h[i]-h0[i])>1.e-8),
                       lost_m=mean(np.maximum(0.,h0[i]-h[i])),
                       gained_m=mean(np.maximum(0.,h[i]-h0[i])))
        out[k] = row
    return out


def compare_bands(m,h):
    return bands(m.h,m.soil,h,m.area,m.p,m.nb)


def samples(m,name,data,extra,z,h):
    out = {}
    for group,vertex in m.samples.items():
        js = [vertex,*m.nb[m.p[vertex]:m.p[vertex+1]]]
        row = dict(native_id=[int(i) for i in js],area_m2=m.area[js].tolist(),
            z0_m=data['bed'][js].tolist(),h0_m=data['sed'][js].tolist(),
            z_m=z[js].tolist(),h_m=h[js].tolist())
        if name=='creep':
            row.update(production_m=(extra['made'][js]-data['sed'][js]).tolist(),
                       times_capped=extra['limited'][js].tolist())
        if name=='repose':
            row.update(emptied=extra['exhausted'][js].tolist(),
                       transfers=extra['times'][js].tolist(),multi=extra['multi'][js].tolist())
        if name=='spread':
            row['mob'] = data['mob'][js].tolist()
        out[group] = row
    return out


def examine(m,name):
    data = inputs(m,name)
    z,h,extra,meta = call(m,name,data)
    expect = m.trace[name]
    assert content(z)==expect['bed_sha256'] and content(h)==expect['soil_sha256'], name
    stock = data['sed']
    if name!='spread':
        z2,h2,extra,witness = call(m,name,data,True)
        meta.update(observer_bed_max_m=float(abs(z-z2).max()),
                    observer_stock_max_m=float(abs(h-h2).max()),
                    observer_same=content(z)==content(z2) and content(h)==content(h2))
        if name=='creep':
            stock = extra['made']
            meta.update(converted_m3=float(m.area@(stock-data['sed'])),
                        min_production_m=float(np.min(stock-data['sed'])),
                        capped=int(np.count_nonzero(extra['limited'])))
        else:
            meta.update(sweep_m3=witness['sweep_m3'])
        meta.update(sent_m3=float(extra['sent'].sum()),got_m3=float(extra['got'].sum()),
                    worst_balance_m=float(abs((h-stock)-(extra['got']-extra['sent'])/m.area).max()))
    out = dict(terminal_bytes_equal=True,details=meta,transport=mass(m,data['bed'],z,stock,h),
               groups=group_summary(m,name,data,extra,z,h),
               samples=samples(m,name,data,extra,z,h),before=compare_bands(m,data['sed']),
               after=compare_bands(m,h))
    if name=='creep':
        out['converted'] = compare_bands(m,stock)
    return out


def main(release,succession,work,seed):
    start = time.monotonic()
    m = surface(release,succession,work,seed)
    record = dict(seed=seed,identity=m.identity,entire_ledger=m.entire_ledger,
                  script=sha(Path(__file__)),observer=sha(work/'build/observer.cpp'))
    for name in ('creep','repose','spread'):
        record[name] = examine(m,name)
        print(seed,name,record[name]['transport'],record[name]['groups']['barer'],used(),flush=True)
    record.update(wall_s=time.monotonic()-start,peak=used())
    (m.folder/'terminal.json').write_text(json.dumps(record,allow_nan=False,indent=1)+'\n')


def args():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('release','succession','work'):
        p.add_argument(name,type=Path)
    p.add_argument('seed',type=int,choices=(281115,321492))
    return p


if __name__=='__main__':
    main(**vars(args().parse_args()))

