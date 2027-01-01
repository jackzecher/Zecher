"""Conservative control volumes compared with independently integrated edge traces."""
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace as NS
import resource
import numpy as np
from field import terrain,recover,SOURCE,TIMES
from model import B,N,T,E,G,REAL,EVIDENCE,WORK,HERE,INPUT,OTHER,read,rows,table,signature,emit
from measure import combined,audit,errors
from witness import OLD,section,graph,contact,fixed,free


def historical():
    records={}
    sources={}
    def data(name):
        sources[name]=signature(SOURCE/name)
        return rows(SOURCE/name)
    for name in ['pond.csv','conditioned-281115.csv','conditioned-321492.csv']:
        for d in data(name):
            if d['status']=='integrated':
                records[d['key']]={k:float(d[k]) for k in
                                   ['admitted','out_water','wet_120','out_share_120','rate','cap']
                                   if d[k]}
    for name in ['connectivity.csv.gz','pond-contact.csv.gz']:
        for d in data(name):
            if float(d['at'])==120 and d['key'] in records:
                q=records[d['key']]
                if float(d['threshold'])==.001:
                    q['remote_mm']=int(d['remote']) if d['remote'] else None
                if float(d['threshold'])==0.:
                    q['remote']=int(d['remote']) if d['remote'] else None
                    q['stored']=float(d['stored'])
    for name in ['pond-ordinary.csv','pond-capacity.csv']:
        for d in data(name):
            if d['key'] in records and d['remote']==d['wet']=='1':
                q=records[d['key']]
                q['bound']=float(d['bound'])
                q['exited']=float(d['exited'])
                q['inflow']=float(d['at_source_late'])
    sources['pond-cuts.csv.gz']=signature(SOURCE/'pond-cuts.csv.gz')
    return records,sources


def ledgers(m,r,j):
    a=r.node[j]
    t=r.tri[j]
    e=r.edge[j]
    l,h=m.conn[:,2:].T
    old=r.node[j-1] if j else np.zeros_like(a)
    prior=r.tri[j-1] if j else np.zeros_like(t)
    net=e[:,E.LeftToRight]-e[:,E.RightToLeft]
    impulse=e[:,E.NormalX:E.NormalY+1]
    term=np.column_stack((net,impulse))
    dual=np.zeros((len(t),3),REAL)
    np.add.at(dual,l,-term)
    np.add.at(dual,h[h>=0],term[h>=0])
    residual=a[:,N.WaterIn]-a[:,N.WaterOut]-a[:,N.Volume]+old[:,N.Volume]
    v=sum(a[:,k:k+2] for k in [N.FluxX,N.PressureX,N.ReactionX,N.WallX,N.InputX,N.ResistanceX])
    v-=a[:,N.Px:N.Py+1]-old[:,N.Px:N.Py+1]
    force=t[:,T.SlopeX:T.SlopeY+1]+t[:,T.FrictionX:T.FrictionY+1]
    missed=dual[:,1:]+force-(t[:,T.MomX:T.MomY+1]-prior[:,T.MomX:T.MomY+1])
    zero=dual[:,0]-(t[:,T.Stored]-prior[:,T.Stored])
    for actual,expected in [(residual,a[:,N.WaterResidual]),(v,a[:,N.XResidual:N.YResidual+1]),
                            (zero,t[:,T.VolumeResidual]),(missed,t[:,T.MomentumResidualX:T.MomentumResidualY+1])]:
        np.testing.assert_allclose(actual,expected,atol=3.e-11,rtol=1.e-11)
    exterior=m.bc!=0
    incoming=e[exterior,E.RightToLeft].sum()
    out=e[exterior,E.LeftToRight].sum()
    b=r.budgets[j]
    np.testing.assert_allclose([incoming,out],[b['Admitted'],b['Exported']],atol=1.e-12,rtol=1.e-12)
    np.testing.assert_allclose(e[:,E.WorkIn].sum(),b['EntryWork'],atol=1.e-11,rtol=1.e-12)
    np.testing.assert_allclose(e[:,E.WorkOut].sum(),b['ExitWork'],atol=1.e-11,rtol=1.e-12)
    return dict(physical_x=missed[:,0].sum(),physical_y=missed[:,1].sum(),
                vertex_x=v[:,0].sum(),vertex_y=v[:,1].sum(),
                terminal_incoming=incoming,terminal_out=out)


def metrics(c,m,r,j,ref):
    t=r.tri[j]
    a=r.node[j]
    e=r.edge[j]
    b=r.budgets[j]
    stats=audit(r,j,ref['floor'])
    stats.update(ledgers(m,r,j))
    # Distinguish failures at interior triangles, away from the pressure boundary.
    outer=np.zeros(len(t),bool)
    outer[m.conn[m.boundary,2]]=True
    for name,(x,scale) in errors(a,t).items():
        if not name.startswith('physical'):
            continue
        test=x>.001*scale+ref['floor'][name]
        key=name+'_int'
        stats[key+'_failed']=(test&~outer).sum()
        stats[key+'_active']=((scale>0.)&~outer).sum()
        stats[key+'_sum']=x[~outer].sum()
        stats[key+'_scale']=scale[~outer].sum()
        if name=='physical_impulse':
            stats['all_stationary_failed']=(x>.001*scale+ref['all_still_impulse']).sum()
        k=int(x.argmax())
        stats[name+'_id']=k
        stats[name+'_denominator']=scale[k]
        if name=='physical':
            stats[name+'_sign']=t[k,T.VolumeResidual]
        else:
            stats[name+'_x_at_max']=t[k,T.MomentumResidualX]
            stats[name+'_y_at_max']=t[k,T.MomentumResidualY]
    eta=m.x[:,2]+a[:,N.Depth]
    head=eta+(a[:,N.Ux]**2+a[:,N.Uy]**2)/(2.*G)
    v=a[:,N.Volume]
    positive=v>0.
    if positive.any():
        stats['highest_above']=(head[positive]-m.head).max()
        stats['min_log_volume']=np.log10(v[positive].min())
        stats['min_log_height']=np.log10(a[positive,N.Depth].min())
    stats['excess_volume']=v[head>m.head].sum()
    stats['excess_energy']=v@np.maximum(head-m.head,0.)
    stats['wet_vertices']=positive.sum()
    stats['film_vertices']=((a[:,N.Depth]<=1.e-3)&positive).sum()
    stats['film_volume']=v[a[:,N.Depth]<=1.e-3].sum()
    stats['remote_out']=e[m.boundary&~m.adjacent,E.LeftToRight].sum()
    stats['same_legs']=e[m.bc==3,E.LeftToRight].sum()
    stats['remote_touched']=(e[m.boundary&~m.adjacent,E.LeftToRight]>0.).sum()
    stats['remote_measured']=e[m.boundary&~m.adjacent,E.FluxNow].sum()
    if 'min_log_height' not in stats:
        stats.update(min_log_height=None,min_log_volume=None,highest_above=None)
    return dict(key=c['key'],at=r.times[j],**stats,**b)


def summary(c,m,r,ref,history,book):
    d=combined(r,ref['floor'])
    d.update(cap=c['cap'],rate=c['rate'],free=free(m),day=c['day'],role=c['role'],
             dt=c['dt'],division=c['division'],radius=c['radius'],upstream=c['upstream'])
    # All cut and footprint diagnostics are at the registered end of the pulse.
    shut=book[3]
    d.update(stored=shut['FinalV'],wet=shut['FinalWet'],volume_above=shut['excess_volume'],
             exported=sum(q['Exported'] for q in book[:4]),remote=sum(q['remote_out'] for q in book[:4]),
             late_in=shut['Admitted']/90.,late_out=shut['Exported']/90.,
             late_remote=shut['remote_out']/90.,exit_trace=shut['remote_measured'])
    if d['Admitted']>d['free']*120.+1.e-10:
        raise ArithmeticError('exceeded free capacity')
    s=section(m,r,3)
    cuts=[]
    for name in ['critical','actual']:
        net=graph(m,s,name)
        for k in ['bound','flow','paths','positive','cut_count','cut_length','entry','exit']:
            d[name+'_'+k]=getattr(net,k)
        for k,i,j,q,w in net.cut:
            cuts.append(dict(key=c['key'],kind=name,edge=k,tail=i,head=j,capacity=q,
                             width=w,area=s.area[k],flux=r.edge[3,k,E.FluxNow]))
    if d['actual_bound']>d['critical_bound']*(1.+1.e-12)+1.e-12:
        raise ArithmeticError('network depth bound')
    levels=[]
    for j,t in enumerate(TIMES):
        for k,threshold in [('',0.),('_mm',.001)]:
            obs=contact(m,r,j,threshold)
            levels.append(dict(key=c['key'],at=t,**obs))
            if j==3:
                for item in ['remote','source','groups','reaches']:
                    d['links_'+item+k]=obs[item]
    if (not d['links_remote'] and d['critical_bound']) or d['links_remote_mm']>d['links_remote']:
        raise ArithmeticError('mismatched wet connections')
    old=history.get(c['old'])
    if old:
        np.testing.assert_allclose([old['cap'],old['rate']],[m.head,c['rate']],rtol=1.e-9)
        d.update({'old_'+k:v for k,v in old.items()})
    # Direct fixed-bed counterparts exist for a subset of the ordinary cases.
    if c['role']=='ordinary':
        other=history.get(c['old'].replace('-primary','-fixed'))
        if other:
            d.update({'fixed_'+k:v for k,v in other.items()})
    return dict(key=c['key'],**d),cuts,levels


def split(folder,name,records,n):
    for i in range(0,len(records),n):
        table(folder/f'{name}-{i//n+1:02d}.csv.gz',records[i:i+n])


def inspect(evidence,work,inputs):
    ref=read(evidence/'matrix.json')
    manifest=read(evidence/'manifest.json')
    if manifest['matrix']!=signature(evidence/'matrix.json'):
        raise ValueError('mismatched experiment')
    history,sources=historical()
    summaries=[]
    periods=[]
    cuts=[]
    levels=[]
    wedge=[]
    edges=[]
    for c,row in zip(ref['cases'],manifest['records'],strict=True):
        assert c['key']==row['key']
        if 'snapshot' not in row:
            continue
        m=terrain(c,inputs)
        r=recover(row,work)
        book=[metrics(c,m,r,j,ref) for j in range(len(TIMES))]
        periods.extend(book)
        report,graphcuts,thresholds=summary(c,m,r,ref,history,book)
        summaries.append(report)
        cuts.extend(graphcuts)
        levels.extend(thresholds)
        if c['old'] in [OLD,OLD.replace('-50-','-25-')]:
            observations,faces=fixed(m,r)
            wedge.extend(dict(key=c['key'],**a) for a in observations)
            edges.extend(dict(key=c['key'],**a) for a in faces)
    table(evidence/'summary.csv.gz',summaries)
    split(evidence,'intervals',periods,75)
    split(evidence,'cuts',cuts,2500)
    table(evidence/'thresholds.csv.gz',levels)
    table(evidence/'partition.csv',wedge)
    table(evidence/'partition-edges.csv.gz',edges)
    code={k:signature(HERE/k) for k in ['reconcile.py','witness.py','../transport/pond_capacity.py']}
    emit(evidence/'observer.json',dict(inputs=sources,source=code,
                                        manifest=signature(evidence/'manifest.json')))
    print(len(summaries),'trials',len(periods),'intervals',len(cuts),'cut edges',
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'peak KiB')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,default=INPUT)
    p.add_argument('--evidence',type=Path,default=EVIDENCE)
    p.add_argument('--work',type=Path,default=WORK)
    opts=p.parse_args()
    inspect(opts.evidence,opts.work,opts.inputs)
