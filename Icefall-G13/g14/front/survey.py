"""Independent observers for every completed trial and the original pond partition."""
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace as NS
import resource
import numpy as np
from build import *
import field
from field import TIMES,INPUT,terrain,recover
from contact import topology,profiles,graph,reaches,value
from facets import subdivision,integral,split,ZERO
from measure import combined
import locality
from reconcile import metrics,historical,split as publish
from scales import part,original_edges,difference
from donors import banks,axis
from witness import OLD,free,recover_old


def occupancy(m,r,j):
    """Independent geometric integration at shutoff, with a second depth test."""
    h=r.node[j,:,N.Depth]
    dirs=reaches(m,r,j)
    ref=r.tri[j]
    error=np.zeros(3)
    above=np.zeros(2)
    for k,tri in enumerate(m.t):
        local=h[tri]
        z=m.x[tri,2].astype(REAL)
        if not np.any(local):
            continue
        d=np.zeros((3,3),REAL)
        for i,p in enumerate(tri):
            for l,q in enumerate(tri):
                if i!=l:
                    d[i,l]=dirs[p,q]
        if d.sum()==6.:
            total=local.sum()
            potential=(total*z.sum()+z@local+.5*(total*total+local@local))/12.
            a=np.array([1.,total/3.,potential])
            b=part(1.,local,.001)
        else:
            pieces=subdivision(local,d)
            a=integral(pieces,z)[[0,2,1]]
            higher=[]
            for poly,level in pieces:
                if level==ZERO:
                    continue
                middle,_=split(poly,tuple(x-.001 for x in level))
                if len(middle)>=3:
                    higher.append((middle,level))
            b=integral(higher,z)[[0,2]]
        actual=ref[k,[T.AreaWet,T.Stored,T.Potential]]
        error=np.maximum(error,abs(a*m.area[k]-actual))
        above+=np.asarray(b)*m.area[k]
    return dict(area_mm=above[0],volume_mm=above[1],polygon_error=error[0],
                volume_error=error[1],potential_error=error[2])


def station(c,m,r,lookup):
    d=c['division']
    ids,along=axis(m,d)
    across=np.array([-along[1],along[0]])
    origin=c['old'].replace('-d'+str(d)+'-','-d2-').replace('-25-','-50-')
    out=[]
    for j,t in enumerate(TIMES):
        f=reaches(m,r,j)
        for fraction in (0.,.25,.5,.75):
            p=min(int(fraction*d),d-1)
            u=REAL(fraction*d-p)
            a,b=ids[p:p+2]
            z=m.x[a,2]*(1.-u)+m.x[b,2]*u
            h,v=value(r.node[j],f,a,b,u)
            row=dict(key=c['key'],at=t,station=fraction,donor=m.parent.ids[ids[0]],z=z,
                     depth=h,wet=int(h>0.),mm=int(h>.001))
            out.append(row)
            if h:
                row.update(stage=z+h,along=v@along,lateral=v@across,unit_q=h*(v@along),log_depth=np.log10(h))
            if not fraction:
                continue
            stations=lookup[origin,fraction]
            np.testing.assert_allclose(z,[float(v['old_axis']) for v in stations],atol=1.e-8,rtol=1.e-9)
            covered=all(int(v['complete']) for v in stations)
            row.update(source=origin,complete=int(covered))
            if covered:
                bank=min(float(v['old_bank']) for v in stations)
                crest=min(float(v['old_crest']) for v in stations)
                datum=float(stations[0]['datum'])
                row.update(datum=datum,bank=bank,crest=crest,original_gap=datum-bank,
                           historical_open=int(datum-bank>.05))
                if h:
                    row.update(gap=z+h-bank,passage=z+h-crest,exposed=int(z+h-bank>.05),
                               over_crest=int(z+h-crest>.05))
    return out


def fixed(c,m,r,j,g):
    inside,sign=recover_old(m)
    ids=np.flatnonzero(sign)
    exterior=m.boundary&inside[m.conn[:,2]]
    e=r.edge[j]
    signed=e[:,E.LeftToRight]-e[:,E.RightToLeft]
    net=sign@signed
    prior=r.tri[j-1,inside,T.Stored].sum() if j else 0.
    stored=r.tri[j,inside,T.Stored].sum()
    required=prior-stored-signed[exterior].sum()
    residual=r.tri[j,inside,T.VolumeResidual].sum()
    np.testing.assert_allclose(required-net,residual,atol=1.e-12,rtol=1.e-12)
    duration=TIMES[j]-(TIMES[j-1] if j else 0.)
    row=dict(key=c['key'],at=TIMES[j],duration=duration,inside=inside.sum(),cut=len(ids),
             stored=stored,change=stored-prior,inlet=e[exterior,E.RightToLeft].sum(),
             out=e[exterior,E.LeftToRight].sum(),need=required/duration,discharge=net/duration,
             discrepancy=residual/duration,now=sign@e[:,E.FluxNow],
             wetted=(g.width[ids]>0.).sum(),width=g.width[ids].sum(),
             area=g.area[ids].sum(),critical=g.critical[ids].sum(),actual=g.actual[ids].sum())
    segments=[]
    for k in ids:
        segments.append(dict(key=c['key'],at=TIMES[j],edge=k,sign=sign[k],
                             through=sign[k]*signed[k]/duration,now=sign[k]*e[k,E.FluxNow],
                             width=g.width[k],area=g.area[k],critical=g.critical[k],actual=g.actual[k]))
    return row,segments


def aggregate(m,r,j,c,exit_map):
    t=r.tri[j]
    d=c['division']**2
    p=len(m.parent.t)
    volume=t[:,T.Stored].reshape(p,d).sum(1)
    old=r.tri[j-1,:,T.Stored].reshape(p,d).sum(1) if j else 0.
    boundary=r.edge[:j+1,m.boundary,E.LeftToRight].sum(0)@exit_map.T
    l,h=m.conn[:,2:].T
    keep=m.boundary|(l//d!=h//d)
    f=r.edge[j,:,E.LeftToRight]
    b=r.edge[j,:,E.RightToLeft]
    got=np.zeros(p,REAL); sent=np.zeros(p,REAL)
    np.add.at(got,l[keep]//d,b[keep])
    np.add.at(sent,l[keep]//d,f[keep])
    inner=keep&~m.boundary
    np.add.at(got,h[inner]//d,f[inner])
    np.add.at(sent,h[inner]//d,b[inner])
    residual=got-sent-volume+old
    scale=np.maximum(np.maximum(got,sent),abs(volume-old))
    np.testing.assert_allclose(residual,t[:,T.VolumeResidual].reshape(p,d).sum(1),atol=1.e-11,rtol=1.e-11)
    return NS(entry=c,at=TIMES[j],volume=volume,exits=boundary,admitted=r.book[:j+1,B.Admitted].sum(),
              report=dict(key=c['key'],at=TIMES[j],wet=t[:,T.AreaWet].sum(),
                          volume=volume.sum(),area_mm=None,sum_abs=abs(residual).sum(),
                          sum_scale=scale.sum(),maximum=abs(residual).max(),
                          at_max=int(abs(residual).argmax()),signed=residual.sum()))


def analyze(c,m,r,ref,baseline,history,bank):
    key=c['key']
    d=combined(r,ref['floor'])
    d.update(cap=c['cap'],rate=c['rate'],free=free(m),day=c['day'],role=c['role'],
             dt=c['dt'],division=c['division'],radius=c['radius'],upstream=c['upstream'])
    d.update(occupancy(m,r,3))
    output=NS(cuts=[],thresholds=[],book=[],aggregate=[],fixed=[],segments=[],extremes=[])
    previous=locality.shares(m,r,-1)
    output.stations=station(c,m,r,bank)
    exterior=original_edges(m,c['division'])
    for j,t in enumerate(TIMES):
        book=metrics(c,m,r,j,ref)
        current=locality.shares(m,r,j)
        motion=locality.shift(m,r,j,previous,current)
        previous=current
        output.extremes.extend(locality.inspect(m,r,j,book,ref['floor'],motion))
        g=profiles(m,r,j)
        book.update(trace_pressure=g.pressure,trace_discharge=g.discharge,trace_impulse=g.impulse)
        output.book.append(book)
        native=aggregate(m,r,j,c,exterior)
        if j==3:
            native.report.update(area_mm=d['area_mm'],volume_mm=d['volume_mm'])
        output.aggregate.append(native)
        for suffix,threshold in [('',0.),('_mm',.001)]:
            wet=topology(m,r,j,threshold)
            output.thresholds.append(dict(key=key,at=t,**wet.statistics))
            if j==3:
                d.update({'links_'+s+suffix:v for s,v in wet.statistics.items()
                          if s in ['remote','groups','multiple','reaches']})
                if threshold==0.:
                    for kind in ('critical','actual'):
                        values,cut=graph(m,g,wet,kind)
                        d.update({kind+'_'+s:v for s,v in values.items()})
                        for part_id,l,k,cap,w in cut:
                            edge,side,_,_,_=g.groups[part_id]
                            output.cuts.append(dict(key=key,kind=kind,part=part_id,edge=edge,
                                                    corner=side,tail=l,head=k,capacity=cap,width=w))
        if key in [OLD,OLD.replace('-50-','-25-')]:
            interval,segments=fixed(c,m,r,j,g)
            inside,_=recover_old(m)
            interval.update(motion=motion[inside].sum()/interval['duration'])
            output.fixed.append(interval)
            output.segments.extend(segments)
    at=output.book[3]
    d.update(wet=at['FinalWet'],stored=at['FinalV'],exported=sum(t['Exported'] for t in output.book[:4]),
             remote=sum(t['remote_out'] for t in output.book[:4]),late_in=at['Admitted']/90.,
             late_out=at['Exported']/90.,late_remote=at['remote_out']/90.,exit_trace=at['remote_measured'])
    assert d['actual_bound']<=d['critical_bound']*(1.+1.e-11)+1.e-12
    assert d['links_remote_mm']<=d['links_remote']
    assert d['links_remote'] or not d['critical_bound']
    if c['old'] in history:
        old=history[c['old']]
        np.testing.assert_allclose([old['cap'],old['rate']],[m.head,c['rate']],rtol=1.e-9)
        d.update({'old_'+s:v for s,v in old.items()})
    if c['role']=='ordinary':
        fixed_bed=history.get(c['old'].replace('-primary','-fixed'))
        if fixed_bed:
            d.update({'fixed_'+s:v for s,v in fixed_bed.items()})
    if key in baseline:
        old=baseline[key]
        for name in ('Admitted','Exported','wet','stored','links_remote','links_remote_mm',
                     'physical_failed','physical_active','physical_sum','physical_scale',
                     'physical_impulse_sum','physical_impulse_scale','PositiveDefect','late_remote',
                     'critical_bound','actual_bound'):
            d['join_'+name]=old[name]
    output.summary=dict(key=key,**d)
    return output


def pairs(trials):
    from itertools import combinations
    output=[]
    for x,y in combinations(sorted(trials,key=lambda k:(k[0],-k[1])),2):
        if x[0]==y[0]:
            kind='time'
        elif x[1]==y[1] and x[0]*2==y[0]:
            kind='grid'
        elif (2,.05) in (x,y):
            kind='both'
            if x!=(2,.05):
                x,y=y,x
        else:
            continue
        for a,b in zip(trials[x],trials[y],strict=True):
            if a.at!=120.:
                a.report['area_mm']=b.report['area_mm']=0.
            row=difference(a,b,kind)
            if a.at!=120.:
                row['area_mm']=None
            output.append(row)
    return output


def run(evidence,work,inputs):
    ref=read(evidence/'matrix.json')
    manifest=read(evidence/'manifest.json')
    assert manifest['matrix']==signature(evidence/'matrix.json')
    old_file=BASE/'evidence/summary.csv.gz'
    baseline={v['key']:v for v in rows(old_file)}
    history,hist=historical()
    sources,lookup=banks()
    inventory={name:[] for name in ['steps','arrivals','cuts','thresholds','book','native','fixed',
                                     'segments','stations','extremes','summary','pairs']}
    comparisons={}
    for c,item in zip(ref['cases'],manifest['records'],strict=True):
        key=c['key']
        assert key==item['key']
        if 'snapshot' not in item:
            continue
        m=terrain(c,inputs)
        r=recover(item,work)
        x=analyze(c,m,r,ref,baseline,history,lookup)
        report=work/(key+'.json')
        if 'observer' in item:
            assert signature(report)==item['observer']
            data=read(report)
            for name in ['steps','arrivals']:
                inventory[name].extend(data[name])
        inventory['summary'].append(x.summary)
        for name in ['cuts','thresholds','book','fixed','segments','stations','extremes']:
            inventory[name].extend(getattr(x,name))
        inventory['native'].extend(a.report for a in x.aggregate)
        if c['role']=='pond' and c['radius']==60:
            parent=(c['mesh'],c['upstream'],c['day'])
            comparisons.setdefault(parent,{})[(c['division'],c['dt'])]=x.aggregate
        print(len(inventory['summary']),key,x.summary['links_remote'],x.summary['links_remote_mm'],
              'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
    for q in comparisons.values():
        inventory['pairs'].extend(pairs(q))
    for name,records in inventory.items():
        if not records:
            continue
        count=dict(cuts=2600,book=65,steps=100,stations=700,summary=95,extremes=300).get(name)
        if count is not None:
            publish(evidence,name,records,count)
        else:
            table(evidence/(name+'.csv.gz'),records)
    emit(evidence/'survey.json',dict(manifest=signature(evidence/'manifest.json'),old=signature(old_file),
         sources={k:signature(HERE/k) for k in ('survey.py','contact.py','facets.py','locality.py')},
         counts={k:len(v) for k,v in inventory.items()},historical={**hist,**sources},
         reports={p.name:signature(p) for p in sorted(evidence.glob('*.csv.gz'))
                  if p.name not in ref['controls'] and p.name!='recession.csv.gz'},
         prior={k:signature(BASE/k) for k in ('witness.py','reconcile.py','donors.py','scales.py')}))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=OUT)
    p.add_argument('--work',type=Path,default=WORK)
    p.add_argument('--inputs',type=Path,default=INPUT)
    args=p.parse_args()
    run(args.evidence,args.work,args.inputs)
