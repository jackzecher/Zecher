"""Run the independent disagreement sample, retaining duplicate selections."""
import argparse
import json
from pathlib import Path
import resource
import numpy as np
from banks import stats
from terrain import DEFAULT,HERE,SEEDS,Terrain,state,packed,emit,digest,YEAR
from windows import build,read
from pulses import trial
from water import Water
from report import row
from continuation import run as downstream


def differences(o,tin,donors):
    w = tin.walk()
    ref = tin.route(o.ord,o.ocean,o.local,o.rec)
    alt = tin.route(o.ord,o.ocean,o.local,w.to)
    np.testing.assert_array_equal(o.Q,ref.flow[:,0])
    ring = o.dry.copy()
    ring[o.tri[~o.dry[o.tri].all(1)].ravel()] = False
    eligible = ring[donors] & o.dry[o.rec[donors]]
    changed = ref.owner[donors]!=alt.owner[donors]
    i = np.sort(donors[eligible & changed])
    report = dict(eligible=eligible.sum(),all_changes=changed.sum(),changed=len(i),sites=[],
                  percentiles=[10,50,90,99,100])
    if not len(i):
        return report
    j = o.rec[i]
    q = ref.flow[i,0]/YEAR
    a = alt.flow[i,0]/YEAR
    distance = np.linalg.norm(o.xy[ref.owner[i]]-o.xy[alt.owner[i]],axis=1)
    label = ('oldQ','sharedQ','separation')
    pick = np.array([q.argmax(),np.minimum(q,a).argmax(),distance.argmax()])
    chosen = i[pick]
    sections = tin.profiles(chosen,np.full(3,.5),np.ones((3,1)),False)
    grade = -sections.grade[:,0].min(1)
    length = np.linalg.norm(o.xy[i]-o.xy[j],axis=1)
    report.update(mouth_distance_m=stats(distance), Q_m3s=stats(q),
                  rerouted_Q_m3s=stats(a), new_over_old_flow=stats(a/q),
                  still_mapped=(a>=.008).sum(), distance_over_250m=(distance>250.).sum(),
                  old_receivers=len(np.unique(ref.owner[i])),new_receivers=len(np.unique(alt.owner[i])))
    for k,l in enumerate(pick):
        report['sites'].append(dict(label=label[k],donor=i[l],receiver=j[l],q=q[l],
            xyz=np.r_[o.xy[i[l]]-o.origin,o.bed[i[l]]],
            grade=(o.bed[i[l]]-o.bed[j[l]])/length[l],cross_grade=grade[k],ray_q=a[l],
            old_mouth=ref.owner[i[l]],new_mouth=alt.owner[i[l]],separation_m=distance[l]))
    return report


def sample(states,controls,seed,work):
    o = state(states,seed)
    donors,_,_ = packed(controls/f'{seed}.bin',o)
    main = work/f'{seed}-network.json'
    data = json.loads(main.read_text())
    if o.sha256!=data['state_sha256'] or o.pair!=data['pairing']:
        raise ValueError('unpaired upstream archive')
    with Terrain(o.xy,o.bed,o.tri,o.rec,o.dry,work) as tin:
        choices = differences(o,tin,donors)
    return dict(seed=seed,state_sha256=o.sha256,pairing=o.pair,sample=choices,network=digest(main),
                code=digest(Path(__file__)),protocol=digest(HERE/'DIVERSION.md'))


def run(states,controls,seed,work):
    root = work/'diversion'
    data = sample(states,controls,seed,work)
    network = root/f'{seed}-network.json'
    emit(network,data)
    if not data['sample']['sites']:
        emit(work/f'{seed}-diversion.json',data)
        return
    print(seed,'changes',data['sample']['changed'],flush=True)
    build(states,controls,seed,root)
    w = Water(work)
    models = {k:digest(HERE/k) for k in ('terrain.py','rays.cpp','water.py','storage.cpp',
                                      'windows.py','pulses.py','report.py','continuation.py')}
    trials = []
    for site in data['sample']['sites']:
        for radius in (60,120):
            label = site['label']
            m = read(root,seed,label,radius,2)
            result,wet,dry = trial(w,m,.5)
            path = root/'pulses'/str(seed)/label/f'{radius}-2-0.5-ref.json'
            item = dict(site=site,seed=seed,radius=radius,sub=2,dt=.5,case='ref',result=result,
                        signature=dict(code=models,input=digest(root/f'{seed}-{label}-{radius}.npz'),
                                       network=digest(network)))
            emit(path,item)
            np.savez_compressed(path.with_suffix('.npz'),wet=wet.state,dry=dry.state,
                                wet_edge=wet.edge,dry_edge=dry.edge,signature=digest(path))
            trials.append(row(json.loads(path.read_text())))
    downstream(states,root,seed)
    nested = json.loads((root/f'{seed}-nested.json').read_text())
    for a,b in zip(data['sample']['sites'],nested['records']):
        if (a['old_mouth'],a['new_mouth'])!=(b['original'],b['trajectory']):
            raise ArithmeticError('ownership mismatch')
    data.update(physics=models,pulses=trials,nested=nested['records'])
    emit(work/f'{seed}-diversion.json',data)
    print(seed,'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('states',type=Path)
    p.add_argument('controls',type=Path)
    p.add_argument('--work',type=Path,default=DEFAULT)
    args = p.parse_args()
    for seed in SEEDS:
        run(args.states,args.controls,seed,args.work)
