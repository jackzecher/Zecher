"""Separate finite boundary test for every gauged entering pond in S1."""
from pathlib import Path
import argparse
import csv
import gzip
import time
import numpy as np
from model import C,S,REAL,layout
from patches import DEFAULT,HERE,ROOT,SEEDS,DAYS,arrays,mesh,digest
from field import inputs,integrate
from fall import Monitor
from connectivity import near_edges,components
from entry import bounds
from report import read,table,compact,interval
from controls import emit
from water import connections


def inventory(raw,gauges,locations):
    # A pond arc exits at the terminal node of its equal-level pond chain.
    p,nb,width=raw['p'],raw['nb'],raw['fw']
    z,bed,area=raw['l_w'],raw['f_bed'],raw['area']
    mode,rec,ocean=raw['l_mode'],raw['l_rec'],raw['l_ocean']
    order=raw['l_ord']
    roots=np.full(len(z),-1,'i4')
    for i in order[mode[order]==2]:
        k=rec[i]
        roots[i]=roots[k] if roots[k]>=0 and abs(z[i]-z[k])<1.e-6 else i
    by_id={}
    for i in sorted({r['upstream'] for r in locations}):
        k=rec[i]
        if not (mode[i]==2 and roots[i]==i and mode[k]==0 and z[k]==bed[k] and
                not ocean[k] and not ocean[i]):
            raise ValueError('unsupported pond transition')
        a=slice(p[i],p[i+1])
        leg=width[a][nb[a]==k]
        if len(leg)!=1 or leg[0]<=0.:
            raise ValueError('missing dual sill')
        pond=roots==i
        if np.any(ocean[pond]):
            raise ValueError('marine intrusion')
        A=area[pond].sum()
        storage=((z[pond]-bed[pond])*area[pond]).sum()
        by_id[i]=dict(upstream=i,vertex=int(k),sill=z[i],dual=leg[0],surface=A,
                      bottom_volume=storage,members=pond.sum(),axis_elevation=bed[k],
                      daily_q=gauges[i])
    return by_id,rec


def preparation(work,base,states,daily,evidence):
    with gzip.open(evidence/'crossings.csv.gz','rt') as f:
        sites=[dict(seed=int(v['seed']),label=v['label'],radius=int(v['radius']),
                    upstream=int(v['upstream']),vertex=int(v['vertex']),
                    rates=[float(v[f'day{t}']) for t in DAYS]) for v in csv.DictReader(f)
               if v['origin']=='pond' and v['observed']=='1']
    data=inputs(work)
    result=[]
    for seed in SEEDS:
        path=states/str(seed)/'stage6.npz'
        source=read(work/f'{seed}-inputs.json')
        root=daily/str(seed)
        if (digest(path)!=source['archive'] or
            any(digest(root/k)!=source['daily'][k] for k in ('sites.npz','q-2.npy'))):
            raise ValueError('unexpected source')
        cases=[v for v in sites if v['seed']==seed]
        g=arrays(root/'sites.npz')
        q=np.load(root/'q-2.npy',mmap_mode='r')
        readings={}
        for v in cases:
            i=v['upstream']
            at=np.flatnonzero(g.ids==i)
            if len(at)!=1 or g.mode[at[0]]!=2 or g.rec[at[0]]!=v['vertex']:
                raise ValueError('unpaired gauge')
            readings[i]=q[list(DAYS),at[0]].astype(float)
            np.testing.assert_array_equal(readings[i],v['rates'])
        with np.load(path) as f:
            stock,rec=inventory(f,readings,cases)
        for site in cases:
            label,radius=site['label'],site['radius']
            item=data[seed,label,radius].copy()
            name=f'{seed}-{label}-{radius}.npz'
            if digest(work/name)!=item['mesh']:
                raise ValueError('patch signature')
            m=arrays(work/name)
            i=site['upstream']
            raw=stock[i].copy()
            vertex=site['vertex']
            if vertex!=raw['vertex']:
                raise ValueError('wrong crossing')
            ix=np.flatnonzero(m.ids==vertex)
            if len(ix)!=1:
                raise ValueError('unknown vertex')
            at=ix[0]
            connection=connections(m.t)
            rim=connection[connection[:,1]<0,2:]
            legs=rim[(rim==at).any(1)]
            if len(legs)!=2:
                raise ValueError('ambiguous aperture')
            m.aperture=m.x[legs,:2]
            # These coordinates are for displacement and lateral observations.
            path_ids=[]
            while vertex!=item['inlet']['issuer']:
                path_ids.append(vertex)
                vertex=rec[vertex]
                if len(path_ids)>len(m.ids):
                    raise ValueError('no ordinary route to observer')
            if not path_ids:
                raise ValueError('coincident observer')
            m.source_ids=np.asarray(path_ids,'i4')
            m.lead=m.x[np.searchsorted(m.ids,m.source_ids),:2]
            m.lead_width=np.empty(0)
            np.testing.assert_array_equal(m.ids[np.searchsorted(m.ids,m.source_ids)],m.source_ids)
            np.testing.assert_allclose(raw['axis_elevation'],m.x[at,2]+m.origin[2],
                                       rtol=0.,atol=1.e-9)
            raw['axis_xy']=m.x[at,:2]
            raw['leg_lengths']=np.linalg.norm(np.diff(m.aperture,axis=1),axis=2).ravel()
            raw['origin_z']=m.origin[2]
            np.savez_compressed(base/name,**vars(m))
            item.update(inlet=raw,registered=True,mesh=digest(base/name))
            prepared=mesh(base,seed,item,1,True)
            raw['interface_legs']=int((prepared.margin_mask&prepared.aperture_mask).sum())
            result.append(dict(seed=seed,label=label,radius=radius,mesh=item['mesh'],
                               upstream=i,raw=raw,item=item))
    return result


def measured(record,day):
    raw=record['raw']
    rate=raw['daily_q'][DAYS.index(day)]
    if rate<=0.:
        raise ValueError('pond flow unavailable for inversion')
    rounding=.5*float(np.spacing(np.float32(rate)))
    def height(q):
        return (q/(1.6*raw['dual']))**(2./3.)
    y=height(rate)
    np.testing.assert_allclose(1.6*raw['dual']*y**1.5,rate,rtol=1.e-13)
    return dict(excess=y,low=height(rate-rounding),high=height(rate+rounding),
                remaining_above_sill=raw['surface']*y,rate=rate,head=raw['sill']+y)


def measure(app,base,site,day,dt,control,key):
    y=measured(site,day)
    island=site['seed']
    item=site['item'].copy()
    item['inlet']=dict(site['raw'],head_ceiling=y['head'])
    tag='pond' if dt==.05 else 'clock'
    spec=dict(key=key,seed=island,label=site['label'],radius=site['radius'],scenario='day'+str(day),
              variant=tag,efficiency=.01,division=2,day=day,dt=dt)
    app.traces=[]
    case=integrate(app,base,item,spec,control)
    case.update(status='integrated',build=app.signature)
    summary=compact(case)
    summary.update(y)
    x=summary['admitted']
    D=case['funded']
    A=site['raw']['surface']
    budget=case['cap']*x+(D*x-.5*x*x)/A
    left=y['remaining_above_sill']+D-x
    if (left+1.e-10<y['remaining_above_sill'] or summary['ArriveWork']>budget+1.e-9 or
            summary['head_peak'] is not None and summary['head_peak']>case['cap']+1.e-10):
        raise ArithmeticError('overdrawn pond')
    summary.update(pond_excess_left=left,pond_full_left=left+site['raw']['bottom_volume'],
                   work_bound=budget,unused_work=budget-summary['ArriveWork'],
                   share=x/D,sill=site['raw']['sill'],dual=site['raw']['dual'],
                   interface_legs=site['raw']['interface_legs'],
                   leg_sum=sum(site['raw']['leg_lengths']),surface=A)
    m=layout(mesh(base,island,item,2,True))
    original=mesh(base,island,item,1,True)
    adjacent=near_edges(original,m)
    with np.load(base/(key+'.npz')) as f:
        admission=bounds(case,m,f)
        state=f['state_3']
        depth=f['column_3'][:,C.Depth].astype(REAL)
        changes=state[:,S.B0:].astype(REAL).reshape(-1,2,3).sum(1)
        z=m.x[m.t,2].astype(REAL)+3.*changes/m.area[:,None]
        observed=components(m,z,depth,state[:,S.V],adjacent,0.)
    summary.update({k:v for k,v in admission.items() if k in
                    ('minimum','mean_min','mean_max','wetted_head_bound','beyond_10')})
    summary.update({k:v for k,v in observed.items() if k in
                    ('groups','largest','source','reaches','remote')})
    summary['received_dry']=sum(r['source_water'] for r in app.traces)
    summary['internal_dry']=sum(r['pair_water']+r['block_water'] for r in app.traces)
    summary['internal']=sum(r['pair_total']+r['block_total'] for r in app.traces)
    balances=[]
    for o,trace in zip(case['observations'],app.traces,strict=True):
        row=interval(case,o)
        row.update({k:o['hydraulics'][k] for k in
                    ('Issued','Admitted','ArriveWork','LeaveWork','LiftCost','DragWork','Unresolved',
                     'Residual','Stalled','MaximumC','MaximumSpeed','PairGravity','ArriveSlack')})
        row.update({k:trace[k] for k in
                    ('pair_water','block_water','pair_total','block_total','source_water',
                     'source_total','source_potential','pair_potential','block_potential')})
        row.update(o['morphology'])
        row.update(withheld=o['withheld'],wet_area=o['wet_area'])
        balances.append(row)
    emit(base/(key+'.json'),case)
    summary.update(snapshot=case['snapshots'],report=digest(base/(key+'.json')))
    return summary,balances


def main(states,daily,work,evidence):
    start=time.perf_counter()
    base=work.parent/'pond'
    base.mkdir(exist_ok=True)
    sites=preparation(work,base,states,daily,evidence)
    control=read(work.parent/'controls.json')['floor']
    app=Monitor(base)
    rows=[]
    histories=[]
    report=dict(sources={name:digest(HERE/name) for name in
                         ['POND.md','pond.py','fall.py','fall.inc','field.py','patches.py']},
                crossings=digest(evidence/'crossings.csv.gz'),build=app.signature,
                windows=[{k:v for k,v in r.items() if k!='item'} for r in sites])
    emit(evidence/'pond.json',report)
    for day,dt in [(268,.05),(54,.05),(268,.025)]:
        for site in sorted(sites,key=lambda x:(x['radius'],x['label'],x['seed'])):
            if dt==.025 and site['radius']!=60:
                continue
            key=(f"{site['seed']}-{site['label']}-r{site['radius']}-day{day}-"
                 f"d2-{round(1000*dt)}-pond")
            before=time.perf_counter()
            row=dict(key=key)
            if before-start>950.:
                row.update(status='resource limit')
            else:
                try:
                    row,history=measure(app,base,site,day,dt,control,key)
                    histories.extend(history)
                except (ValueError,ArithmeticError,AssertionError) as error:
                    row.update(status='failed',reason=str(error))
            rows.append(row)
            table(evidence/'pond.csv',rows,False)
            table(evidence/'pond-balances.csv.gz',histories,False)
            print(key,row['status'],row.get('reason',''),round(time.perf_counter()-start,2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('states',type=Path)
    p.add_argument('--work',type=Path,default=DEFAULT/'conditioned')
    p.add_argument('--daily',type=Path,default=ROOT/'runs/g14-seasons/primary')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    a=p.parse_args()
    main(a.states,a.daily,a.work,a.evidence)
