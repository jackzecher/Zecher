"""L1g post-hoc. Isolate water refresh sensitivity and concentration of the net changes."""
from argparse import ArgumentParser
import gc
import json
from pathlib import Path
import resource
import sys
import numpy as np

import extract
import history
import reduce as r
import tins
from tins import check


def route_change(historical, refreshed, eligible):
    a, b = (eligible & (v > .05) for v in (historical, refreshed))
    return dict(archived=a, refreshed=b, lost=a & ~b, added=b & ~a, retained=a & b,
                robust_loss=eligible & (historical > .051) & (refreshed <= .049),
                robust_gain=eligible & (historical <= .049) & (refreshed > .051))


def on_lattice(lib, file, history_file, seed, step, when):
    with np.load(history_file, allow_pickle=False) as f:
        idx, = np.flatnonzero(f['t']==when)
        bed, ice, water = [f[k][idx,::-1].copy() for k in ('bed','ice','pond')]
        wave = history.ocean(bed.astype(float), ice, f['sea'][idx])
    mesh = extract.geometry(file,seed,step)
    y,x=np.mgrid[:320,:320]
    xy=(np.column_stack((x.ravel(),y.ravel()))+.5)*80.+6400.
    with np.load(file, allow_pickle=False) as f:
        z = f['f_bed']
        residual = f['l_w'] - z - f['l_H']
        pond = ((f['l_mode']==2) & (f['l_ocean']==0)).astype(float)
    a = mesh.locate(lib, xy, dict(z=z, depth=residual, mode=pond))
    z80, d80, mode80 = (u.reshape(320,320)[::-1] for u in a.values())
    check(abs(z80-bed).max()<=.001,'reroute check misregistered')
    result = route_change(water,d80,(ice<=5)&~wave)
    result['mixed_mode'] = mode80
    return result


def pond_rows(lib, files, seed, masks, cache):
    for k,step,when,file in zip('ac',(813,865),(-22000,0),files[:2],strict=True):
        fields = on_lattice(lib,file,files[-1],seed,step,when)
        with np.load(cache,allow_pickle=False) as p:
            native = p[k+'_pond']
        for (band,label),mask in masks.items():
            w=history.weights(mask)
            w/=w.sum()
            values={name:(v*w).sum() for name,v in fields.items()}
            yield dict(year=when,level=band,grade=label,**values,integrated=native[mask].mean())


def concentration(mask, delta):
    n = int(mask.sum())
    if not n:
        return dict(cells=0,plus_m3=0.,minus_m3=0.,signed_m3=0.)
    x = delta[mask]
    plus = np.maximum(x,0.)
    neg = np.minimum(x,0.)
    k = (n+99)//100
    volume = plus.sum()*r.PIXEL
    top = np.sort(plus)[-k:].sum()*r.PIXEL
    i = np.flatnonzero(mask)[np.argmax(x)]
    row,col = np.unravel_index(i,mask.shape)
    return dict(cells=n,plus_m3=volume,minus_m3=neg.sum()*r.PIXEL,signed_m3=x.sum()*r.PIXEL,
                mean_m=x.mean(),median_m=np.median(x),p95_m=np.percentile(x,95),max_m=x.max(),
                top_cells=k,top_share=top/volume if volume else None,
                row=int(row),col=int(col))


def tails(grids, identity, data):
    _, replacement = r.split(data['c_bed'])
    d = r.material(data,{})
    for key, origin in identity.items():
        target = replacement[key]
        for name,mask in (('observer',origin),('integrated',target),('both',origin&target),
                          ('entered',target&~origin),('exited',origin&~target)):
            result = concentration(mask,d['dS'])
            if result['cells']:
                point = result['row'],result['col']
                for k in ('initial_B','final_B','initial_S','remap_S','final_S','dU','net_rock','net_bundle'):
                    result['peak_'+k] = d[k][point]
                result.update(peak_L1=grids[point],peak_pond=data['c_pond'][point],
                              peak_ocean=data['c_ocean'][point])
            yield dict(level=key[0],grade=key[1],subset=name,**result)


def observe(so, path, root, support, seed, arm, out):
    record = r.reports(r.ORIGINAL)
    z, _, masks = r.frame(support,seed,arm,record)
    del record
    src,_=extract.inputs(seed,arm,root)
    name = f'{arm}-{seed}'
    cache = path/(name+'.npz')
    ponds = list(pond_rows(tins.functions(so),src,seed,masks,cache))
    gc.collect()
    with np.load(cache, allow_pickle=False) as f:
        delta = list(tails(z,masks,dict(f)))
    out.mkdir(parents=True, exist_ok=True)
    with (out/(name+'-sensitivity.json')).open('x') as f:
        json.dump(dict(seed=seed,arm=arm,tables=dict(ponds=ponds,tails=delta)),f,allow_nan=False)
    print(name,'sensitivity',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'KiB')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for key in ('so','path','root','support'):
        parser.add_argument(key,type=Path)
    parser.add_argument('seed',type=int,choices=extract.SEEDS)
    parser.add_argument('arm',choices=extract.ARMS)
    parser.add_argument('out',type=Path)
    observe(**vars(parser.parse_args()))
