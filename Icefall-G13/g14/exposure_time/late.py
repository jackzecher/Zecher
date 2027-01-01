"""Conditional time above saved G13 beds on the L1g lowland geography."""
from argparse import ArgumentParser
import csv
from hashlib import file_digest
from itertools import pairwise, product
import json
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi

from early import HERE,ROOT,FABRIC,SEEDS,FACTORS,verify_clock,check,parts,write
from forcing import sea,pieces,integrate

SHELF = ROOT/'g14/lowrelief/shelf'
sys.path.insert(0,str(SHELF))
import reduce as lowland

# Ages bounding the positive sampled G13 sea level, in chronological order.
OLD, HIGH, YOUNG = -130000,-124750,-119500
BANDS = ('near','upper')


def flood(mask, diagonal=True):
    # An eligible point reaches the sea if its submerged component touches an edge.
    labels,n = ndi.label(mask,structure=ndi.generate_binary_structure(2,1+int(diagonal)))
    open_ = np.zeros(n+1,dtype=bool)
    open_[np.r_[labels[0,:],labels[-1,:],labels[:,0],labels[:,-1]]] = True
    open_[0] = False
    return open_[labels]


def weighted_footprint(mask):
    # Scatter each of nine 20 m squares in a 60 m cell to one 80 m footprint.
    r,c = np.nonzero(mask)
    area = np.zeros((320,320))
    for dr,dc in product(range(3),repeat=2):
        np.add.at(area,(16+(3*r+dr)//4,16+(3*c+dc)//4),400.)
    check(area.sum()==3600*len(r) and area.max()<=6400,'footprint')
    return area


def inputs(seed,g13,support):
    check(seed in SEEDS,'development seed')
    meta = json.loads((FABRIC/f'{seed}-dates.json').read_bytes())
    path = g13/str(seed)/'stage6-hist.npz'
    with path.open('rb') as f:
        check(file_digest(f,'sha256').hexdigest()==meta['reference'],'G13 input digest')
    with np.load(path,allow_pickle=False) as arch:
        take = arch['t']>=-140000
        t=arch['t'][take].astype(int)
        b=arch['bed'][take,::-1,:]
        ice=arch['ice'][take,::-1,:]
        check(len(t)==47 and t[0]==-138750 and t[-1]==0 and np.all(np.diff(t)>0),'archive calendar')
        check(np.max(abs(arch['sea'][take]-np.array([sea(y) for y in t])))<1e-8,'prescribed levels')
        check(b.shape==ice.shape==(47,320,320) and np.isfinite(b).all()
              and np.isfinite(ice).all() and ice.min()>=0,'archive data')
    _,_,masks=lowland.frame(support,seed,'G13',lowland.reports(lowland.ORIGINAL))
    weights={k:weighted_footprint(masks[i,'gentle']) for k,i in zip(BANDS,(0,3))}
    return list(map(int,t)), b, ice, weights


def dates(seed,t,bed,ice,weights):
    with (SHELF/'evidence/timeline.csv').open() as f:
        known={int(r['year']):r for r in csv.DictReader(f)
               if r['arm']=='G13' and int(r['seed'])==seed}
    check(set(t)==set(known),'archive dates')
    for date,b,h in zip(t,bed,ice,strict=True):
        level = sea(date)
        above = level-b.astype(float)
        threshold = above>0.
        afloat = threshold & (1.12*above > h)
        open_water = flood(afloat)
        for band,area in weights.items():
            avg = lambda x:float(np.sum(area*x)/area.sum())
            check(abs(avg(b)-float(known[date][band+'_bed_m']))<1e-7,'geography')
            check(abs(avg(open_water)-float(known[date][band+'_sea']))<1e-9,'ocean at archive date')
            yield dict(seed=seed,band=band,t=date,level=level,km2=float(area.sum()/1e6),
                       above=avg(threshold),afloat=avg(afloat),ocean=avg(open_water),bed=avg(b))


def linear(x,y,dt):
    """Duration and integrated positive head on a single linear branch."""
    wet0,wet1 = x>0,y>0
    duration = np.where(wet0 & wet1,dt,0.)
    z = wet0 != wet1
    duration[z] = dt*np.maximum(x[z],y[z])/abs(x[z]-y[z])
    return duration,.5*duration*(np.maximum(0.,x)+np.maximum(0.,y))


def evaluation(a,b,b0,b1,u=None,v=None):
    """Integrate in [u,v] using the same affine path across [a,b]."""
    if u is None:
        u,v = a,b
    check(-140000<=a<=u<v<=b<=0,'late interval')
    def head(t):
        z = b1 if t==b else b0+(b1-b0)*((t-a)/(b-a))
        return sea(t)-z
    years,depth = np.zeros_like(b0,dtype=float),np.zeros_like(b0,dtype=float)
    for l,r,p in pieces(u,v):
        check(p.linear,'nonlinear segment')
        dy,dh = linear(head(l),head(r),r-l)
        years += dy
        depth += dh
    return years,depth


def sample(grid,n,a,b,b0,b1):
    # Hold the indicator and positive head from each right endpoint. Integrate
    # the true timing in that subwindow to expose cancellation of state errors.
    columns = np.zeros((4,len(b0)))
    for start,stop in grid:
        for u,v in parts(start,stop,n):
            y,_=evaluation(a,b,b0,b1,u,v)
            z = b1 if v==b else b0+(b1-b0)*((v-a)/(b-a))
            head = sea(v)-z
            wet = head>0.
            cols = (wet*(v-u),np.maximum(head,0.)*(v-u),y*(~wet),(v-u-y)*wet)
            columns += np.asarray(cols)
    return columns


def analyse_one(seed,band,t,bed,area,clock):
    inside = area>0
    w = area[inside]/area.sum()
    beds = bed[:,inside].astype(float)
    mean = lambda x: float(w@x)
    nloc = len(w)
    all_dates = []
    agg = {}
    # Carry pointwise totals through time before taking means and ever-wet areas.
    def record(name,period,dy,dh,miss=None,false=None):
        data = agg.setdefault((name,period),np.zeros((4,nloc)))
        data[0] += dy
        data[1] += dh
        if miss is not None:
            data[2] += miss
            data[3] += false
    def group(a,b):
        events = [(p,q) for _,p,q in clock if p>=a and q<=b]
        check(events[0][0]==a and events[-1][1]==b,'interval registration')
        return events
    for i,(a,b) in enumerate(pairwise(t)):
        b0,b1 = beds[i:i+2]
        updates = group(a,b)
        y,h = evaluation(a,b,b0,b1)
        left = evaluation(a,b,b0,b0)
        right = evaluation(a,b,b1,b1)
        # Check three deterministic witnesses against the scalar operator.
        for j in (0,nloc//2,nloc-1):
            E=integrate(a,b,b0[j],b1[j])
            check(abs(E.years-y[j])<1e-6 and abs(E.head_m_years-h[j])<1e-5,'operator agreement')
        periods = ['archive']
        if a>=OLD and b<=YOUNG:
            periods.append('high')
        item = dict(seed=seed,band=band,t0=a,t1=b,updates=len(updates),
                    years=mean(y),head=mean(h),any_area=mean(y>0),
                    older_years=mean(left[0]),younger_years=mean(right[0]))
        for p in periods:
            record('linear',p,y,h)
            record('older',p,*left)
            record('younger',p,*right)
        for name,grid in [('snapshot',[(a,b)]),('update',updates)]:
            for n in FACTORS:
                method = name+str(n)
                d = sample(grid,n,a,b,b0,b1)
                check(np.max(abs(d[0]-y+d[2]-d[3])) < 1e-7,'misses')
                for p in periods:
                    record(method,p,*d)
                item[method+'_y']=mean(d[0])
                item[method+'_h']=mean(d[1])
        all_dates.append(item)

    # Remove the middle bed observation only. The sea curve is unchanged.
    record('bridge','high',*evaluation(OLD,YOUNG,beds[t.index(OLD)],beds[t.index(YOUNG)]))
    rows=[]
    for (method,p),(y,h,miss,false) in agg.items():
        ref_y,ref_h = agg['linear',p][:2]
        approx = method.startswith(('snapshot','update'))
        a,b = (t[0],t[-1]) if p=='archive' else (OLD,YOUNG)
        rows.append(dict(seed=seed,band=band,period=p,method=method,t0=a,t1=b,
                         years=mean(y),head=mean(h),any_area=mean(y>0),
                         missed_y=mean(miss) if approx else '',false_y=mean(false) if approx else '',
                         abs_y=mean(abs(y-ref_y)),abs_h=mean(abs(h-ref_h)),
                         lost_area=mean((ref_y>0)&(y==0)),added_area=mean((ref_y==0)&(y>0))))
    return all_dates,rows


def run(out,g13,support):
    detail,total,levels = [],[],[]
    clock = verify_clock()
    for seed in SEEDS:
        t,bed,ice,weights=inputs(seed,g13,support)
        levels.extend(dates(seed,t,bed,ice,weights))
        for band,area in weights.items():
            events,rollup=analyse_one(seed,band,t,bed,area,clock)
            detail.extend(events)
            total.extend(rollup)
        del bed,ice
    out.mkdir(exist_ok=True,parents=True)
    write(out,'dates',levels)
    write(out,'late',detail)
    write(out,'compare',total)


def cli():
    p=ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--g13',type=Path,default=ROOT/'release')
    p.add_argument('--support',type=Path,default=ROOT/'runs/g14-fabric')
    return vars(p.parse_args())


if __name__=='__main__':
    run(**cli())
