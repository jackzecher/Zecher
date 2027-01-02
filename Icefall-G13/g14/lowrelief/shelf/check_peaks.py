"""Coverage and endpoint comparisons for the selected extreme cells."""
import itertools
from pathlib import Path
import sys

import verify as v


def check(out):
    controls=v.records(out/'tails.csv')
    expected={(x['seed'],x['arm'],x['level']):x for x in controls if x['grade']=='gentle'
              and (x['subset'],x['level']) in (('observer','0'),('integrated','3'))}
    v.check(len(expected)==8,'sites')
    dates={(x['seed'],x['year']):x['sea_m'] for x in v.records(out/'timeline.csv') if int(x['year'])>=-22000}
    rows=v.records(out/'peaks.csv')
    v.check(len(rows)==8*2*23,'coverage')
    keys=set()
    for r in rows:
        seed,year=r['seed'],r['year']
        key=seed,r['selected'],r['level']
        obs=expected[key]
        v.check((seed,year) in dates and r['arm'] in v.ARMS,'calendar')
        v.check((r['row'],r['col'])==(obs['row'],obs['col']),'location')
        v.check(1<=int(r['n'])<=4 and float(r['min_m'])<=float(r['bed_m'])<=float(r['max_m']),'sample')
        v.check(0<=float(r['open_water'])<=1 and 0<=float(r['ice'])<=1,'fraction')
        v.same(float(r['sea_m']),float(dates[seed,year]),1e-5)
        keys.add((*key,r['arm'],year))
    v.check(len(keys)==len(rows),'duplicate')
    for key in sorted(expected):
        s,a,b=key
        pick={r['year']:float(r['bed_m']) for r in rows if r['seed']==s and r['selected']==a
              and r['arm']==a and r['level']==b}
        diffs=[pick[t]-float(expected[key]['peak_'+k]) for t,k in
               (('-22000','initial_B'),('0','final_B'))]
        print(s,a,b,'80 m minus native means at −22 ka, now and change',
              ' '.join(f'{x:.2f}' for x in (*diffs,diffs[1]-diffs[0])), 'm')


if __name__=='__main__':
    check(Path(sys.argv[1]) if len(sys.argv)>1 else v.HERE/'evidence')
