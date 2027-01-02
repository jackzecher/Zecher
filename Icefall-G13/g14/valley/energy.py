"""A conditional specific-energy bound on the uncut native cross sections."""
import argparse
import ctypes as ct
import json
from pathlib import Path
import resource
import numpy as np
from terrain import (DEFAULT,HERE,SEEDS,Terrain,check_array,compile_library,digest,
                     emit,packed,ptr,state,YEAR)
from banks import stats


class Energy:
    def __init__(self, work):
        # Both DSOs use exactly the same Map definition and compiler settings.
        self.lib = compile_library('energy', work/digest(HERE/'rays.cpp')[:16])
        self.lib.ray_error.restype = ct.c_char_p

    def call(self, name, *args):
        if getattr(self.lib,name)(*args) < 0:
            raise ArithmeticError(self.lib.ray_error().decode())

    def strips(self, x,z,h):
        n = len(x)
        a = check_array(x,'f8',(n,))
        b = check_array(z,'f8',(n,))
        r = np.empty(1)
        self.call('strip_test',n,ptr(a),ptr(b),ct.c_double(h),ptr(r))
        return r[0]

    def bound(self,tin,i,f,w,q,planes):
        n,k = w.shape
        i = check_array(i,'i4',(n,))
        f = check_array(f,'f8',(n,))
        w = check_array(w,'f8',(n,k))
        q = check_array(q,'f8',(n,))
        r = np.empty((n,k,9))
        self.call('capacities',tin.p,n,int(planes),ptr(i),ptr(f),ptr(w),ptr(q),k,ptr(r))
        if not np.isfinite(r).all() or (r[:,:,5] < r[:,:,6]).any() or abs(r[:,:,8]).max() > 1.e-7:
            raise ArithmeticError('invalid upper bound')
        return r


def summary(z,q,weights):
    center = z[:,0]
    E = z[:,1:3].min(1)
    rise = E-center
    all_fail = z[:,5] < q
    axis_fail = z[:,6] < q
    partial = (~all_fail) & axis_fail
    def open_count(h):
        open_side = (z[:,1:3] <= center[:,None]+h+1.e-9)&(z[:,3:5] < center[:,None]+h-.05)
        return open_side.any(1).sum()
    return dict(stations=len(z), Q_all_insufficient=all_fail.sum(),
                Q_axis_insufficient=axis_fail.sum(), Q_requires_disconnected_strips=partial.sum(),
                Q_all_weighted_shortfall=weights[all_fail].sum()/weights.sum(),
                Q_axis_weighted_shortfall=weights[axis_fail].sum()/weights.sum(),
                no_crest_over_1nm=(rise<=1.e-9).sum(), no_crest_over_1mm=(rise<=.001).sum(),
                accessible_deficit_exact_bed=open_count(0.),accessible_deficit_plus_1mm=open_count(.001),
                conditional_capacity_ratio_all=stats(z[:,5]/q),
                conditional_capacity_ratio_axis=stats(z[:,6]/q),
                rise_to_crest_m=stats(rise), all_strip_head_minus_crest_m=stats(z[:,7]-E),
                worst_inverse_relative_error=abs(z[:,8]).max())


def changes(a,b,q):
    def pair(x,y):
        return dict(lost=(x & ~y).sum(),new=(~x & y).sum())
    return dict(all=pair(a[:,5]<q,b[:,5]<q),axis=pair(a[:,6]<q,b[:,6]<q))


def controls(o,donors,t,w,q,before,after):
    old = before[:,0,:]
    new = after[:,0,:]
    def case(j):
        info = dict(donor=donors[j],fraction=t[j],radius_m=w[j,0],Q_m3s=q[j],
                    donor_xy=o.xy[donors[j]]-o.origin)
        for label,val in [('edge',old[j]),('planes',new[j])]:
            info[label] = dict(crest_rise_m=min(val[1],val[2])-val[0],
                               all_max=val[5],axis_max=val[6],head_excess_m=val[7]-min(val[1],val[2]))
        return info
    ranks = {}
    for label,val in [('edge',old),('planes',new)]:
        for mode,key in [('excess',val[:,7]-val[:,1:3].min(1)),('rate',q)]:
            use = np.flatnonzero(val[:,5]<q)
            ranks[label+'_'+mode] = [case(i) for i in use[np.argsort(-key[use],kind='stable')[:3]]]
    regressions = np.flatnonzero((old[:,6] >= q)&(new[:,6]<q))
    ranks['new_axis_failures'] = [case(i) for i in regressions[np.argsort(-q[regressions],kind='stable')[:3]]]
    return ranks


def run(states,controls_root,work,seed):
    solver = Energy(work)
    o = state(states,seed)
    native,idx,table = packed(controls_root/f'{seed}.bin',o)
    network = work/f'{seed}-network.json'
    baseline = json.loads(network.read_text())
    if baseline['state_sha256'] != o.sha256 or baseline['pairing'] != o.pair:
        raise ValueError('source mismatch')
    with Terrain(o.xy,o.bed,o.tri,o.rec,o.dry,work) as tin:
        walked = tin.walk()
        donor = np.repeat(native,3)
        t = np.tile([.25,.5,.75],len(native))
        k = np.repeat(idx,3)+(t>=.5)
        u = t*2.-(t>=.5).astype(float)
        width = (1.-u)*table['rw'][k]+u*table['rw'][k+1]
        radii = np.ones((len(t),4))*[1.,1.,5.,20.]
        radii[:,0] = width
        q = o.Q[donor]/YEAR
        paired = [solver.bound(tin,donor,t,radii,q,alt) for alt in (False,True)]
        before,after = paired
        data = dict(seed=seed,network=digest(network),protocol=digest(HERE/'ENERGY.md'),
                    code={k:digest(HERE/k) for k in ('rays.cpp','energy.cpp','energy.py')},
                    percentiles=[10,50,90,99,100],paired={},recomputed={},
                    severe=controls(o,donor,t,radii,q,before,after))
        for j,name in enumerate(['event_half_width','1m','5m','20m']):
            a,b = before[:,j],after[:,j]
            data['paired'][name] = dict(edge=summary(a,q,q),planes=summary(b,q,q),changes=changes(a,b,q))
        for alt,name in [(False,'edge'),(True,'planes')]:
            point = tin.profiles(donor,t,radii,alt)
            vals = paired[int(alt)]
            np.testing.assert_allclose(point.high,vals[:,:,1:3],atol=1.e-7,rtol=0.)
            np.testing.assert_allclose(point.end,vals[:,:,3:5],atol=1.e-7,rtol=0.)
            j = walked.to if alt else o.rec
            graph = tin.route(o.ord,o.ocean,o.local,j)
            valid = (~o.ocean)&(o.mode==0)&(~o.ocean[j])&(o.mode[j]==0)
            i = np.flatnonzero(valid&(graph.flow[:,0]>=.008*YEAR))
            f = np.tile([.25,.5,.75],len(i))
            src = np.repeat(i,3)
            Q = graph.flow[src,0]/YEAR
            dist = walked.length[src] if alt else np.linalg.norm(o.xy[src]-o.xy[j[src]],axis=1)
            r = np.broadcast_to([1.,5.,20.],(len(f),3))
            value = solver.bound(tin,src,f,r,Q,alt)
            data['recomputed'][name] = {k:summary(value[:,idx],Q,Q*dist)
                                         for idx,k in enumerate(['1m','5m','20m'])}
        emit(work/f'{seed}-capacity.json',data)
    print(seed, 'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('states',type=Path)
    p.add_argument('controls',type=Path)
    p.add_argument('--work',type=Path,default=DEFAULT)
    a = p.parse_args()
    for s in SEEDS:
        run(a.states,a.controls,a.work,s)
