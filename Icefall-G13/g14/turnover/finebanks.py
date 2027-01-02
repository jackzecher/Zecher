"""Repeat the same16 comparisons with accurate sums for subset ratios."""
import sys
from math import fsum
from pathlib import Path
import numpy as np
from seagate import root
import same16
from pulses5 import frozen

previous = same16.trace
NAMES = ['atlas','spread','shared','both']


def precise(a,b,area,xy):
    old = previous(a,b,area,xy)
    x,y = root(a['rec']),root(b['rec'])
    land = (x==old['old'])&(a['sea_mask']==0)
    dry = b['sea_mask']==0
    dist = np.linalg.norm(xy[y]-xy[old['old']],axis=1)
    masks = [~dry,dry&(y==old['heir']),dry&(y==old['largest']),
             dry&(dist<=120.),dry&(dist<=1000.)]
    for key,raw in [('area',area),('source',a['source'])]:
        total = fsum(raw[land])
        values = [fsum(raw[land&which])/total for which in masks]
        if old[key][3]>old[key][4]:
            extra = land&dry&(dist>120.)&(dist<=1000.)
            assert np.all(raw[extra]==0.) and values[3]==values[4]
            print('original subset sums',key,old[key][3:],values[3:])
        np.testing.assert_allclose(old[key],values,atol=1.e-14,rtol=0.)
        old[key] = values
    return old


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    dest = Path(sys.argv[1])
    seed = int(sys.argv[2])
    same16.trace = precise
    item = same16.collect(seed,NAMES,list(map(Path,sys.argv[3:])))
    same16.audit(item,NAMES)
    dest.mkdir(exist_ok=True,parents=True)
    frozen(dest,'fine%d'%seed,item)
