"""T1. Read-only process tracing for the C2+C7 replay. Run once per seed/build."""
import sys
import hashlib
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'upwind'))
import history
import layer_history

STAGES = ('start', 'fluvial13', 'dump', 'lateral', 'chutes', 'slips', 'creep',
          'slides', 'repose', 'coast13', 'mouths13', 'spread_pc')
DATES = (73, 150, 237, 288, 320, 332)
CLASSES = ('sea', 'ice', 'pond', 'shallow', 'diverted', 'same')
ROOT = Path('runs/g14-finite/c7')
BUILD = Path('runs/g14-fabric/build')
REF = Path('runs/g14-portability')
LINEAR = Path('runs/g14-finite/acc.so')


def fresh(np, form, M, bed, H, sea):
    """Priority flood in scratch memory with ice and boundary level held fixed."""
    sea_mask, w, r, length, order = [np.empty(M.N, t) for t in ('u1','f8','i4','f8','i4')]
    count = form.lib.route(M.N, *map(form.v, (M.p,M.nb,M.L,bed,H,M.rim)),
                           form.d(sea), *map(form.v, (sea_mask,w,r,length,order)))
    assert count == M.N
    rank = np.empty_like(order)
    rank[order] = np.arange(M.N)
    assert np.all((rank[r] < rank) | (sea_mask != 0))
    return sea_mask, w, r, length, order


def partition(np, i, j, bed, H, sea_mask, w, r):
    depth = w - bed - H
    return np.select([(sea_mask[i] | sea_mask[j]) != 0, (H[i]>5) | (H[j]>5),
                      (depth[i]>.05) | (depth[j]>.05),
                      (depth[i]>0) | (depth[j]>0), r[i]!=j],
                     [0,1,2,3,4], default=5)


def save_initial(np, island, path):
    """Only numerical state. Rebuild the fixed geology and mesh from the seed."""
    a = {'field_'+k:v for k,v in island.f.items()}
    a.update({'attr_'+k:v for k,v in vars(island).items()
              if isinstance(v,(np.ndarray,int,float))})
    if hasattr(island,'T'):
        a.update({'tensor_'+str(n):v for n,v in enumerate(island.T)})
    np.savez_compressed(path, **a)


def replay(work, seed, draw, steps=332):
    work = Path(work)
    work.mkdir(exist_ok=False, parents=True)
    assert seed in (281115,321492) and draw in (0,1)
    original = history.setup

    def setup(build, ref, d):
        np, form, folder = original(build, ref, d)
        old_advance = form.Island.advance
        archive = ROOT / (('history' if seed==281115 else 'paired') + str(draw))
        reference = np.load(archive/'bed.npy', mmap_mode='r')

        def advance(s, dt):
            step = s.step+1
            assert dt==25000. and s.f['bed'].tobytes()==reference[step-1].tobytes()
            save = step in DATES and draw==0
            if save:
                save_initial(np, s, work/f'pre{step}.npz')
            beds, seds = {}, {}
            def mark(name):
                assert name not in beds
                beds[name] = s.f['bed'].copy()
                seds[name] = s.f['sed'].copy()
            methods = {name:getattr(form.lib,name) for name in STAGES[1:]}
            def hook(name):
                def call(*args):
                    if name=='fluvial13':
                        mark('start')
                    result = methods[name](*args)
                    mark(name)
                    return result
                return call
            for name in methods:
                setattr(form.lib, name, hook(name))
            try:
                result = old_advance(s,dt)
            finally:
                for name,call in methods.items():
                    setattr(form.lib, name, call)
            assert list(beds)==[k for k in STAGES if k!='dump' or 'dump' in beds]
            assert np.array_equal(beds['spread_pc'],s.f['bed'])
            assert s.f['bed'].tobytes()==reference[step].tobytes(), step
            if save:
                np.savez_compressed(work/f'stages{step}.npz', **s.last,
                                    **{'z_'+k:v for k,v in beds.items()},
                                    **{'s_'+k:v for k,v in seds.items()})
            row = diagnose(np,form,s,beds,seds)
            with (work/'trace.jsonl').open('a') as out:
                print(json.dumps(row, allow_nan=False, separators=(',',':')),file=out)
            return result
        form.Island.advance = advance
        return np, form, folder
    history.setup = setup
    try:
        layer_history.run(BUILD,REF,LINEAR,ROOT,work/'history',draw,steps,seed)
    finally:
        history.setup = original


def diagnose(np, form, s, beds, seds):
    M, last = s.mesh, s.last
    r, H, sea, Q = (last[k] for k in ('rec','H','sea','Q'))
    dry = (last['ocean']==0) & (last['mode']==0)
    i = np.flatnonzero(dry & dry[r] & (r!=np.arange(M.N)))
    j, q = r[i], Q[i]
    def pair(mask):
        return [int(mask.sum()), float(q[mask].sum())]
    row = dict(step=s.step, sea=float(sea), links=len(i), flow=float(q.sum()),
               residual=float(s.led[-1][6]), original=float(s.led[-1][20]),
               bed=hashlib.sha256(s.f['bed'].tobytes()).hexdigest(), processes={})
    seen = np.zeros((2,len(q)), bool)
    prev = seen.copy()
    first = np.full(seen.shape,-1,dtype='i2')
    recent = first.copy()
    for index,name in enumerate(STAGES):
        if name not in beds:
            continue
        b = beds[name]
        z = b[i]-b[j]
        fail = np.stack((b[i]<=b[j], b[i]<b[j]-.08))
        join = fail & ~prev
        first[fail & ~seen] = index
        recent[join] = index
        marine,w,rec,_,_ = fresh(np,form,M,b,H,sea)
        if index==0:
            assert np.array_equal(marine,last['ocean'])
            assert np.array_equal(w,last['w']) and np.array_equal(rec,r)
        kind = partition(np,i,j,b,H,marine,w,rec)
        info = dict(bad=[pair(v) for v in fail], enter=[pair(v) for v in join],
                    leave=[pair(v) for v in (prev & ~fail)],
                    first=[pair(v) for v in (fail & ~seen)],
                    fate=[pair(fail[1] & (kind==a)) for a in range(len(CLASSES))],
                    sediment=float((M.area*seds[name]).sum()),
                    deepest=float(max(0.,(-z).max(initial=0.))))
        if fail[1].any():
            t = int(np.argmin(z))
            info['worst'] = [int(i[t]),int(j[t]),float(q[t]),float(b[i[t]]),float(b[j[t]])]
        row['processes'][name] = info
        seen |= fail
        prev = fail
    assert float(q[fail[1]].sum()/max(q.sum(),1.e-9))==row['original']
    for label,idx in [('first_final',first),('last_final',recent)]:
        row[label] = [[pair(fail[t] & (idx[t]==p)) for p in range(len(STAGES))] for t in range(2)]
    row['ever'] = [pair(v) for v in seen]
    return row


if __name__=='__main__':
    replay(Path(sys.argv[1]), *map(int,sys.argv[2:]))
