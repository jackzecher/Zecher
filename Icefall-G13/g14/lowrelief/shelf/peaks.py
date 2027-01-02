"""Post-hoc point timelines for the selected extremes, with both histories at each site."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

import extract
import history
import verify as v


def sites(out):
    for row in v.records(out/'tails.csv'):
        if row['grade']=='gentle' and (row['subset'],row['level']) in (
                ('observer','0'),('integrated','3')):
            yield dict(seed=int(row['seed']), selected=row['arm'], level=int(row['level']),
                       row=int(row['row']), col=int(row['col']))


def series(archive, selected):
    # The 320 samples span 25.6 km. The 60 m window begins after 16 rows and columns.
    masks=[]
    for s in selected:
        mark=np.zeros((384,384),bool)
        mark[s['row'],s['col']]=True
        mat=history.weights(mark)
        w=mat[mat>0]
        v.check(1<=len(w)<=4,'cell overlap')
        masks.append((s,mat>0,w/w.sum()))
    time,sea,bed,_,ice=history.read(archive)
    for i,year in enumerate(time):
        if year < -22000:
            continue
        b = bed[i].astype(float)
        ocean = history.ocean(b,ice[i],sea[i])
        for s,m,w in masks:
            yield dict(**s, year=int(year), sea_m=sea[i], n=len(w),
                       bed_m=w@b[m], min_m=b[m].min(), max_m=b[m].max(),
                       open_water=w@ocean[m], ice=w@(ice[i][m]>5.))


def main(out,g13,f1):
    v.validate(out)
    points=list(sites(out))
    rows=[]
    for seed in v.SEEDS:
        group = [s for s in points if s['seed']==seed]
        v.check(len(group)==4,'peak selection')
        for arm,root in (('G13',g13),('F1',f1)):
            source=extract.inputs(seed,arm,root)[0][-1]
            for sample in series(source,group):
                rows.append(dict(arm=arm,**sample))
    with (out/'peaks.csv').open('x',newline='') as f:
        write=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        write.writeheader()
        for row in rows:
            write.writerow({k:(f'{val:.9g}' if isinstance(val,np.floating) else val)
                            for k,val in row.items()})


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    cli.add_argument('--g13',type=Path,default=Path('release'))
    cli.add_argument('--f1',type=Path,default=Path('runs/g14-fabric/output'))
    main(**vars(cli.parse_args()))
