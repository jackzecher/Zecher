"""Exact additive decomposition of lowland totals into size, grade and remaining mixture effects."""
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

import contrast as q

BINS={'gentle':(0,1,2,3),'rolling':(2,3,4),'moderate':(5,),'steep':(6,)}
PAIRS=(('standard','water'),('standard','triple'),('water','triple'),
       *(('triple',arm) for arm in q.ARMS[1:]))
UNIT=F(60**2,10**6)


def split(v,indices,elevation_only):
    def tally(hist):
        return sum(hist[i] for i in indices)

    hist=v['context']['counts']
    n=sum(hist)
    k=tally(hist)
    group=defaultdict(lambda:[0,0])
    for key,row in v['native'].items():
        part=group[key[:1] if elevation_only else key]
        part[0]+=sum(row['n'])
        part[1]+=tally(row['n'])
    outside=n-sum(a for a,_ in group.values())
    success=k-sum(b for _,b in group.values())
    q.s.verify(n>0 and 0<=success<=outside,'impossible partial support')
    return n,F(k,n),{h:(F(a,n),F(b,a)) for h,(a,b) in group.items()},F(success,n),outside


def decompose(left,right):
    n0,p0,u,d0,edge0=left
    n1,p1,v,d1,edge1=right
    w={h:min(u[h][0],v[h][0]) for h in u.keys()&v.keys()}
    mass=sum(w.values(),F())
    within=sum((m*(v[h][1]-u[h][1]) for h,m in w.items()),F())

    def remainder(group):
        return sum(((weight-w.get(h,0))*rate for h,(weight,rate) in group.items()),F())

    mixture=remainder(v)-remainder(u)
    edge=d1-d0
    q.s.verify(within+mixture+edge==p1-p0,'share difference')
    size=(n1-n0)*UNIT*(p0+p1)/2
    scale=(n1+n0)*UNIT/2
    difference=(n1*p1-n0*p0)*UNIT
    q.s.verify(difference==size+scale*within+scale*mixture+scale*edge,'area difference')
    values=dict(low_cells0=n0,low_cells1=n1,missing_context0=edge0,missing_context1=edge1,
                overlap=mass,p0=p0,p1=p1,pair_change=within/mass if mass else None,
                common_share=within,unmatched_share=mixture,edge_share=edge,
                size_km2=size,common_km2=scale*within,unmatched_km2=scale*mixture,
                edge_km2=scale*edge,change_km2=difference)
    return {k:(float(x) if isinstance(x,F) else x) for k,x in values.items()}


def main(raw,out):
    rows=[]
    for seed in q.s.SEEDS:
        group,_=q.schedules(raw,seed)
        for before,after in PAIRS:
            if before not in group or after not in group:
                continue
            for measure,bins in BINS.items():
                for elevation in (True,False):
                    values=decompose(split(group[before],bins,elevation),split(group[after],bins,elevation))
                    rows.append(dict(seed=seed,before=before,after=after,measure=measure,
                                     matching='elevation' if elevation else 'parent',**values))
    q.c.write(out/'accounting.csv',rows)


if __name__=='__main__':
    p=q.ArgumentParser(description=__doc__)
    p.add_argument('raw',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    main(a.raw,a.out)
