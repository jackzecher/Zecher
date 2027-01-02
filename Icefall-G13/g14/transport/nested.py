"""Reassemble the original control volume inside the independently supplied larger run."""
from pathlib import Path
from types import SimpleNamespace as NS
import argparse
import numpy as np
from field import inputs
from model import S,F,C,REAL
from patches import mesh,SEEDS,SELECTED,HERE,DEFAULT
from report import records,table,attach,MATERIAL


def bind(small,big):
    xy=small.x[:,:2]
    lookup={tuple(x):j for j,x in enumerate(big.x[:,:2])}
    if len(lookup)!=len(big.x):
        raise ValueError('ambiguous vertex')
    vertices=np.array([lookup[tuple(x)] for x in xy])
    np.testing.assert_allclose(small.x[:,2]+small.origin[2],big.x[vertices,2]+big.origin[2],
                               atol=1.e-9,rtol=0.)
    np.testing.assert_allclose(small.x[:,3],big.x[vertices,3],atol=1.e-9,rtol=0.)
    triangles={tuple(sorted(x)):j for j,x in enumerate(big.t)}
    index=np.array([triangles[tuple(sorted(x))] for x in vertices[small.t]])
    if len(np.unique(index))!=len(small.t):
        raise ValueError('duplicate matched cell')
    np.testing.assert_allclose(small.area,big.area[index],atol=1.e-9,rtol=0.)
    edges={tuple(sorted(x)):j for j,x in enumerate(big.conn[:,2:])}
    rim=small.conn[small.boundary]
    faces=np.array([edges[tuple(sorted(x))] for x in vertices[rim[:,2:]]])
    forward=big.conn[faces,0]==index[rim[:,0]]
    reverse=big.conn[faces,1]==index[rim[:,0]]
    if not np.all(forward^reverse):
        raise ValueError('ambiguous orientation')
    inside=np.zeros(len(big.t)+1,bool)
    inside[index]=True
    crossing=inside[big.conn[:,0]]^inside[big.conn[:,1]]
    np.testing.assert_array_equal(np.flatnonzero(crossing),np.sort(faces))
    return NS(index=index,faces=faces,forward=forward,shared=big.boundary[faces])


def totals(case,small,big,f,summary,edges):
    match=bind(small,big)
    xy=small.x[small.conn[small.boundary,2:],:2]
    shift=xy-small.lead[0]
    u=shift[:,0]
    d=shift[:,1]-u
    parameter=-(u*d).sum(1)/(d*d).sum(1)
    nearest=u+d*np.maximum(0.,np.minimum(1.,parameter))[:,None]
    low=np.linalg.norm(nearest,axis=1)
    ends=np.linalg.norm(shift,axis=2)
    high=ends.max(1)
    touches=ends.min(1)<1.e-9
    if touches.sum()!=2 or (touches&~small.aperture_mask).any():
        raise ValueError('unregistered inner vertex')
    supply=case['funded']
    entered=case['observations'][-1]['total_in']
    inflow=np.zeros((len(xy),3),REAL)
    outflow=np.zeros_like(inflow)
    for j,o in enumerate(case['observations']):
        face=f[f'face_{j}'][match.faces].astype(REAL)
        plus=face[:,F.SendV:F.SendG+1]
        minus=face[:,F.ReturnV:F.ReturnG+1]
        inflow+=np.where(match.forward[:,None],minus,plus)
        outflow+=np.where(match.forward[:,None],plus,minus)
        state=f[f'state_{j}'][match.index].astype(REAL)
        water=state[:,:3].sum(0)
        bed=state[:,S.B0:].reshape(-1,2,3).sum((0,2))
        delta=water+np.r_[0.,bed]
        net=inflow-outflow
        positive=np.maximum(0.,net)
        negative=np.maximum(0.,-net)
        error=inflow.sum(0)-outflow.sum(0)-delta
        scale=np.maximum.reduce([inflow.sum(0),outflow.sum(0),abs(delta)])
        row=dict(key=case['key'],at=o['at'],source=case['aperture'],
                 funded=supply,admitted=o['total_in'],cells=len(match.index),edges=len(match.faces),
                 shared=match.shared.sum())
        for name,v in [('incoming',inflow),('outgoing',outflow),('positive',positive),('negative',negative)]:
            attach(row,name,MATERIAL,v.sum(0))
            attach(row,name+'_legs',MATERIAL,v[small.aperture_mask].sum(0))
            attach(row,name+'_touch',MATERIAL,v[touches].sum(0))
            attach(row,name+'_external',MATERIAL,v[match.shared].sum(0))
        if positive[:,0].sum():
            row['net_lower']=positive[:,0]@low/positive[:,0].sum()
            row['net_upper']=positive[:,0]@high/positive[:,0].sum()
        attach(row,'stored',MATERIAL,water)
        attach(row,'ground',MATERIAL[1:],bed)
        attach(row,'residual',MATERIAL,error)
        attach(row,'throughput',MATERIAL,scale)
        summary.append(row)
    for k,e in enumerate(xy):
        row=dict(key=case['key'],at=180,face=k,source_leg=int(small.aperture_mask[k]),
                 touches=int(touches[k]),shared=int(match.shared[k]),ax=e[0,0],ay=e[0,1],
                 bx=e[1,0],by=e[1,1],nearest=low[k],farthest=high[k])
        attach(row,'in',MATERIAL,inflow[k])
        attach(row,'out',MATERIAL,outflow[k])
        edges.append(row)


def report(work,evidence):
    data=inputs(work)
    trials={r['key']:r for r in records(work)}
    summary=[]
    edges=[]
    pairs=[]
    for seed in SEEDS:
        for label in SELECTED:
            base=trials[f'{seed}-{label}-day268-d2-50-primary']
            outer=trials[f'{seed}-{label}-day268-d2-50-outer']
            pairs.append(dict(seed=seed,label=label,primary=base['status'],outer=outer['status']))
            if 'integrated' not in (base['status'],outer['status']):
                continue
            if not data[seed,label,60]['registered']:
                raise ValueError('no reference vertex')
            inner=mesh(work,seed,data[seed,label,60],2,True)
            for case in (base,outer):
                if case['status']!='integrated':
                    continue
                big=mesh(work,seed,data[seed,label,case['radius']],2,True)
                with np.load(work/(case['key']+'.npz')) as f:
                    totals(case,inner,big,f,summary,edges)
    table(evidence/'perimeter.csv',summary,False)
    table(evidence/'perimeter-faces.csv.gz',edges,False)
    print(pairs)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT/'conditioned')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    args=p.parse_args()
    report(args.work,args.evidence)
