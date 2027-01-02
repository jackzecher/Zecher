"""Exclude any endpoint ocean, ice or pond contact. Do not edit the original selection."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import resource
import numpy as np

import extract
import reduce as r
import tins


def contacts(data):
    flags = np.stack([data['c_'+k] for k in ('pond','ocean','ice')])
    tins.check(flags.min()>-1e-10 and flags.sum(axis=0).max()<1+1e-10, 'native indicators')
    take = flags.sum(axis=0) <= 1e-10
    return take,flags>1e-10


def selected(grids, masks, alt):
    retained, touched = contacts(grids)
    ds = grids['c_sed'] - grids['b_sed']
    drift = grids['c_bed']-grids['b_bed']-(grids['c_cum']-grids['b_cum'])
    for source,cases in (('observer',masks),('integrated',alt)):
        for level in range(4):
            use = cases[level,'gentle']
            for subset,x in (('all',use),('retained',use&retained),('excluded',use&~retained)):
                cells=int(x.sum())
                pond,ocean,ice=touched[:,x].sum(axis=1)
                row=dict(level=level,footprint=source,subset=subset,cells=cells,
                         pond=pond,ocean=ocean,ice=ice,multiple=int((touched[:,x].sum(axis=0)>1).sum()),
                         km2=cells*r.PIXEL/1e6,dS_m3=ds[x].sum()*r.PIXEL,
                         net_surface_m3=drift[x].sum()*r.PIXEL)
                if cells:
                    y,z=np.unravel_index(np.flatnonzero(x)[np.argmax(ds[x])],x.shape)
                    row.update(mean_m=ds[x].mean(),median_m=np.median(ds[x]),peak_m=ds[y,z],
                               peak_row=y,peak_col=z,net_surface=drift[x].mean())
                yield row


def replay(cache, support, seed, arm, out):
    entry=f'{arm}-{seed}'
    rec=r.reports(r.ORIGINAL)
    _,_,masks=r.frame(support,seed,arm,rec)
    with np.load(cache/(entry+'.npz'),allow_pickle=False) as f:
        grids=dict(f)
    _,alt=r.split(grids['c_bed'])
    rows=list(selected(grids,masks,alt))
    out.mkdir(parents=True,exist_ok=True)
    with (out/(entry+'-exposure.csv')).open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:(f'{v:.11g}' if isinstance(v,np.floating) else v) for k,v in row.items()})
    print(entry,'exposure',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'KiB')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('cache',type=Path)
    cli.add_argument('support',type=Path)
    cli.add_argument('seed',type=int,choices=extract.SEEDS)
    cli.add_argument('arm',choices=extract.ARMS)
    cli.add_argument('out',type=Path)
    replay(**vars(cli.parse_args()))
