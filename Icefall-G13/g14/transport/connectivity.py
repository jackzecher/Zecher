"""Shared wet-edge connectivity on moved terrain. No changes to the solver."""
from pathlib import Path
import argparse
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from field import inputs
from model import C,S,layout,REAL
from patches import DEFAULT,HERE,mesh,tags
from report import records,table


def lower_sill(a,b,c,d):
    level=np.minimum(np.maximum(a,c),np.maximum(b,d))
    k=(a-c)*(b-d)<0.
    ratio=(a[k]-c[k])/(a[k]-c[k]-b[k]+d[k])
    level[k]=np.minimum(level[k],a[k]+ratio*(b[k]-a[k]))
    return level


def near_edges(base,m):
    # Native edges incident to any of the three aperture vertices.
    outer=base.conn[base.boundary,2:]
    source=outer[base.bc[base.boundary]==3]
    near=outer[np.isin(outer,source.ravel()).any(1)]
    return tags(m.x,m.conn[m.boundary,2:],base.x[near,:2])


def components(m,ground,depth,vol,adjacent,threshold):
    i,j,_,u,v,y,z=m.faces[~m.boundary].T
    bed=lower_sill(ground[i,u],ground[i,v],ground[j,y],ground[j,z])
    low=ground.min(1)
    joint=np.minimum(depth[i]+(low[i]-bed),depth[j]+(low[j]-bed))
    ok=joint>threshold
    matrix=coo_matrix((np.ones(ok.sum()),(i[ok],j[ok])),shape=(len(low),len(low)))
    n,ids=connected_components(matrix,directed=False)
    wet=depth>threshold
    groups=np.unique(ids[wet])
    water=np.bincount(ids[wet],weights=vol[wet],minlength=n)
    total=vol.sum()
    result=dict(threshold=threshold,cells=wet.sum(),links=ok.sum(),groups=len(groups),
                stored=total,member=water.sum()/total if total else None,
                largest=water.max()/total if total else None)
    if adjacent is not None:
        k,_,bc,p,q,_,_=m.faces[m.boundary].T
        exterior=np.minimum(ground[k,p],ground[k,q])
        active=depth[k]+(low[k]-exterior)>threshold
        inlet=(bc==3)&active
        outlet=(bc==1)&active
        source_group=np.unique(ids[k[inlet]])
        touches=outlet&np.isin(ids[k],source_group)
        result.update(inlet_edges=inlet.sum(),outlet_edges=outlet.sum(),
                      reaches=touches.sum(),remote=(touches&~adjacent).sum(),
                      source=water[source_group].sum()/total if total else None)
    return result


def survey(work,evidence):
    source=inputs(work)
    rows=[]
    for case in records(work):
        if case['status']!='integrated':
            continue
        seed=case['seed']
        item=source[seed,case['label'],case['radius']]
        daily=case['day'] is not None
        m=layout(mesh(work,seed,item,case['division'],daily))
        adjacent=near_edges(mesh(work,seed,item,1,True),m) if daily else None
        with np.load(work/(case['key']+'.npz'),allow_pickle=False) as f:
            for j,o in enumerate(case['observations']):
                s=f[f'state_{j}']
                depth=f[f'column_{j}'][:,C.Depth].astype(REAL)
                cover=s[:,S.B0:].astype(REAL).reshape(-1,2,3).sum(1)
                z=m.x[m.t,2].astype(REAL)+3.*cover/m.area[:,None]
                for limit in [0.,.001]:
                    row=components(m,z,depth,s[:,S.V],adjacent,limit)
                    rows.append(dict(key=case['key'],at=o['at'],**row))
    table(evidence/'connectivity.csv.gz',rows,False)
    print(len(rows),'observations')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=DEFAULT/'conditioned')
    parser.add_argument('--evidence',type=Path,default=HERE/'evidence')
    args=parser.parse_args()
    survey(args.work,args.evidence)
