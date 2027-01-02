"""E2b. Exact interval propagation on a conditional moving graph at the highstand."""
from itertools import pairwise
import numpy as np

from early import check,write,verify_clock
from forcing import pieces,sea
from late import OLD,HIGH,YOUNG,inputs,flood,linear,SEEDS,cli
from gate import compiled,solve

BINS=16
VARIANTS=('eight','four','noice','bridge')


def audit(x,y,exact,diagonal,at,flags):
    """A separate component calculation, without using the event solver."""
    lower,upper=(np.zeros_like(x) for _ in range(2))
    prior=x>0.
    for k in range(1,BINS+1):
        now=(x*(BINS-k)+k*y)>0.
        lower += flood(prior&now,diagonal)/BINS
        upper += flood(prior|now,diagonal)/BINS
        prior=now
    check(np.min(exact-lower)>=-1e-10 and np.min(upper-exact)>=-1e-10,'reachability bounds')
    for k,c in enumerate(at):
        plain = flood((1.-c)*x+c*y>0.,diagonal)
        check(np.array_equal(plain,flags[k]),'simultaneous connection at interior time')
    return lower,upper


def variant(lib,seed,name,data,clock):
    t,bed,ice,weights=data
    u,v=(t.index(date) for date in (OLD,YOUNG))
    check(t[u:v+1]==[OLD,HIGH,YOUNG],'highstand dates')
    dates = [OLD,YOUNG] if name=='bridge' else t[u:v+1]
    diag=name!='four'
    active={key:a/a.sum() for key,a in weights.items()}
    zero=lambda:np.zeros((320,320),dtype='f8')
    total={k:zero() for k in ('y','h','free','free_h','local','lower','upper',
                               'archive_y','clock_y','gaps')}
    trace=[]
    bypiece=[]
    rng=np.random.default_rng(140122)
    for a,b in pairwise(dates):
        p,q=t.index(a),t.index(b)
        b0,b1 = map(lambda j:bed[j].astype(float),(p,q))
        i0,i1 = map(lambda j:ice[j].astype(float),(p,q))
        def head(time):
            k=(time-a)/(b-a)
            local=sea(time)-((1-k)*b0+k*b1)
            if name=='noice':
                return local,local
            return local,local-((1-k)*i0+k*i1)/1.12
        for l,r,curve in pieces(a,b):
            check(curve.linear,'linear forcing only')
            h0,x=head(l)
            h1,y=head(r)
            dt=r-l
            at=(np.arange(BINS)+rng.uniform(.4,.6,BINS))/BINS
            d,m,n,flags,visits=solve(lib,x,y,diag,at=at)
            lo,hi=audit(x,y,d,diag,at,flags)
            free,head_free=linear(h0,h1,dt)
            local,_=linear(x,y,dt)
            h=dt*(h0*d+(h1-h0)*m)
            check(np.min(h)>-1e-6 and np.max(h-head_free)<1e-6,'head into active cells')
            check(np.max(d*dt-local)<1e-7 and np.max(local-free)<1e-7,'activation nesting')
            vals=dict(y=d*dt,h=h,free=free,free_h=head_free,local=local,lower=lo*dt,
                      upper=hi*dt,gaps=(n>1))
            for k,value in vals.items():
                total[k]+=value
            for band,w in active.items():
                avg=lambda value:float(np.sum(w*value))
                bypiece.append(dict(seed=seed,variant=name,band=band,t0=l,t1=r,
                                    visits=visits,max_spans=int(n.max()),gaps_grid=int((n>1).sum()),
                                    **{k:avg(q) for k,q in vals.items()}))
                if band=='near' and name=='eight':
                    for c,mask in zip(at,flags,strict=True):
                        date=l+dt*c
                        trace.append(dict(seed=seed,year=date,sea_m=sea(date),
                                          any_local=avg(h0*(1-c)+h1*c>0.),
                                          open_area=avg(mask)))
        updates=[(u,v) for _,u,v in clock if a<=u and v<=b]
        for key,windows in [('archive_y',[(a,b)]),('clock_y',updates)]:
            for l,r in windows:
                total[key]+=(r-l)*flood(head(r)[1]>0.,diag)
    rows=[]
    for band,w in active.items():
        avg=lambda value:float(np.sum(w*value))
        rows.append(dict(seed=seed,variant=name,band=band,
                         **{k:avg(q if k!='gaps' else q>0.) for k,q in total.items()},
                         free_area=avg(total['free']>0),open_area=avg(total['y']>0),
                         anytime_blocked=avg(total['free']-total['y']>1e-7)))
    return rows,bypiece,trace,total


def run(out,g13,support):
    clock=verify_clock()
    out.mkdir(exist_ok=True,parents=True)
    summary,intervals,points=[],[],[]
    with compiled() as lib:
        for seed in SEEDS:
            data=inputs(seed,g13,support)
            versions={}
            for name in VARIANTS:
                records,detail,trace,totals=variant(lib,seed,name,data,clock)
                summary.extend(records)
                intervals.extend(detail)
                points.extend(trace)
                versions[name]=totals['y']
                print(seed,name,records[0]['y'],flush=True)
            check(np.max(versions['four']-versions['eight'])<1e-7 and
                  np.max(versions['eight']-versions['noice'])<1e-7,'variant order')
            del data
    write(out,'connection',summary)
    write(out,'pieces',intervals)
    write(out,'trace',points)


if __name__=='__main__':
    run(**cli())
