"""T9 thermal control. Keep the original cold signal as the marine level is held."""
from pathlib import Path
import sys
import numpy as np
import bench9,record9
from record import read,lines,SEEDS
from trace import DATES
from pulses5 import frozen
from isolate import compare
from types import SimpleNamespace

base_run = bench9.run
base_protocols = bench9.protocols


def protocols(group):
    if group in ('thermal','thermalheld'):
        yield 8,'fixed','held' if group=='thermalheld' else 'native'
    else:
        yield from base_protocols(group)


def controlled(model,s,n,clock,rain,x):
    world = model.form.world
    cold,level = world.cold,world.sealevel
    times = [s.t+25000.*k/n for k in range(1,n+1)]
    indexed = {t:cold(t) for t in times}
    seen = []
    def changing(t):
        v = max(0.,-level(t)/125.)
        assert v==indexed[t]
        seen.append(t)
        return v
    for t in times:
        assert cold(t)==changing(t)
    seen.clear()
    world.cold = changing
    try:
        row = base_run(model,s,n,clock,rain,x)
    finally:
        world.cold = cold
    assert seen==times and world.sealevel is level
    row.update(temperature='dated',cold_series=list(indexed.values()))
    return row


def trial(folder,seed,group):
    bench9.run = controlled
    bench9.protocols = protocols
    try:
        assert group in ('thermal','thermalheld')
        bench9.trial(folder,seed,group,list(DATES))
    finally:
        bench9.protocols = base_protocols
        bench9.run = base_run


def validate(rows,seed,group,archive):
    seen = set(DATES)
    for row in rows:
        k = row['step']
        seen.remove(k)
        record9.check(row)
        assert row['temperature']=='dated' and row['seed']==seed
        assert (row['turns'],row['clock'],row['rain'])==next(protocols(group))
        level, = [a for a in archive if a['step']==k and a['clock']=='dated']
        assert row['cold_series']==[max(0.,-t['ledger'][1]/125.) for t in level['records']]
        assert row['records'][-1]['ledger'][1]==level['records'][-1]['ledger'][1]
        assert min(row['vs_fixed']['max_m'],row['vs_dated']['max_m'])>=0.
    assert not seen
    print(seed,group,len(rows),'fixed sea, dated cold')


def pack(dest,group,source=None):
    control = 'rain' if group=='thermalheld' else 'middle'
    for seed in SEEDS:
        name = group+str(seed)
        archive = read(dest,control+str(seed))
        if source is not None:
            a = lines(source/f'd9{name}.log')
            with np.load(source/f'display{seed}/mesh.npz') as mesh:
                M = SimpleNamespace(area=mesh['area'])
            for row in a:
                k = row['step']
                fixed, = [x for x in archive if x['clock']=='fixed' and x['step']==k]
                z = record9.direct(source,seed,group,row)
                b = record9.direct(source,seed,control,fixed)
                row['vs_fixed'] = compare(M,z,b)
                dated, = [x for x in archive if x['clock']=='dated' and x['step']==k]
                row['vs_dated'] = compare(M,z,record9.direct(source,seed,control,dated))
            validate(a,seed,group,archive)
            frozen(dest,name,a)
        validate(read(dest,name),seed,group,archive)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    mode,path,group,*more = sys.argv[1:]
    if mode=='run':
        trial(Path(path),int(more[0]),group)
    elif mode=='verify':
        pack(Path(path),group,*map(Path,more))
    else:
        raise ValueError(mode)
