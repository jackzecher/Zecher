"""Reassemble exposed and excluded areas and volumes. Optional compact table builder."""
from argparse import ArgumentParser
import csv
import itertools
from pathlib import Path

import verify as v


def aggregate(raw,out):
    data=[]
    for s in v.SEEDS:
        for a in v.ARMS:
            records=v.records(raw/f'{a}-{s}-exposure.csv')
            data.extend(dict(seed=s,arm=a,**r) for r in records)
    with (out/'exposure.csv').open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)


def validate(path):
    def source(rows):
        return [r for r in rows if r['grade']=='gentle']
    base={(x['seed'],x['arm'],x['level'],x['subset']):x
          for x in source(v.records(path/'tails.csv')) if x['subset'] in ('observer','integrated')}
    ref={(x['seed'],x['arm'],x['level'],x['footprint']):x
         for x in source(v.records(path/'footprints.csv')) if x['footprint'] in ('observer','integrated')}
    v.check(base.keys()==ref.keys() and len(base)==32,'exposure basis')
    names=('all','retained','excluded')
    rows=v.index(v.records(path/'exposure.csv'), ('seed','arm','level','footprint','subset'),
                 ((*i,k) for i in base for k in names))
    for key,source_row in base.items():
        whole,good,bad=[rows[key+(k,)] for k in names]
        v.check(whole['cells']==source_row['cells'],'area')
        for k in ('mean_m','median_m','peak_m'):
            v.same(float(whole[k]),float(source_row[k if k!='peak_m' else 'max_m']))
        v.same(float(whole['net_surface']),float(ref[key]['net_surface']))
        for x in (whole,good,bad):
            v.numeric(x)
            n=int(x['cells'])
            v.same(n*.0036,float(x['km2']))
            if n:
                v.same(float(x['mean_m']),float(x['dS_m3'])/(3600*n))
                v.same(float(x['net_surface']),float(x['net_surface_m3'])/(3600*n))
                v.check(float(x['peak_m'])>=float(x['median_m']),'median')
        for k in ('cells','dS_m3','net_surface_m3','pond','ocean','ice','multiple'):
            divisor=3600*int(whole['cells']) if k.endswith('_m3') else 1.
            v.same(float(whole[k])/divisor, (float(good[k])+float(bad[k]))/divisor)
        v.check(all(int(good[k])==0 for k in ('pond','ocean','ice','multiple')),'retained labels')
        v.check(int(bad['cells'])<=sum(int(bad[k]) for k in ('pond','ocean','ice')),'missing label')
    print('Exposure partition matched all original gentle areas and stocks')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path,nargs='?',default=v.HERE/'evidence')
    parser.add_argument('--raw',type=Path)
    args=parser.parse_args()
    if args.raw:
        aggregate(args.raw,args.out)
    validate(args.out)
