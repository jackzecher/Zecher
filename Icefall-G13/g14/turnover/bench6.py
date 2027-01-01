"""Run the T6 attack inside exactly the T5 clock and delivery code paths."""
from pathlib import Path
import json,sys
import numpy as np
from bar import Attack
import turns,bench5,history5

DIAG = ('attempts','area_m2','initial_m3','through','partial','stripped_m3',
        'elapsed_m2yr','near_cm','inherited_m2yr','exact_sea')


def arm(so,band):
    hit = Attack(so,band)
    def run(form,M,x,b,s,notch,wear,stock,start,n,clock,rule,attack=None,period=25000.):
        hit.rows.clear()
        # Keep ice in the hydrologic state. A separate final-date stress test
        # may use the bar kernel only on a demonstrably ice-free shore.
        ice = np.flatnonzero(x['H']>0.)
        if len(ice):
            from fringe import Separated
            guarded = Separated(M,ice,hit)
        else:
            guarded = hit
        result = turns.cycle(form,M,x,b,s,notch,wear,stock,start,n,clock,rule,guarded,period)
        info = result[2]
        assert len(hit.rows)==n
        info['bar'] = dict(band_m=band,**dict(zip(DIAG,np.sum(hit.rows,axis=0).tolist())))
        if len(ice):
            assert guarded.calls==n
            info['separate_ice'] = dict(vertices=len(ice),height_m=float(x['H'].max()),
                                        ring=len(guarded.ring),checked=guarded.calls)
        return result
    return run


def treatment(maximum):
    if maximum<0:
        for n in ((64,128) if maximum==-128 else (256,512)):
            yield n,'dated','water'
        return
    for n in (1,2,4,8,16,32):
        if n<=maximum:
            yield n,'dated','water'
            if n>1:
                yield n,'fixed','water'


def sensitivity(maximum):
    for n in (8,32,128):
        if n<=maximum:
            yield n,'dated','water'


def run(work,seed,build,band,levels,dates):
    bench5.protocols = treatment if band==1.1 else sensitivity
    bench5.cycle = arm(build/'bar0.so',band)
    bench5.bench(work,seed,dates,levels)


def history(work,seed,build,band,n,clock,draw,steps):
    history5.cycle = arm(build/f'bar{draw}.so',band)
    history5.run(work,seed,draw,'water',n,clock,steps)


if __name__=='__main__':
    mode = sys.argv[1]
    common = Path(sys.argv[2]),int(sys.argv[3]),Path(sys.argv[4]),float(sys.argv[5])
    if mode=='history':
        history(*common,int(sys.argv[6]),sys.argv[7],int(sys.argv[8]),int(sys.argv[9]))
    elif mode=='bench':
        run(*common,int(sys.argv[6]),list(map(int,sys.argv[7:])))
    else:
        raise ValueError(mode)
