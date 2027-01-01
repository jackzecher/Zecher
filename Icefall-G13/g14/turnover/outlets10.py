"""T10. Moving marine contact with the incoming land fixed."""
from pathlib import Path
import sys,json
import numpy as np
from scipy.optimize import brentq
from trace import DATES,history,BUILD,REF,fresh
from minimax import spill,mesh
from seagate import (occupation,root,accumulate,tracer,release,distance,
                     sample,transport)
PERIOD = 25000.
GRID = [2**k for k in range(13)]


def level(t):
    a = -t
    return -6+12*np.sin(2*np.pi*a/41e3)+4*np.sin(2*np.pi*a/405e3)


def extrema(start,end):
    # Between successive dominant derivative peaks of opposite sign there
    # is one zero. A perturbation of < 0.034 of the peak can only move that
    # zero to where the dominant sine has magnitude > .999. The second
    # derivative keeps its sign in that neighborhood.
    def slope(t):
        return np.cos(2*np.pi*t/41e3)+(41/1215)*np.cos(2*np.pi*t/405e3)
    half = 20500.
    times = [start]
    for n in range(int(np.floor(start/half)),int(np.ceil(end/half))):
        x = brentq(slope,n*half,(n+1)*half)
        if start<x<end:
            times.append(x)
    return np.array(times+[end])


def levels(world,start,n,scheme):
    lag = .5 if scheme=='mid' else 0.
    return np.array([world.sealevel(start+(j-lag)*PERIOD/n) for j in range(1,n+1)])


def grades(x,bed,wet):
    r = x['rec']
    land = (x['ocean']==0)&(x['mode']==0)
    i = np.flatnonzero(land & land[r] & (r!=np.arange(len(r))))
    j = r[i]
    f = np.maximum(wet[i],wet[j])
    def weights(a):
        q = x['Q'][i[a]]
        return dict(links=len(q),flow=float(q.sum()),some=float(q[f[a]>0.].sum()),
                    mean=float(q@f[a]),dry=float(q[f[a]==0.].sum()))
    return dict(all=weights(np.ones(len(i),bool)),flat=weights(bed[i]<=bed[j]),
                bad=weights(bed[i]<bed[j]-.08))

def arrivals(parent,h,wet,local,world,start):
    index = np.arange(len(parent))
    inversion = h[parent]>h
    out = dict(inversions=int(inversion.sum()),
               max_up_m=float(np.max(h[parent]-h,initial=0.)))
    try:
        q = accumulate(parent,local)
        truth,direct,err = release(parent,local,q,wet)
    except ValueError as e:
        out.update(failure=str(e))
        return out,None
    out.update(direct=direct.tolist(),residual=err.tolist(),
               receiving=(truth>0.).sum(axis=0).tolist(),samples=[])
    assert np.all(wet[parent==index]==1.)
    for scheme in ('right','mid'):
        for n in GRID:
            lv = levels(world,start,n,scheme)
            test,now,delta = release(parent,local,q,sample(h,lv))
            row = dict(scheme=scheme,n=n,net=delta.tolist(),error=distance(test,truth),
                       direct=now.tolist())
            if n in (1,8):
                other = sum(transport(parent,local,h<v) for v in lv)/n
                row['independent'] = distance(test,other)
                assert max(row['independent'])<1.e-10
            out['samples'].append(row)
    return out,truth


def trial(folder,form,M,u,v,seed,k):
    with np.load(folder/f'display{seed}/state{k}.npz') as f:
        x = {name:f[name] for name in ('Q','rec','ocean','run','mode','sea',
                                        'river','z_start','z_spread_pc')}
        ice = f['H'] if 'H' in f else None
    with np.load(folder/f't{seed}_0/stages{k}.npz') as f:
        if ice is None:
            assert seed==321492 and k==320 and not f['H'].any()
            ice = f['H']
        np.testing.assert_array_equal(ice,f['H'])
        for key in x.keys()-{'river'}:
            np.testing.assert_array_equal(x[key],f[key])
    end = -11.e6+k*PERIOD
    start = end-PERIOD
    turns = extrema(start,end)
    sealevel = form.world.sealevel
    z = x['z_start']
    ocean = x['ocean']!=0
    rec = x['rec']
    assert float(x['sea'])==sealevel(end)
    assert z.min()>-10000. and end<=-2.7e6
    _,h = spill(M.N,u,v,M.rim,z+ice/1.12,np.zeros_like(ice),-10000.)
    low = min(level(turns).min(),sealevel(end))-.001
    wet = occupation(h,turns,level)
    assert np.all((wet>=0)&(wet<=1))
    probes = np.unique(np.r_[turns,np.linspace(start,end,17)])
    for t in probes:
        if t<-2.7e6:
            assert level(t)==sealevel(t)
        marine,_,receivers,_,_ = fresh(np,form,M,z,ice,sealevel(t))
        np.testing.assert_array_equal(h<sealevel(t),marine)
    np.testing.assert_array_equal(ocean,marine)
    np.testing.assert_array_equal(rec,receivers)
    sea0,_,deep,_,_ = fresh(np,form,M,z,ice,low)
    np.testing.assert_array_equal(h<low,sea0)
    paths = np.where(ocean,deep,rec)
    input_m3 = x['run']*M.area*(~ocean)*PERIOD
    local,miss = tracer(rec,input_m3,x['river'])
    control = transport(rec,local,ocean)
    expected = np.c_[x['Q']*PERIOD*ocean,x['river']]
    err = abs(control-expected).sum(axis=0)
    np.testing.assert_allclose(err,[0.,miss],rtol=1.e-9,atol=1.e-9*local.sum(axis=0).max())
    np.testing.assert_allclose(control[:,0],expected[:,0],rtol=1.e-10,atol=1.e-6)
    row = dict(seed=seed,step=k,vertices=int(M.N),ice=int((ice>0).sum()),
               branches=turns.tolist(),heights=level(turns).tolist(),low=float(low),
               end=sealevel(end),flood_checks=len(probes)+1,
               changed=int(np.sum((wet>0)&(wet<1))),error=err.tolist(),
               total=local.sum(axis=0).tolist(),unassigned_m3=miss,
               t1=grades(x,x['z_spread_pc'],wet))
    with np.load(folder/f'sync_{seed}_middle_73/{k}_8_dated.npz') as src:
        row['t9'] = grades(x,src['bed'],wet)
    row['extended'],a = arrivals(paths,h,wet,local,form.world,start)
    row['deep'],b = arrivals(deep,h,wet,local,form.world,start)
    if a is not None:
        np.testing.assert_array_equal(transport(paths,local,ocean),control)
        row['terminal_error'] = distance(control,a)
    if b is not None and a is not None:
        row['paths'] = distance(a,b)
    return row


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    folder,seed = Path(sys.argv[1]),int(sys.argv[2])
    np_,form,_ = history.setup(BUILD,REF,0)
    M = mesh(form,seed)
    i = np.repeat(np.arange(M.N),np.diff(M.p))
    use = i<M.nb
    for k in list(map(int,sys.argv[3:])) or DATES:
        row = trial(folder,form,M,i[use],M.nb[use],seed,k)
        print(json.dumps(row,allow_nan=False,separators=(',',':')),flush=True)
