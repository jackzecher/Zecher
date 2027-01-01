"""Matched moving sediment tests. Each state starts from the saved T1 input."""
import sys,json,time
from pathlib import Path
from hashlib import sha256
import numpy as np
from drift8 import advance
from mouth import cases
from bench5 import initial
from trace import LINEAR,DATES
from krylov import GMRES
from isolate import compare
from record import read


def protocols(group):
    if group=='controls':
        yield 1,'dated','moving'
        yield 8,'dated','defer'
        yield 8,'dated','split'
    elif group=='more':
        for n in (32,64):
            yield n,'dated','moving'
    elif group=='both':
        for n in (2,4,8,16):
            for tag in ('dated','fixed'):
                yield n,tag,'moving'
    else:
        raise ValueError(group)


def run(folder,seed,group,dates):
    gm = GMRES(LINEAR)
    rows = read(Path(__file__).parent/'clock','T5'+str(seed))
    for form,M,x,k in cases(folder,seed,dates):
        base = initial(folder,seed,k)
        with np.load(folder/f'display{seed}/state{k}.npz') as f:
            anchor = f['T5']
        previous = {}
        for n,tag,policy in protocols(group):
            tic = time.perf_counter()
            b,s = x['z_repose'].copy(),x['s_repose'].copy()
            w,r,_,_,_ = advance(form,M,x,b,s,base['notch'].copy(),base['wear'].copy(),
                                np.zeros(M.N),base['time'],n,tag,policy,gm)
            r.update(seed=seed,step=k,seconds=time.perf_counter()-tic,
                     sha256=sha256(b.tobytes()).hexdigest(),vs_t5_8=compare(M,b,anchor))
            ref, = [a for a in rows if a['step']==k and a['clock']==tag and
                    a['turns']==n and a['rule']=='water']
            assert r['input_m3']==ref['input_m3']
            assert abs(r['water_in_m3']-ref['water_in_m3'])<=1.e-11*ref['water_in_m3']
            assert r['final']['flow']==ref['final']['flow']
            if policy!='moving' or n==1:
                for key in ('book','rock_m3','wave_m3','export_m3','peak_load_m'):
                    assert r[key]==ref[key],key
                if policy!='split':
                    assert r['final']==ref['final'] and r['stored_m3']==ref['stored_m3']
                    if n==8:
                        assert np.array_equal(b,anchor)
            if tag in previous:
                r['previous'] = compare(M,b,previous[tag])
            if policy=='moving':
                if tag=='fixed':
                    r['vs_dated'] = compare(M,b,previous['dated'])
                previous[tag] = b
            print(json.dumps(r,separators=(',',':'),allow_nan=False),flush=True)


if __name__=='__main__':
    run(Path(sys.argv[1]),int(sys.argv[2]),sys.argv[3],list(map(int,sys.argv[4:])) or DATES)
