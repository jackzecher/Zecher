"""Measure sensitivity to available energy using the actual upstream section."""
import argparse
import ctypes as ct
import json
from pathlib import Path
import resource
import numpy as np
from terrain import (HERE,DEFAULT,SEEDS,YEAR,Terrain,check_array,compile_library,digest,
                     emit,packed,ptr,state)
from banks import stats

MODES = ('depth_05cm','depth_10cm','depth_20cm','half_crest','crest','archive')
KEYS = ('bed','crest','stage','area','speed','head','next_bed','next_crest',
        'all_capacity','axis_capacity','contained_capacity')


class Transfer:
    def __init__(self,work):
        folder = digest(HERE/'rays.cpp')[:10]+digest(HERE/'energy.cpp')[:10]
        self.lib = compile_library('transfer',work/folder)
        self.lib.ray_error.restype = ct.c_char_p

    def call(self,name,*args):
        if getattr(self.lib,name)(*args) < 0:
            raise ArithmeticError(self.lib.ray_error().decode())

    def probe(self,x,z,i,H,E):
        a = check_array(x,'f8',(len(x),))
        b = check_array(z,'f8',(len(x),))
        out = np.empty(3)
        self.call('uniform_test',len(x),ptr(a),ptr(b),int(i),ct.c_double(H),ct.c_double(E),ptr(out))
        return out

    def solve(self,tin,donors,radii,q,archive,planes):
        n = len(donors)
        i = check_array(donors,'i4',(n,))
        r = check_array(radii,'f8',(n,3))
        Q = check_array(q,'f8',(n,))
        ctl = check_array(archive,'f8',(n,2,2))
        out = np.empty((n,2,len(MODES),len(KEYS)))
        self.call('transfer',tin.p,n,int(planes),ptr(i),ptr(r),ptr(Q),ptr(ctl),ptr(out))
        if not np.isfinite(out).all():
            raise ArithmeticError('nonfinite transfer')
        return out.reshape(-1,len(MODES),len(KEYS))


def stations(k,A):
    """At native fractions 1/4, 1/2, 3/4 interpolate in the original packed data."""
    v = k[:,None]+np.array([0,1,1])
    u = np.array([.5,0.,.5])
    def interp(key):
        return (1.-u)*A[key][v]+u*A[key][v+1]
    radius = interp('rw')
    index = interp('ctlOffset')[:,:2]
    def control(key):
        return np.interp(index,np.arange(len(A[key])),A[key])
    stage = interp('rz')[:,:2]+control('ctlRise')
    area = control('ctlArea')
    if (area<=0.).any():
        raise ArithmeticError('nonpositive supplied control area')
    return radius,np.stack([stage,area],axis=2)


def summarize(v,q,donor,mode):
    data = dict(zip(KEYS,v.T))
    valid = data['area']>0.
    over = (data['stage']>data['crest']+1.e-9)&valid
    below = (data['stage']<=data['bed'])&valid
    upstream = valid&~over&~below
    full = valid&(data['all_capacity']<q)
    axial = valid&(data['axis_capacity']<q)
    held = valid&(data['contained_capacity']<q)
    passed = upstream & ~held
    # The cross-geometry case is an incoming total head only. Its area has
    # never been measured on this earlier, uncut surface.
    rate = data['speed']
    excess = data['head']-data['next_crest']
    peaks = np.flatnonzero(valid)
    order = peaks[np.argsort(-rate[peaks],kind='stable')[:1]]
    fails = np.flatnonzero(full)
    order = np.r_[order,fails[np.argsort(-q[fails],kind='stable')[:1]]]
    record = dict(pairs=len(v),valid=valid.sum(),missing=(~valid).sum(),
                  upstream_stage_above_native_crest=over.sum(),upstream_stage_at_or_below_native_bed=below.sum(),
                  all_fail=full.sum(),axis_fail=axial.sum(),contained_target_fail=held.sum(),
                  contained_at_both=passed.sum() if mode!='archive' else None,
                  speed_mps=stats(rate[valid]),area_m2=stats(data['area'][valid]),
                  kinetic_head_m=stats((data['head']-data['stage'])[valid]),
                  head_margin_over_next_crest_m=stats(excess[valid]),
                  earlier_stage_would_allow_no_next_contact=(valid&(data['head']<=data['next_bed'])).sum(),
                  severe=[dict(donor=donor[i],Q=q[i],upstream_fraction=.25*(1+i%2),
                               **{k:arr[i] for k,arr in data.items()}) for i in order])
    if mode=='archive':
        record['contained_at_both']=None
    return record


def run(states,controls,work,seed):
    network = work/f'{seed}-network.json'
    earlier = json.loads(network.read_text())
    solver = Transfer(work)
    o = state(states,seed)
    i,k,A = packed(controls/f'{seed}.bin',o)
    if earlier['pairing']!=o.pair or earlier['state_sha256']!=o.sha256:
        raise ValueError('foreign state')
    radius,archive = stations(k,A)
    q = o.Q[i]/YEAR
    result = dict(seed=seed,network=digest(network),protocol=digest(HERE/'TRANSFER.md'),
                  code={k:digest(HERE/k) for k in ('rays.cpp','energy.cpp','transfer.cpp','transfer.py')},
                  percentiles=[10,50,90,99,100],scenarios={})
    with Terrain(o.xy,o.bed,o.tri,o.rec,o.dry,work) as tin:
        pair = [solver.solve(tin,i,radius,q,archive,p) for p in (False,True)]
        Q = np.repeat(q,2)
        donor = np.repeat(i,2)
        for k,mode in enumerate(MODES):
            a,b = [d[:,k,:] for d in pair]
            both = (a[:,3]>0.)&(b[:,3]>0.)
            row = dict(edge=summarize(a,Q,donor,mode),planes=summarize(b,Q,donor,mode),
                       both_valid=both.sum())
            for j,key in enumerate(KEYS[-3:],8):
                x = a[:,j] < Q
                y = b[:,j] < Q
                row[key] = dict(lost=(both&x&~y).sum(),new=(both&~x&y).sum())
            result['scenarios'][mode] = row
    emit(work/f'{seed}-transfer.json',result)
    print(seed,'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('states',type=Path)
    p.add_argument('controls',type=Path)
    p.add_argument('--work',default=DEFAULT,type=Path)
    args = p.parse_args()
    for seed in SEEDS:
        run(args.states,args.controls,args.work,seed)
