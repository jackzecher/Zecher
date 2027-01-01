"""Restrict prominence to a fixed length of substantially emergent terrain."""
import argparse
import numpy as np
from scipy import ndimage as ndi
from scipy.signal import find_peaks

from check import OUT, SEEDS, dump, verified
from terrain import LEVELS, setback


def limited(rows, half):
    """Ascend until encountering a lower elevation, with inclusive distance bound."""
    valid = ndi.minimum_filter1d(rows,2*half+1,axis=1,mode='constant',cval=0)>60
    cuts = np.zeros_like(rows,dtype=float)
    for i,x in enumerate(rows):
        p = find_peaks(-x)[0]
        p = p[valid[i,p]]
        heights = []
        for side in (-1,1):
            relative = x[p[:,None]+side*np.arange(1,half+1)]-x[p,None]
            before = np.logical_and.accumulate(relative>=0,axis=1)
            heights.append(np.where(before,relative,0).max(axis=1))
        cuts[i,p] = np.minimum(*heights)
    return valid,cuts


def sample(key, z):
    high = setback(z.shape,16) & (z>200)
    for span in (720,1440):
        ew,ns = (limited(x,span//60) for x in (z,z.T))
        for level in LEVELS:
            result = dict(field=key,span_m=span,threshold_m=level,total_km=2*.06*high.sum())
            for name, (valid, cuts), eligible in zip(('EW','NS'),(ew,ns),(high,high.T)):
                km = .06*(valid & eligible).sum()
                count = ((cuts>=level) & eligible).sum()
                result[name+'_km'] = km
                result[name+'_cuts'] = count
                result[name+'_per_km'] = count/km if km else None
            km = result['EW_km']+result['NS_km']
            n = result['EW_cuts']+result['NS_cuts']
            yield dict(result,retained_fraction=km/result['total_km'] if high.any() else None,
                       axial_per_km=n/km if km else None)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed',type=int,choices=SEEDS)
    arg = p.parse_args()
    out = OUT/(str(arg.seed) if arg.seed else 'full')
    data = verified([arg.seed] if arg.seed else SEEDS,out)
    dump(out/'length.csv',[r for k,z in data.items() for r in sample(k,z)])
