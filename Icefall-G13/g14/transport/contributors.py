"""Account for measured and omitted tributaries of all selected sites."""
from pathlib import Path
import argparse
import numpy as np
from patches import DEFAULT,HERE,ROOT,SEEDS,DAYS,arrays,digest,YEAR
from report import read,table


def audit(seed,states,daily,work):
    archive=states/str(seed)/'stage6.npz'
    root=daily/str(seed)
    book=read(work/f'{seed}-inputs.json')
    if digest(archive)!=book['archive']:
        raise ValueError('different upstream terrain')
    for name in ('sites.npz','q-2.npy'):
        if digest(root/name)!=book['daily'][name]:
            raise ValueError('different S1 gauges')
    with np.load(archive) as f:
        rec=f['l_rec']
        marine=f['l_ocean'].astype(bool)
        mode=f['l_mode']
        openbed=(f['l_w']==f['f_bed'])&(mode==0)&~marine
        annual=f['l_Q']
    gauge=arrays(root/'sites.npz')
    index=np.full(len(rec),-1,'i4')
    index[gauge.ids]=np.arange(len(gauge.ids))
    np.testing.assert_array_equal(gauge.rec,rec[gauge.ids])
    np.testing.assert_array_equal(gauge.mode,mode[gauge.ids])
    series=np.load(root/'q-2.npy',mmap_mode='r')
    daily_q=series[list(DAYS)].astype(float)
    detail=[]
    shares=[]
    def origin(i):
        if openbed[i]:
            return 'exposed'
        return {1:'ice',2:'pond'}.get(int(mode[i]),'other')
    for item in book['cases']:
        label=item['label']
        radius=item['radius']
        path=work/f'{seed}-{label}-{radius}.npz'
        if digest(path)!=item['mesh']:
            raise ValueError('changed patch')
        m=arrays(path)
        target=int(m.ids[m.center])
        record=item['inlet']
        if target!=record['issuer'] or not openbed[m.ids].all():
            raise ArithmeticError('ordinary subtree')
        # Check each native vertex by following its own downstream route.
        inside=set(m.ids)
        subtree=set()
        for i in inside:
            p=i
            history=set()
            while p in inside and p!=target and p not in history:
                history.add(p)
                p=rec[p]
            if p==target:
                subtree.add(i)
        lands=np.zeros(len(rec),bool)
        lands[list(subtree)]=True
        incoming=lands[rec]&~marine
        incoming[m.ids]=False
        links=np.flatnonzero(incoming)
        ordinary=links[openbed[links]]
        observed=ordinary[index[ordinary]>=0]
        if [len(links),len(ordinary),len(observed)]!=[record[k] for k in ('links','ordinary','gauged')]:
            raise ArithmeticError('crossing set')
        if len(observed):
            chosen=observed[annual[observed].argmax()]
            if chosen!=record['upstream']:
                raise ArithmeticError('selected tributary')
            np.testing.assert_array_equal(daily_q[:,index[chosen]],record['daily_q'])
        else:
            chosen=None
        np.testing.assert_allclose(annual[links].sum()/YEAR,record['annual_entering'])
        np.testing.assert_array_equal(daily_q[:,index[target]],record['target_q'])
        site=dict(seed=seed,label=label,radius=radius,target=target)
        gauges={k:np.zeros(len(DAYS)) for k in ('exposed','ice','pond','other')}
        for i in links:
            r=dict(**site,upstream=i,vertex=rec[i],mode=int(mode[i]),origin=origin(i),
                   annual=annual[i]/YEAR,chosen=int(i==chosen),observed=int(index[i]>=0))
            if index[i]>=0:
                q=daily_q[:,index[i]]
                gauges[r['origin']]+=q
                r.update({f'day{day}':value for day,value in zip(DAYS,q)})
            detail.append(r)
        for j,day in enumerate(DAYS):
            central=record['target_q'][j]
            total=sum(x[j] for x in gauges.values())
            source=record['daily_q'][j] if chosen is not None else None
            ratio=source/central if source is not None and central else None
            shares.append(dict(**site,day=day,links=len(links),
                         measured=int((index[links]>=0).sum()),upstream=chosen,
                         selected=source,selected_share=ratio,central=central,
                         **{k:q[j] for k,q in gauges.items()},
                         measured_total=total,remainder=central-total))
    return detail,shares


def main(states,daily,work,evidence):
    detail=[]
    shares=[]
    for seed in SEEDS:
        d,s=audit(seed,states,daily,work)
        detail.extend(d)
        shares.extend(s)
    table(evidence/'crossings.csv.gz',detail,False)
    table(evidence/'source-shares.csv',shares,False)
    print(len(detail),'tributaries with repeats,',len(shares),'day and site pairs')
    print('minimum remainder',min(r['remainder'] for r in shares))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('states',type=Path)
    p.add_argument('--work',type=Path,default=DEFAULT/'conditioned')
    p.add_argument('--daily',type=Path,default=ROOT/'runs/g14-seasons/primary')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    opt=p.parse_args()
    main(opt.states,opt.daily,opt.work,opt.evidence)
