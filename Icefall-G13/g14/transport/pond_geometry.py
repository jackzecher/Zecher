"""Apply unchanged archived observers and steady cut bounds to every pond trial."""
from pathlib import Path
import argparse
import csv
import numpy as np
from model import layout,C,F,S,REAL
from patches import mesh,digest,DEFAULT,HERE
from report import read,table,compare,parent_maps,compact,spatial
from field import inputs
from connectivity import components,near_edges
from nested import totals
from paths import measures
from survey import observe,stations
from pond_capacity import controls,profile,COEFF,network


def files(work,evidence):
    data=inputs(work.parent/'conditioned')
    protocol=read(evidence/'pond.json')
    for site in protocol['windows']:
        item=data[site['seed'],site['label'],site['radius']]
        item.update(mesh=site['mesh'],registered=True,inlet=site['raw'])
    with (evidence/'pond.csv').open() as f:
        summary=list(csv.DictReader(f))
    records=[]
    for r in summary:
        if r['status']!='integrated':
            raise ValueError('incomplete trajectory')
        path=work/(r['key']+'.json')
        t=read(path)
        if (digest(path)!=r['report'] or t['build']!=protocol['build'] or
            digest(path.with_suffix('.npz'))!=t['snapshots'] or t['snapshots']!=r['snapshot']):
            raise ValueError('snapshot or report identification')
        records.append(t)
    return data,records


def section(case,raw,base):
    head=case['cap']
    y=raw['sill']-raw['origin_z']
    water=head-y
    excess=raw['surface']*water
    draw=case['funded']
    ratio=draw/excess
    free_end=water/(1.+.5*ratio)**2
    release=raw['surface']*(water-free_end)
    inflow=case['observations'][3]['total_in']
    # Independent continuous no-recharge integration of the same rating
    # from the larger grant. This differs from the discrete S1 update.
    grant=water+draw/raw['surface']
    grant_end=grant/(1.+.5*ratio*np.sqrt(grant/water))**2
    out=dict(key=case['key'],rate=case['rate'],area=raw['surface'],sill=raw['sill'],
             width=raw['dual'],depth=water,stock=excess,draw=draw,request_ratio=ratio,
             free_depth=free_end,free_release=release,admitted=inflow,
             free_shortfall=inflow-release,grant_depth=grant,grant_end=grant_end,
             grant_release=raw['surface']*(grant-grant_end),
             sill_capacity=raw['dual']*COEFF*water**1.5)
    # Use the complete native edge, independent of subsequent subdivisions.
    legs=base.conn[base.bc==3,2:]
    if len(legs)!=2:
        raise ArithmeticError('native aperture')
    for j,(a,b) in enumerate(legs):
        if np.linalg.norm(base.x[a,:2]-base.lead[0])>1.e-9:
            a,b=b,a
        np.testing.assert_allclose(base.x[a,:2],base.lead[0],atol=1.e-10,rtol=0.)
        np.testing.assert_allclose(y,base.x[a,2],atol=1.e-10,rtol=0.)
        length=np.linalg.norm(base.x[a,:2]-base.x[b,:2])
        za,zb=base.x[[a,b],2]
        np.testing.assert_allclose(length,raw['leg_lengths'][j],atol=1.e-10,rtol=0.)
        width,q=profile(length,head,(za,zb,min(za,zb),head-min(za,zb)),None,True)
        for k,v in [('length',length),('rise',zb-za),('possible',width),('capacity',q)]:
            out[k+str(j)]=v
    out['aperture_capacity']=out['capacity0']+out['capacity1']
    return out


def check_record(case,m,original,f,book):
    key=case['key']
    adjacency=near_edges(original,m)
    omitted=np.zeros(len(m.faces),bool)
    omitted[m.boundary]=adjacency
    for j,t in enumerate(case['observations']):
        book['terrain'].append(spatial(case,t))
        state=f[f'state_{j}'].astype(REAL)
        depth=f[f'column_{j}'][:,C.Depth].astype(REAL)
        b=state[:,S.B0:].reshape(-1,2,3).sum(1)
        z=m.x[m.t,2].astype(REAL)+3.*b/m.area[:,None]
        for threshold in (0.,.001):
            r=components(m,z,depth,state[:,S.V].astype(float),adjacency,threshold)
            row=dict(key=key,at=t['at'],**r)
            book['contact'].append(row)
            if j==3 and threshold==0.:
                audit,faces=measures(m,case,f,row,~omitted[m.bc==1])
                book['paths'].append(audit)
                book['faces'].extend(faces)
        if j!=3:
            continue
        for wet in (False,True):
            for remote in (False,True):
                at=dict(key=key,wet=int(wet),remote=int(remote))
                stats,cut=network(m,z,depth,case['cap'],wet,remote,omitted)
                considered=(m.bc==1)&(~omitted if remote else True)
                out=f['face_3'][considered,F.SendV].sum()/90.
                admitted=(t['total_in']-case['observations'][2]['total_in'])/90.
                book['capacity'].append(dict(**at,**stats,offered=case['rate'],
                         at_source=t['total_in']/120.,at_source_late=admitted,exited=out))
                for k,i,l,q,width in cut:
                    book['cuts'].append(dict(**at,edge=k,tail=i,head=l,width=width,capacity=q))


def measure(work,evidence):
    controls()
    data,trials=files(work,evidence)
    knots=read(evidence/'bank-knots.json')
    book={k:[] for k in ('inlet','contact','paths','faces','capacity','cuts','stations','sections',
                        'terrain','perimeter','perimeter-faces','steps')}
    compacted={}
    cache={}
    for case in trials:
        seed,label,radius=case['seed'],case['label'],case['radius']
        item=data[seed,label,radius]
        base=mesh(work,seed,item,1,True)
        m=layout(mesh(work,seed,item,2,True))
        control=knots[str(seed)][label]
        if m.ids[m.center]!=control['donor']:
            raise ValueError('different station')
        book['inlet'].append(section(case,item['inlet'],base))
        with np.load(work/(case['key']+'.npz')) as f:
            check_record(case,m,base,f,book)
            rows=observe(m,control,case,f)
            book['sections'].extend(rows)
            book['stations'].extend(stations(rows))
            if (seed,label) in ((281115,'peakQ'),(321492,'peakCross')) and case['dt']==.05:
                inner=mesh(work,seed,data[seed,label,60],2,True)
                totals(case,inner,m,f,book['perimeter'],book['perimeter-faces'])
        row=compact(case)
        compacted[seed,label,radius,case['day'],case['dt']]=row
        cache[row['key']]=parent_maps(work,item,row)
    for (seed,label,radius,day,dt),r in compacted.items():
        if dt==.025:
            first=compacted[seed,label,radius,day,.05]
            book['steps'].append(dict(key=first['key'],repeat=r['key'],**compare(first,r,cache)))
    for name,rows in book.items():
        ext='.csv' if name in ('inlet','steps','capacity','paths') else '.csv.gz'
        dest=evidence/('pond-'+name+ext)
        table(dest,rows,False)
        if dest.stat().st_size>=150000:
            raise ArithmeticError('split before distribution')
        print(name,len(rows),dest.stat().st_size)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT/'pond')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    arg=p.parse_args()
    measure(arg.work,arg.evidence)
