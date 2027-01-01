"""Fresh flood test on the actual input to the final G13 spreading call."""
from terminal import args, inputs, surface, used, mass, call, compare_bands
from audit import content, sha
from instrument import once
from pathlib import Path
from types import SimpleNamespace
import ctypes as ct
import json
import os
import subprocess
import time
import numpy as np


def witness(work):
    """Track gross transfer, the exact sequential inventory and the solver limit."""
    src = (work/'build/engine/land.cpp').read_text()
    s = src[:src.index('#include "watershed.hpp"')]
    s += (work/'build/engine/spread_pc.hpp').read_text()
    s = once(s,'D relax,D*report){','''D relax,D*report,D*asked,D*ready,D*sent,D*got){''')
    s = once(s,'for(I a:od){','''for(I a:od){
        asked[on[a]]=o[a];
        ready[on[a]]=sed[on[a]]*A[on[a]]+dv[a];''')
    s = once(s,'dv[a]-=v;dv[J[k]]+=v;',
                'dv[a]-=v;dv[J[k]]+=v;sent[on[a]]+=v;got[on[J[k]]]+=v;')
    file = work/'build/water.cpp'
    file.write_text(s)
    lib = file.with_suffix('.so')
    subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-march=native','-fno-math-errno',
                    '-fopenmp','-shared','-fPIC',str(file),'-o',str(lib)],check=True)
    return ct.CDLL(str(lib.resolve())),sha(file)


def observe(lib,m,data):
    v,d = m.form.v,m.form.d
    z,h = data['bed'].copy(),data['sed'].copy()
    pot = m.form.shoreface(m,None,z,0.,data['zone'],20.)
    metrics = np.zeros(8)
    requested,available,sent,got = (np.zeros(m.N) for i in range(4))
    steps = lib.spread_pc(m.N,v(m.p),v(m.nb),v(m.L),v(m.fw),v(m.area),v(data['mob']),
        v(pot),d(400.),900,v(z),v(h),d(1.),v(metrics),v(requested),v(available),v(sent),v(got))
    assert steps>=0 and metrics[3]<metrics[4]
    if content(z)!=m.trace['spread']['bed_sha256'] or content(h)!=m.trace['spread']['soil_sha256']:
        raise ValueError('observer changed original result')
    w = SimpleNamespace(sent=sent,got=got,limited=requested>.999*available)
    w.record = dict(terminal_bytes_equal=True,moved_m3=float(sent.sum()),
        balance_m3=float(sent.sum()-got.sum()),
        max_column_error_m=float(np.max(abs((got-sent)/m.area-(h-data['sed'])))),
        capped=int(np.count_nonzero(w.limited)),metrics=metrics.tolist())
    return w


def flood(form,m,bed,ice,rim):
    sea = 0.
    v,d = form.v,form.d
    o = np.empty(m.N,np.uint8)
    h = np.empty(m.N)
    result = form.lib.route(m.N,v(m.p),v(m.nb),v(m.L),v(bed),v(ice),v(rim),d(sea),v(o),v(h),
                            v(np.empty(m.N,np.int32)),v(np.empty(m.N)),
                            v(np.empty(m.N,np.int32)))
    assert result==m.N
    water = h-bed
    assert np.all(water[o==0]>=-1.e-8)
    status = np.zeros(m.N,np.uint8)
    status[(o==0)&(ice==0.)&(water>0.)] = 1
    status[(o==0)&(ice==0.)&(water>.05)] = 2
    status[(o==0)&(ice>0.)] = 3
    status[o!=0] = 4
    return status,water


def kinds(status):
    return dict(zip(('draining','positive_to_5cm','fresh_over_5cm','grounded','marine'),
                     (int(k) for k in np.bincount(status,minlength=5))))


def census(m,data,status,w):
    mob = data['mob']
    before = data['sed']
    zone = data['zone']
    mobile = mob>0.
    active = (mob>.03)&(mob*400.>.05*m.area)&(before>1.e-4)
    dry = (status<2)&~zone
    ended = before-m.s
    loss = ended>1.e-8
    stripped = (before>=.15)&(m.s<=.03)
    out = {}
    for name,i in {**m.groups,'under200':np.flatnonzero(m.soil&(m.h<200.)),
                  'upper':np.flatnonzero(m.soil&(m.h>=600.)),'all':np.arange(m.N)}.items():
        row = dict(n=len(i),incoming=kinds(status[i]),wave_zone=int(np.count_nonzero(zone[i])))
        for label,mask in (('mobile',mobile),('active',active),('loss',loss),
                           ('sent',w.sent>0.),('capped',w.limited),('thick_to_thin',stripped)):
            j = i[mask[i]]
            row[label] = dict(n=len(j),incoming=kinds(status[j]),
                wave_zone=int(np.count_nonzero(zone[j])),
                dry_nonwave=int(np.count_nonzero(dry[j])),
                sent_m3=float(w.sent[j].sum()),net_loss_m3=float(ended[j]@m.area[j]))
        row.update(active_loss=int(np.count_nonzero(active[i]&loss[i])),
                   active_capped=int(np.count_nonzero(active[i]&w.limited[i])),
                   capped_stripped=int(np.count_nonzero(stripped[i]&w.limited[i])),
                   dry_active_capped=int(np.count_nonzero(dry[i]&active[i]&w.limited[i])),
                   outside_active_sent=int(np.count_nonzero(~active[i]&(w.sent[i]>0.))))
        out[name] = row
    return out


def contrasts(m,h):
    def counts(group):
        ids = m.groups[group]
        return dict(mean_m=float(h[ids].mean()),thin=int(np.count_nonzero(h[ids]<=.03)),
            thick=int(np.count_nonzero(h[ids]>=.15)),zero=int(np.count_nonzero(h[ids]==0.)))
    x = np.exp(-np.maximum(h,0.)/.09)
    end = x[m.groups['barer_end']]-x[m.groups['vegetated_end']]
    return dict(groups={key:counts(key) for key in m.groups},bands=compare_bands(m,h),
                retained_signed_pairs=int(np.count_nonzero(end>=.5)),
                reversed_signed_pairs=int(np.count_nonzero(end<=-.5)))


def trial(m,data,status,mask_dry,mask_ice):
    local = {**data,'mob':data['mob'].copy()}
    width = m.fw
    dry = (status<2)&~data['zone']
    ice = status==3
    if mask_dry:
        local['mob'][dry] = 0.
    if mask_ice:
        local['mob'][ice] = 0.
        touched = np.repeat(ice,np.diff(m.p))|ice[m.nb]
        m.fw = np.where(touched,0.,m.fw)
    try:
        z,h,_,meta = call(m,'spread',local)
    finally:
        m.fw = width
    if not (mask_dry or mask_ice):
        assert content(z)==m.trace['spread']['bed_sha256'] and content(h)==m.trace['spread']['soil_sha256']
    if mask_ice:
        assert np.array_equal(z[ice],data['bed'][ice]) and np.array_equal(h[ice],data['sed'][ice])
    shifts = abs(z-m.h)
    return dict(**contrasts(m,h),budget=mass(m,data['bed'],z,data['sed'],h),
                metrics=meta['metrics'],max_change_from_G13_m=float(shifts.max()),
                changed_terrestrial_m2=float(m.area[m.soil&(shifts>1.e-8)].sum()),
                dry_net_loss_m3=float((data['sed'][dry]-h[dry])@m.area[dry]),
                covered_motion_m3=float(abs(z[ice]-data['bed'][ice])@m.area[ice]),
                bed_sha256=content(z),stock_sha256=content(h))


def main(release,succession,work,seed):
    start = time.monotonic()
    observer,hash_ = witness(work)
    m = surface(release,succession,work,seed)
    assert m.identity and m.entire_ledger
    data = inputs(m,'spread')
    with np.load(release/str(seed)/'stage6.npz') as z:
        ice,rim = z['l_H'],z['rim']
        end = z['l_mode']
        ocean = z['l_ocean']
    # The final route in hydro uses a 5 m retained-ice threshold. Reproduce
    # its exact mask as a harness check, independently from the actual solve.
    final,_ = flood(m.form,m,m.h,np.where(ice>5.,ice,0.),rim)
    assert np.array_equal(final==4,ocean!=0)
    assert np.array_equal(final==2,end==2)
    assert np.array_equal(final==3,end==1)
    status,water = flood(m.form,m,data['bed'],ice,rim)
    w = observe(observer,m,data)
    out = dict(seed=seed,witness_sha256=hash_,source_sha256=sha(Path(__file__)),
               observer=w.record,base=census(m,data,status,w),incoming=contrasts(m,data['sed']))
    print(seed,out['base']['barer'],used(),flush=True)
    del w
    for key,dry,shield in (('reference',False,False),('dry',True,False),
                           ('ice',False,True),('both',True,True)):
        out[key] = trial(m,data,status,dry,shield)
        print(seed,key,out[key]['groups']['barer'],out[key]['bands']['hills'],
              out[key]['budget']['relative'],used(),flush=True)
    out.update(wall_s=time.monotonic()-start,peak=used())
    (m.folder/'water.json').write_text(json.dumps(out,allow_nan=False,indent=1)+'\n')


if __name__=='__main__':
    main(**vars(args().parse_args()))

