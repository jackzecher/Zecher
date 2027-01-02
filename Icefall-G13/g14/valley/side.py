"""Determine whether the sides still exposed require a constrained route."""
import argparse
import ctypes as ct
import json
from pathlib import Path
import resource
import numpy as np
from terrain import (HERE,DEFAULT,SEEDS,YEAR,Terrain,check_array,compile_library,digest,
                     emit,packed,ptr,state)

TYPES = ('retained','original_edge','fold','exposed_limit','vertex','flat')
LOCAL = TYPES+('face',)
MASK = {1:'ocean',2:'pond',4:'ice',8:'river_storage'}


def inventory(o):
    tags = np.select([o.ocean,o.mode==2,o.mode==1,o.w>o.bed],[1,2,4,8],default=0).astype('i4')
    np.testing.assert_array_equal(tags==0,o.dry)
    complete = o.dry.copy()
    complete[o.tri[~o.dry[o.tri].all(1)].ravel()] = False
    return tags,complete


def sides(lib,tin,route,src,fraction,width,p,mask):
    bank = np.argmin(p.end[:,0],axis=1)
    ia = check_array(src,'i4',src.shape)
    ib = check_array(bank,'i4',bank.shape)
    r = check_array(width,'f8',width.shape)
    ledger = np.zeros((len(bank),7))
    if lib.along_side(tin.p,len(bank),route,ptr(ia),ptr(fraction),ptr(r),
                      ptr(ib),ptr(mask),ptr(ledger))<0:
        raise ArithmeticError(lib.ray_error().decode())
    end,facet,kind,any_tag,first,covered,count = ledger.T
    np.testing.assert_allclose(end,p.end[:,0].min(1),atol=1.e-9,rtol=0.)
    np.testing.assert_array_equal(facet,p.pos[:,3])
    if (first<0.).any() or (covered>width+1.e-8).any():
        raise ArithmeticError('invalid transverse length')
    j = np.arange(len(bank))
    return dict(side=bank,kind=kind.astype(int),local=np.where(facet,len(TYPES),kind).astype(int),
                tags=any_tag.astype(int),first=first.astype(int),covered=covered,
                grade=p.grade[j,0,bank],breaks=p.breaks[j,0,bank],
                crest=p.high[j,0,bank],end=end,center=p.pos[:,2])


def run(states,controls,work,seed):
    o = state(states,seed)
    donor,k,A = packed(controls/f'{seed}.bin',o)
    network = work/f'{seed}-network.json'
    earlier = json.loads(network.read_text())
    if earlier['pairing']!=o.pair or earlier['state_sha256']!=o.sha256:
        raise ValueError('foreign archive')
    result = dict(seed=seed,network=digest(network),protocol=digest(HERE/'SIDE.md'),
                  code={k:digest(HERE/k) for k in ('rays.cpp','side.cpp','side.py')},groups={})
    folder = work/digest(HERE/'rays.cpp')[:10]
    lib = compile_library('side',folder)
    lib.ray_error.restype = ct.c_char_p
    tags,ring = inventory(o)
    src = np.repeat(donor,3)
    frac = np.tile([.25,.5,.75],len(donor))
    knot = np.repeat(k,3)+(frac>=.5)
    u = 2*frac-(frac>=.5).astype(float)
    def interp(key):
        return (1.-u)*A[key][knot]+u*A[key][knot+1]
    nominal = interp('rw')
    with Terrain(o.xy,o.bed,o.tri,o.rec,o.dry,work) as tin:
        for label,width in [('event_half_width',nominal),('5m',np.full_like(nominal,5.))]:
            pos = [tin.profiles(src,frac,width[:,None],j) for j in (0,1)]
            infos = [sides(lib,tin,j,src,frac,width,p,tags) for j,p in enumerate(pos)]
            for stage in ['original','raised10cm']:
                if stage=='raised10cm' and label=='5m':
                    continue
                level = interp('rz')-pos[0].pos[:,2] if stage=='original' else np.full_like(width,.10)
                old,new = [(e['center']+level-e['end'])>.05 for e in infos]
                expected = earlier['banks'][stage][label]
                if (old.sum(),new.sum(),(~old&new).sum())!=(
                        expected['edge']['exposed'],expected['planes']['exposed'],expected['new']):
                    raise ArithmeticError('station replication')
                key = stage+'_'+label
                groups = result['groups'][key] = {}
                for name,m,j in [('original',old,0),('continuing',old&new,1),('new',~old&new,1)]:
                    e = infos[j]
                    initial = level-width*e['grade']>.05
                    gap = e['center']+level-e['end']
                    complete = ring[src]
                    restricted = np.isin(e['kind'],[0,3,5]) if j else ~o.dry[src]|~o.dry[o.rec[src]]
                    native = complete&~restricted&(e['tags']==0)
                    behind = e['crest']>e['center']+level+1.e-9
                    def tally(values,names):
                        return {name:(m&(values==k)).sum() for k,name in enumerate(names)}
                    def count(a):
                        return (a&m).sum()
                    def cases(test,sort):
                        select = np.flatnonzero(m&test)
                        chosen = select[np.argsort(-sort[select],kind='stable')[:1]]
                        return [dict(donor=src[l],fraction=frac[l],Q=o.Q[src[l]]/YEAR,
                                     width_m=2.*width[l],signed_gap_m=gap[l],grade=e['grade'][l],
                                     route=TYPES[e['kind'][l]] if j else 'original',
                                     station=LOCAL[e['local'][l]] if j else 'original',
                                     side=['right','left'][e['side'][l]],breaks=e['breaks'][l],
                                     adjacent=[v for k,v in MASK.items() if e['tags'][l]&k],
                                     complete_fan=complete[l],
                                     ineligible_length_m=e['covered'][l],
                                     crest_minus_stage_m=e['crest'][l]-e['center'][l]-level[l]) for l in chosen]
                    groups[name] = dict(total=m.sum(),terminal=tally(e['kind'],TYPES) if j else None,
                             geometry=tally(e['local'],LOCAL) if j else None,
                             predicted_first_face=count(initial),no_further_edge=count(e['breaks']==0),
                             first_touches_storage=count(e['first']!=0),any_storage=count(e['tags']!=0),
                             adjacent={v:count((e['tags']&k)>0) for k,v in MASK.items()},
                             restricted=count(restricted),incomplete_fan=count(~complete),
                             dry_unconstrained=count(native),dry_predicted=count(native&initial),
                             dry_behind_crest=count(native&behind),behind_crest=count(behind),
                             highest_gap=cases(m,gap),highest_rate=cases(m,o.Q[src]),
                             highest_dry_gap=cases(native,gap))
    emit(work/f'{seed}-side.json',result)
    print(seed,'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('states',type=Path)
    p.add_argument('controls',type=Path)
    p.add_argument('--work',default=DEFAULT,type=Path)
    args = p.parse_args()
    for seed in SEEDS:
        run(args.states,args.controls,args.work,seed)
