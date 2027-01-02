"""Exploratory comparison of angular and quadratic patches. Read FOLLOWUP.md."""
import argparse
from types import SimpleNamespace
import resource
import time

import numpy as np
from scipy import ndimage as ndi

from check import OUT, SEEDS, MOUNTAINS, dump, verified
from terrain import setback, strata


def design(n):
    """Circular patch at 60 m, unit-radius coordinates, north up."""
    y, x = np.mgrid[-n:n+1, -n:n+1]
    disk = x*x + y*y <= n*n
    odd = ((x+y) % 2 != 0)[disk]
    xx, yy = x[disk]/n, -y[disk]/n
    xy = np.column_stack((xx,yy))
    normals = np.column_stack((np.cos(np.arange(16)*np.pi/16), np.sin(np.arange(16)*np.pi/16)))
    hinge = np.abs(xy @ normals.T)
    quad = np.column_stack((np.ones_like(xx), xx, yy, xx*xx, xx*yy, yy*yy))
    return disk, odd, normals, hinge, quad


def fit(patches, geometry):
    """Estimate slopes on paired training sets and score only the complementary cells."""
    disk, odd, normals, hinge, quad = geometry
    radius = 60*(len(disk)//2)
    stats = []
    for train in (odd, ~odd):
        # Centered |n·r| is orthogonal to 1,x,y by inversion symmetry of each half.
        h = hinge[train]
        h_mean = h.mean(axis=0)
        h0 = h-h_mean
        scale = np.linalg.norm(h0,axis=0)
        z = patches[:,train]
        plane = z @ np.linalg.pinv(quad[train,:3]).T
        q = z @ np.linalg.pinv(quad[train]).T
        change = z @ (h0/scale)
        j = np.argmax(abs(change),axis=1)
        d = change[np.arange(len(j)),j]/scale[j]
        smaller = (abs(d)-abs((plane[:,1:]*normals[j]).sum(axis=1)))/radius
        pred = (plane @ quad[~train,:3].T + d[:,None]*(hinge[~train][:,j].T-h_mean[j,None]))
        observed = patches[:,~train]
        e_h = np.square(pred-observed).sum(axis=1)
        e_q = np.square(q @ quad[~train].T-observed).sum(axis=1)
        stats.append((j,d,smaller,e_h,e_q))
    j, d, slope, e_h, e_q = np.array(stats).transpose(1,0,2)
    diff = abs(j[0]-j[1])
    coherent = ((np.minimum(diff,16-diff) <= 2) & (d[0]*d[1]>0)
                & (slope.min(axis=0) >= np.tan(np.radians(20))))
    sign = np.sign(d[0])*coherent
    return np.column_stack((sign, np.mean(abs(d),axis=0), np.sqrt(e_h.sum(axis=0)/disk.sum()),
                            np.sqrt(e_q.sum(axis=0)/disk.sum()), j[0], j[1]))


def inspect(z, radius, batch=1024):
    n = radius//60
    geometry = design(n)
    disk = geometry[0]
    valid = (setback(z.shape, 16) & (z>200) &
             (ndi.minimum_filter(z,footprint=disk)>60))
    row, col = np.nonzero(valid)
    windows = np.lib.stride_tricks.sliding_window_view(z, disk.shape)
    result = np.empty((len(row),6))
    for i in range(0,len(row),batch):
        sub = slice(i,i+batch)
        patches = windows[row[sub]-n,col[sub]-n][:,disk]
        result[sub] = fit(patches, geometry)
    return SimpleNamespace(z=z, high=valid, result=result)


def mask(g, sign, fraction=.1):
    s, d, hinge, smooth = g.result[:,:4].T
    return (s == sign) & (hinge <= .8*smooth) & (hinge <= fraction*d)


def summarize(key, g, radius, sigma, sites):
    n = len(g.result)
    rows, cols = np.nonzero(g.high)
    for pct in ((10,) if sigma else (5,10,20)):
        row = dict(field=key,radius_m=radius,blur_m=sigma,error_pct=pct,cells=n)
        for sign, label in [(-1,'ridge'),(1,'trough')]:
            qualified = mask(g, sign, pct/100.)
            k = int(qualified.sum())
            row[label+'_cells'] = k
            row[label+'_per1000'] = 1000*k/n if n else None
            if not sigma and pct == 10 and k:
                # Extreme low-error witness for replay, not an additional grade.
                idx = np.flatnonzero(qualified)
                d, h = g.result[idx,1:3].T
                j = idx[np.argmin(h/d)]
                _, d, h, q, j1, j2 = g.result[j]
                sites.append(dict(field=key,radius_m=radius,case=label,row=rows[j],col=cols[j],
                                  mean_abs_d_m=d,hinge_rmse_m=h,quad_rmse_m=q,
                                  odd_normal_deg=j1*180/16,even_normal_deg=j2*180/16))
        yield row


def matched(group, base, radius):
    parts = {key:strata(g) for key,g in group.items()}
    common = sorted(set.intersection(*(set(x[0]) for x in parts.values())))
    indices = {k:[d[0][b] for b in common] for k,d in parts.items()}
    weights = parts[base][2][indices[base]].astype(float)
    if len(weights):
        weights /= weights.sum()
    for key, g in group.items():
        _, labels, sizes = parts[key]
        which = indices[key]
        kept = sizes[which]
        row = dict(base=base,field=key,radius_m=radius,bins=len(common),retained_cells=kept.sum(),
                   total_cells=sizes.sum(),retained_fraction=kept.sum()/sizes.sum() if sizes.sum() else None)
        for sign, label in [(-1,'ridge'),(1,'trough')]:
            counts = np.bincount(labels[mask(g,sign)],minlength=len(sizes))[which]
            row[label+'_per1000'] = 1000*weights @ (counts/kept) if len(kept) else None
        yield row


def main(seeds,out):
    start = time.perf_counter()
    grids = verified(seeds, out)
    table, sites, conditioned = [], [], []
    for radius in (360,720):
        raw = {}
        for key,z in grids.items():
            raw[key] = inspect(z,radius)
            table.extend(summarize(key,raw[key],radius,0,sites))
            filt = inspect(ndi.gaussian_filter(z,1),radius)
            table.extend(summarize(key,filt,radius,60,sites))
            print(radius,key,flush=True)
        for seed in seeds:
            keys = MOUNTAINS+(f'G13-{seed}',f'F1-{seed}')
            conditioned.extend(matched({k:raw[k] for k in keys},f'G13-{seed}',radius))
    for name, rows in [('facets',table),('facet_examples',sites),('facets_matched',conditioned)]:
        dump(out/f'{name}.csv',rows)
    print('observation seconds',round(time.perf_counter()-start,2),
          'peak RSS KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed',type=int,choices=SEEDS)
    arg = p.parse_args()
    main([arg.seed] if arg.seed else SEEDS,OUT/(str(arg.seed) if arg.seed else 'full'))
