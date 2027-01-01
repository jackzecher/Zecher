"""Deliver a measured pulse and close the post-shutoff account on every patch."""
import argparse
import json
import math
from pathlib import Path
import time
import numpy as np
from terrain import SEEDS, HERE, DEFAULT, emit, digest
from windows import read
from water import Water, audit


def distance(x, route):
    p = route[:-1]
    v = np.diff(route,axis=0)
    keep = (v*v).sum(1) > 0.
    p,v = p[keep],v[keep]
    rel = x[:,None,:]-p[None,:,:]
    projection = np.einsum('ijk,jk->ij',rel,v)/(v*v).sum(1)
    # Distance to a finite segment, including the endpoints.
    point = np.minimum(1.,np.maximum(0.,projection))
    return np.linalg.norm(rel-v[None,:,:]*point[:,:,None],axis=2).min(1)


def observer(m, initial, wet, dry):
    a,b = audit(m,initial,wet),audit(m,wet.state,dry)
    conn = m.conn
    x = m.x[:,:2]
    mask = conn[:,1] < 0
    edges = x[conn[mask,2:]]
    terminals = wet.edge[mask]+dry.edge[mask]
    total = terminals[:,:3].sum(0)
    flow = terminals[:,0] > 0.
    center = edges.mean(1)
    half = np.linalg.norm(edges[:,0]-edges[:,1],axis=1)/2.
    contact = np.zeros(len(edges),bool)
    for segment in m.limit_edges:
        contact |= distance(center,segment) < 1.e-8
    source = m.x[m.center]
    supplied = a['inlet']
    if (supplied <= 0.).any():
        raise ValueError('positive pulse required')
    # Bound the share certainly outside and possibly outside the original
    # nominal strip by enclosing the entire face or triangle in a disk.
    lo,hi = m.reach_widths.min(), m.reach_widths.max()

    def beyond(points, radius, weights):
        dist = distance(points,m.old)
        lower = weights[dist-radius > hi].sum(0)
        upper = weights[dist+radius > lo].sum(0)
        return np.array([lower,upper])
    outside = beyond(center,half,terminals[:,:3])
    loc = x[m.tri]
    ctr = loc.mean(1)
    rad = np.linalg.norm(loc-ctr[:,None,:],axis=2).max(1)
    deposited = dry.state[:,3:5]
    outside_bed = beyond(ctr,rad,deposited)
    eta = wet.state[:,5]
    dry_inlet = (eta < source[2]) & (m.fan > 0.)
    first = wet.metrics[7] if wet.metrics[7] >= 0. else (
        dry.metrics[7]+wet.duration if dry.metrics[7] >= 0. else None)
    result = dict(pulse=a, recovery=b, inputs=supplied, exits=total, exit_share=total/supplied,
                  exterior_to_storage_or_ice_or_sea=terminals[contact,:3].sum(0),
                  outside_exit_share=outside/supplied, outside_deposit_share=outside_bed/supplied[1:],
                  final_settled_m3=deposited.sum(0), first_export_s=first,
                  source_energy_difference_m=a['input_m4']/supplied[0]-source[2],
                  source_peak_excess_m=wet.metrics[6]-source[2],
                  source_displacement_m=wet.external[:,1:].sum(0)/supplied[0],
                  inlet_fraction_with_dry_origin=m.fan[dry_inlet].sum(),
                  bulk_motion_m4=a['input_m4']-a['exit_m4']-b['exit_m4']-dry.state[:,7].sum(),
                  wet_area_m2=a['wet_area_m2'], footprint_m2=m.area.sum(), cells=len(m.tri),
                  max_boundary_m=2.*half.max(), donor=source,
                  original_exit=m.old[-1] if m.old_ok else None, ray_exit=m.ray[-1] if m.ray_ok else None)
    for name,point in [('edge',result['original_exit']),('planes',result['ray_exit'])]:
        # For each face Jensen gives a lower bound using its exact outgoing
        # first moment. The most distant endpoint gives an upper bound.
        if point is None or not flow.any():
            result[name+'_error_m'] = None
            continue
        q = terminals[flow,0]
        mean = terminals[flow,6:8]/q[:,None]
        near = np.linalg.norm(mean-point,axis=1)
        far = np.linalg.norm(edges[flow]-point,axis=2).max(1)
        if (near > far+1.e-6).any():
            raise ArithmeticError('exit centroid beyond edge')
        result[name+'_error_m'] = np.r_[q @ near,q @ far]/total[0]
    return result


def trial(w,m,dt,n=.043,multiplier=1.,reverse=False):
    start = np.zeros((len(m.tri),8))
    source = m.q*m.fan*multiplier
    wet = w.interval(m,start,source,dt,120.,n,reverse)
    dry = w.interval(m,wet.state,np.zeros_like(source),dt,240.,n,reverse)
    result = observer(m,start,wet,dry)
    return result,wet,dry


def scenarios():
    for radius in (60,120):
        for sub in range(3):
            for dt in (1.,.5):
                yield radius,sub,dt,'ref',{}
    yield 60,2,.5,'free',dict(n=0.)
    yield 60,2,.5,'surge',dict(multiplier=4.)
    yield 60,2,.5,'reverse',dict(reverse=True)


def run(work,seed,only=None):
    w = Water(work)
    t = time.monotonic()
    path = work/f'{seed}-network.json'
    sites = json.loads(path.read_text())['sample']['sites']
    code = {k:digest(HERE/k) for k in ('terrain.py','pulses.py','water.py','storage.cpp','windows.py')}
    for site in sites:
        label = site['label']
        if only and label != only:
            continue
        for radius,sub,dt,case,parameters in scenarios():
            folder = work/'pulses'/str(seed)/label
            name = folder/f'{radius}-{sub}-{dt:.1f}-{case}.json'
            origin = work/f'{seed}-{label}-{radius}.npz'
            signature = dict(code=code, input=digest(origin), network=digest(path))
            if name.exists():
                previous = json.loads(name.read_text())
                if previous['signature'] != signature:
                    raise ValueError('inputs changed, start a separate output set')
                continue
            m = read(work,seed,label,radius,sub)
            print(seed,label,radius,sub,dt,case,'elapsed',round(time.monotonic()-t,1),flush=True)
            result,wet,dry = trial(w,m,dt,**parameters)
            emit(name,dict(signature=signature, site=site, seed=seed, radius=radius, sub=sub,
                           dt=dt,case=case, result=result))
            if sub == 2 and dt == .5 and case == 'ref':
                np.savez_compressed(name.with_suffix('.npz'), wet=wet.state, dry=dry.state,
                                    wet_edge=wet.edge, dry_edge=dry.edge, signature=digest(name))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',default=DEFAULT,type=Path)
    p.add_argument('--seed',type=int,choices=SEEDS)
    p.add_argument('--site')
    a = p.parse_args()
    for seed in ((a.seed,) if a.seed else SEEDS):
        run(a.work,seed,a.site)
