"""Replay the same freely draining initial condition on finer numerical meshes."""
import argparse
import json
from pathlib import Path
import resource
import numpy as np
from terrain import DEFAULT,HERE,SEEDS,digest,emit
from windows import read
from water import INLET,Water
from inlet import FLOOR,geometry,exits
from interval_review import review

TIMES = [1.,10.,30.,120.,360.]


def initial(w,parent,m,level,record):
    keep = np.repeat(parent.fan>0.,4**level)
    tri = m.x[m.tri[keep]]
    h = m.x[m.center,2]+record['depth']
    if h<=m.x[m.center,2]:
        raise ArithmeticError('no common source')
    g = geometry(w,tri,h)
    first = np.zeros((len(m.tri),8))
    first[:,5] = m.x[m.tri,2].min(1)
    first[keep] = np.column_stack((g[:,0,None]*np.r_[1.,INLET],
                      np.zeros((len(g),2)),g[:,3],g[:,1],h*g[:,0]-g[:,2]))
    V = record['volume']
    tested = np.r_[first[:,:3].sum(0),first[:,7].sum(),g[:,4:].sum(0)]
    wanted = np.r_[V*np.r_[1.,INLET],record['pool_potential'],V*np.array(record['horizontal_shift'])]
    np.testing.assert_allclose(tested,wanted,atol=1.e-10,rtol=1.e-10)
    # Also compare the children of each parent, so cancellation between
    # different incident sectors cannot hide an incorrect footprint.
    original = geometry(w,parent.x[parent.tri[parent.fan>0.]],h)
    child = g.reshape(len(original),4**level,6).sum(1)
    np.testing.assert_allclose(child[:,[0,1,2,4,5]],original[:,[0,1,2,4,5]],rtol=1.e-9,atol=1.e-9)
    return first,tested-wanted


def observe(w,m,init,dt,record):
    off = np.zeros_like(m.fan)
    before = init
    flux = np.zeros((len(m.conn),12))
    q = record['volume']*np.r_[1.,INLET]
    loss = np.zeros(3)
    intervals = []
    first = None
    t = 0.
    for stop in TIMES:
        assert int((stop-t)/dt)%2==0
        r = w.interval(m,before,off,dt,stop-t)
        if first is None and r.metrics[7]>=0.:
            first = t+r.metrics[7]
        a = review(m,before,r)
        closure = a['patch_closed'] and not a['above_floor'].any()
        released = -a['exit_m4']-a['storage_delta_m4']
        flux += r.edge
        loss += a['settled']
        export = flux[m.conn[:,1]<0,:3].sum(0)
        stores = r.state[:,:3].sum(0)
        residue = q-loss-export-stores
        intervals.append(dict(at=stop,closed=closure and (abs(residue)<=.001*q+FLOOR).all(),
             exported=export/q,deposited=loss[1:]/q[1:],retained=stores/q,
             interval_balance=a['residual'],patch_relative=a['ratio'],cell_relative=a['max_cell_ratio'],
             flags=a['flags'],above_floor=a['above_floor'],pressure=a['peak_pressure_ratio'],
             energy_released=released,implicit=a['implicit_loss_m4'],
             gap=a['max_contact_gap_m'],brackets=a['unresolved_width_m3']))
        if "diagnostic" in a:
            intervals[-1]["diagnostic"] = a["diagnostic"]
        before = r.state
        before[:,3:5] = 0.
        t = stop
    final = intervals[-1]
    return dict(first_exit=first,observations=intervals,balance=residue,
                original_export_delta=final['exported']-record['release']['export_fraction'],
                original_deposit_delta=final['deposited']-np.array(record['release']['settled_fraction'])[1:],
                **exits(m,flux,record['volume']))


def run(work,seed):
    w = Water(work)
    source = work/f'{seed}-inlet.json'
    records = json.loads(source.read_text())
    if (digest(work/f'{seed}-network.json')!=records['network'] or
            any(digest(HERE/name)!=mark for name,mark in records['code'].items())):
        raise ValueError('source changed')
    report = dict(seed=seed,source=digest(source),code=digest(HERE/'release.py'),
                  review=digest(HERE/'interval_review.py'),followup=digest(HERE/'INTERVALS.md'),
                  protocol=digest(HERE/'RELEASE.md'),records=[])
    for entry in records['records']:
        if 'release' not in entry:
            continue
        label = entry['label']
        k = entry['division'].bit_length()-1
        parent = read(work,seed,label,60,k)
        limit = max(2,k+1,3 if entry['within_archive'] else 0)
        for s in range(k,limit+1):
            m = read(work,seed,label,60,s)
            start,check = initial(w,parent,m,s-k,entry)
            for dt in (.5,.25):
                print(seed,label,2**k,2**s,dt,flush=True)
                result = observe(w,m,start,dt,entry)
                report['records'].append(dict(label=label,source_division=2**k,division=2**s,dt=dt,
                                              errors=check,**result))
    path = work/f'{seed}-release.json'
    if len(json.dumps(report,default=lambda x:x.tolist(),indent=1))>145000:
        blocks = {}
        for k in range(0,len(report['records']),8):
            part = work/f'{seed}-release-{k//8}.json'
            emit(part,report['records'][k:k+8])
            blocks[part.name] = digest(part)
        report.pop('records')
        report['blocks'] = blocks
    emit(path,report)
    print(seed,'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT)
    args = p.parse_args()
    for seed in SEEDS:
        run(args.work,seed)
