"""Sensitivity of the already published HILLS medians. No raster or simulator required."""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
from warnings import catch_warnings,filterwarnings

import numpy as np
from scipy.optimize import linprog,OptimizeWarning

import high as h
import compare as c

PITCH=(60,120,240,480,960)
SELECTORS=(60,70,80,90,100,110)
PRIMARY='above70'


def groups(real):
    initial=tuple(h.islands.AREAS)
    high=tuple(h.HIGH)
    h.s.verify(set(real)==set(initial+high),'wrong real inventory')
    out={'initial':initial,'all15':initial+high,'candidates':high}
    for cut in SELECTORS:
        out['above'+str(cut)]=tuple(n for n in high if real[n]['size'][2]>cut)
    for excluded in out[PRIMARY]:
        out['omit_'+excluded]=tuple(n for n in out[PRIMARY] if n!=excluded)
    return out


def pair(row):
    return float(row['60']['low']),float(row['60']['middle'])


def profile(row):
    return tuple(float(row[str(k)]['all']) for k in PITCH)


def ratios(low,mid):
    return dict(low=low,middle=mid,difference=mid-low,ratio=mid/low,
                grade_ratio=np.tan(np.radians(mid))/np.tan(np.radians(low)))


def partition(low,mid,base,high):
    num=(mid-high)*(.5/low+.5/base)
    den=(1./low-1./base)*.5*(mid+high)
    delta=mid/low-high/base
    h.s.verify(abs(num+den-delta)<1e-10,'ratio split')
    return dict(middle_term=num,low_term=den,delta=delta,
                replacing_low=mid/base,replacing_middle=high/low)


@lru_cache(maxsize=None)
def hull(points,target):
    """Find sup-norm distance. Check primal reconstruction and a separating bound."""
    a=np.asarray(points,float)
    b=np.asarray(target,float)
    n,d=a.shape
    h.s.verify(d==len(b) and n>0,'bad profile')
    with catch_warnings():
        # SciPy forwards the one-thread restriction directly to HiGHS.
        filterwarnings('ignore',message='Unrecognized options detected.*threads.*',category=OptimizeWarning)
        r=linprog(np.r_[np.zeros(n),1.],A_ub=np.c_[np.r_[a.T,-a.T],-np.ones(2*d)],
                  b_ub=np.r_[b,-b],A_eq=np.r_[np.ones(n),0.][None,:],b_eq=[1.],
                  method='highs',options={'threads':1})
    h.s.verify(r.success,'profile mixture solve')
    w=r.x[:-1]
    h.s.verify(w.min()>=-1e-7 and abs(w.sum()-1.)<1e-7,'invalid mixture')
    y=r.ineqlin.marginals
    direction=y[:d]-y[d:]
    bound=b@direction-np.max(a@direction)
    distance=np.max(np.abs(w@a-b))
    h.s.verify(abs(distance-r.fun)<1e-7 and abs(distance-bound)<1e-7 and
               np.abs(direction).sum()<=1+1e-7,'failed mixture certificate')
    return float(distance)


def inspect(real,refkeys,model):
    h.s.verify(len(refkeys)>0,'no observations')
    points=tuple(profile(real[n]) for n in refkeys)
    ref=np.asarray(points)
    y=profile(model)
    change=np.asarray(y)-np.clip(y,ref.min(axis=0),ref.max(axis=0))
    inside=not np.any(change)
    gap=hull(points,y)
    lo,mi=pair(model)
    a,b=np.array([pair(real[n]) for n in refkeys]).T
    return dict(inside_all_five=inside,below_60_to_960=sum(change<0).item(),
                above_60_to_960=sum(change>0).item(),joint_gap_deg=gap,
                low_in_range=bool(a.min()<=lo<=a.max()),
                middle_in_range=bool(b.min()<=mi<=b.max()),
                ratio_in_range=bool(np.min(b/a)<=mi/lo<=np.max(b/a)),
                **{f'delta_{k}':v for k,v in zip(PITCH,change)})


def compare(data,external=None,additional=None):
    real=data['real']
    models={**data['model'],**(external or {})}
    filters=groups(real)
    if additional:
        filters.update(additional)
    cases=[]
    sets=[]
    bands=[]
    for tag,names in filters.items():
        pool=np.asarray([profile(real[n]) for n in names])
        row=dict(group=tag,n=len(names),members=' '.join(names))
        for pitch,v in zip(PITCH,pool.T):
            row.update({f'min_{pitch}':v.min(), f'max_{pitch}':v.max()})
        sets.append(row)
        for key,value in models.items():
            cases.append(dict(group=tag,field=key,**inspect(real,names,value)))
        if tag.startswith('omit_'):
            omitted=tag[5:]
            cases.append(dict(group=tag,field='real_'+omitted,**inspect(real,names,real[omitted])))
    for key,record in {**real,**models}.items():
        heights=record.get('size',[None]*4)
        row=dict(field=key,real=key in real,original_high=key in filters[PRIMARY],
                 area=heights[0],top=heights[1],height_index=heights[2])
        row.update({f'all_{p}':record[str(p)]['all'] for p in PITCH})
        row.update(ratios(*pair(record)))
        bands.append(row)
    deltas=[dict(field=m,reference=ref,**partition(*pair(v),*pair(real[ref])))
            for m,v in models.items() for ref in filters[PRIMARY]]
    return dict(sets=sets,sensitivity=cases,bands=bands,ratios=deltas)


def main(out,local=None):
    import json
    out.mkdir(exist_ok=True,parents=True)
    extra=None
    if local:
        extra={arm:v['positive']['original'] for arm,v in json.loads(local.read_bytes()).items()}
    for table,rows in compare(h.inventory(h.HERE/'hills.json'),extra).items():
        c.write(out/(table+'.csv'),rows)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    cli.add_argument('--local',type=Path,help='additional observations from gridtest.py')
    args=cli.parse_args()
    main(args.out,args.local)
