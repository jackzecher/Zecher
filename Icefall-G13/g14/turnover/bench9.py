"""Matched complete substeps. The original T1 edge score never gets replaced."""
import sys,json,time
from pathlib import Path
from hashlib import sha256
from types import SimpleNamespace
import numpy as np
from trace import history,BUILD,REF,DATES,fresh
from restart import restore
from chronology import Chronology
from drift8 import Grade
from isolate import compare
from wetbed import summary
from record import read


def protocols(group):
    if group=='anchor':
        yield 1,'dated','native'
    elif group in ('early','middle','late','fine'):
        for n in {'early':(2,4),'middle':(8,),'late':(16,),'fine':(32,64)}[group]:
            for clock in (('dated',) if group=='fine' else ('dated','fixed')):
                yield n,clock,'native'
    elif group=='rain':
        for clock in ('dated','fixed'):
            yield 8,clock,'held'
    else:
        raise ValueError(group)


def run(model,s,n,clock,rain,x):
    M = s.mesh
    op = model.form
    ref = Grade(x)
    touched = np.zeros(M.N,bool)
    persisted = np.ones(len(ref.i),bool)
    w = np.zeros(M.N)
    records = []
    start = s.t
    level = op.world.sealevel
    sea = level(s.t+25000.)
    assert sea==x['sea']
    climate = s.cl
    try:
        if clock=='fixed':
            op.world.sealevel = lambda t:sea
        for turn in range(n):
            w,r = model.step(s,n,ref,w)
            if turn==0:
                first = Grade(s.last)
                held = s.rainN.copy()
                if rain=='held':
                    start_rain = s.R.copy()
                    s.cl = SimpleNamespace(rain=lambda b:start_rain.copy())
            if rain=='held':
                np.testing.assert_array_equal(s.rainN,held)
            r['rain_change'] = float(abs(s.rainN-held).max())
            i,j = ref.i,ref.j
            last = s.last
            touched |= last['ocean']!=0
            m = fresh(np,op,M,s.f['bed'],last['H'],last['sea'])[0]
            touched |= m!=0
            land = (last['ocean']==0)&(last['mode']==0)
            persisted &= (last['rec'][i]==j)&land[i]&land[j]
            records.append(r)
    finally:
        op.world.sealevel = level
        s.cl = climate
    assert s.t==start+25000. and s.last['sea']==sea
    bed = s.f['bed']
    bad = ref.flag(bed)
    wet = touched[i]|touched[j]
    final = summary(np,op,M,dict(x,H=s.last['H']),bed)
    assert final['bad']==ref.count(bad)==records[-1]['spread']['after']
    return dict(turns=n,clock=clock,rain=rain,records=records,final=final,
                sha256=sha256(bed.tobytes()).hexdigest(),max_m=float(bed.max()),
                original_first=first.count(first.flag(bed)),first_flow=first.flow,
                visited=ref.count(wet),visited_bad=ref.count(wet&bad),
                persisted=ref.count(persisted),persisted_bad=ref.count(persisted&bad))


def trial(folder,seed,group,dates):
    root = folder/f't{seed}_0'
    dest = folder/f'sync_{seed}_{group}_{dates[0]}'
    dest.mkdir(exist_ok=False)
    np,form,_ = history.setup(BUILD,REF,0)
    model = Chronology(form)
    master = form.Island(seed,dest,log=False)
    master.pitch = 120.
    master.start(120.,-1.1e7)
    archive = read(Path(__file__).parent/'clock',f'T5{seed}')
    for k in dates:
        with np.load(root/f'stages{k}.npz') as source:
            x = {key:source[key] for key in ('mode','ocean','rec','Q','H','sea')}
            x['sea'] = float(x['sea'])
        previous = {}
        for n,clock,rain in protocols(group):
            tic = time.perf_counter()
            s = restore(np,master,root/f'pre{k}.npz')
            row = run(model,s,n,clock,rain,x)
            bed = s.f['bed']
            row.update(seed=seed,step=k,seconds=time.perf_counter()-tic)
            ref, = [r for r in archive if r['step']==k and r['turns']==1 and r['clock']=='dated']
            assert row['final']['flow']==ref['final']['flow']
            if n==1:
                entry, = row['records']
                assert entry['book']==ref['book'] and entry['marine']['rock_m3']==ref['rock_m3']
                assert row['final']==ref['final']
                t, = [r for r in map(json.loads,(folder/f'd8controls{seed}.log').read_text().splitlines())
                      if r['step']==k and r['turns']==1]
                assert t['sha256']==row['sha256']
            if clock in previous:
                row['previous'] = compare(s.mesh,bed,previous[clock])
            # Temperature-only trials compare to archived dated and fixed
            # controls during packing, without repeating the dated advance.
            if clock=='fixed' and group not in ('thermal','thermalheld'):
                row['vs_dated'] = compare(s.mesh,bed,previous['dated'])
            previous[clock] = bed
            with (dest/f'{k}_{n}_{clock}.npz').open('xb') as file:
                np.savez_compressed(file,bed=bed,sed=s.f['sed'],H=s.last['H'])
            print(json.dumps(row,allow_nan=False,separators=(',',':')),flush=True)


if __name__=='__main__':
    trial(Path(sys.argv[1]),int(sys.argv[2]),sys.argv[3],list(map(int,sys.argv[4:])) or list(DATES))
