"""Count outcomes on a fixed finite external roster. No link to the generator."""
from pathlib import Path
import csv,argparse
import numpy as np
from summits import report
from audit import digest,write

def extract(values):
    pts=[]
    for x in values.split():
        h,d,grid=x.split('/')
        h,d=float(h),float(d)
        if not 0.<d<=h:raise ArithmeticError(x)
        pts.append(dict(grid=grid,height_m=h,drop_m=d,col_m=h-d))
    return pts

def main(out):
    path=Path(__file__).with_suffix('.csv')
    rows=[]
    with path.open(encoding='utf-8') as fp:
        for f in csv.DictReader(fp):
            a=int(f['area_ha'])/100.
            h=int(f['roster_max_m'])
            peaks=extract(f['peak_height_drop_grid'])
            near=extract(f['edge_height_drop_grid'])
            if not 50<=a<=300 or f['group'] not in ('W','N'):raise ValueError('outside roster')
            if len(peaks)!=int(f['original_count']) or bool(peaks)!=(h>=150):raise ValueError('roster conflict')
            if any(v['drop_m']<150 for v in peaks) or any(not 140<=v['drop_m']<150 for v in near):
                raise ValueError('drop band')
            sites=peaks+near
            r=report(np.array([v['height_m'] for v in sites]),np.array([v['drop_m'] for v in sites]))
            rows.append(dict(name=f['island'],area_km2=a,group=f['group'],exposed=h>=150,
                catalogue_disagreement_m=peaks[0]['height_m']-h if peaks else None,
                measurements=sites,results=r))
    if len(rows)!=len(set(x['name'] for x in rows)) or len(rows)!=11:raise ValueError('incomplete')
    totals={}
    for g in ('all','W','N'):
        q=[x for x in rows if g=='all' or x['group']==g]
        n=len(q)
        exposed=sum(x['exposed'] for x in q)
        cases={}
        for k in q[0]['results']:
            d=[x['results'][k] for x in q]
            hits=sum(x['different'] for x in d)
            cond=sum(x['results'][k]['different'] and x['exposed'] for x in q)
            cases[k]=dict(summits=sum(x['n'] for x in d),at_least_two=sum(x['multiple'] for x in d),
                     different=hits,share=hits/n,exposed_different=cond,conditional=cond/exposed)
            print(g,k,hits,n,cond,exposed,cases[k]['summits'])
        totals[g]=dict(islands=n,exposed=exposed,exposed_fraction=exposed/n,counts=cases)
    write(out,dict(roster=digest(path),script=digest(Path(__file__)),totals=totals,islands=rows))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    main(**vars(p.parse_args()))
