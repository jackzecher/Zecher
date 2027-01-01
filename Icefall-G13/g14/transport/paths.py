"""Minimum water and gravitational energy for instantaneous wet contact."""
from pathlib import Path
import argparse
import csv
import gzip
import heapq
import numpy as np
from scipy.optimize import brentq
from model import S,C,F,layout,REAL
from patches import DEFAULT,HERE,mesh
from field import inputs
from connectivity import lower_sill,near_edges
from report import table,records


def moments(z,area,level):
    """Wet area, volume, integrated half squared depth. Sorted corner levels."""
    a,b,c=z.T
    H=np.broadcast_to(level,a.shape)
    wet=H>a
    field=np.zeros((3,len(a)),REAL)
    w,v,j=field
    # Similar triangle cut below the middle corner.
    k=wet&(H<=b)
    d=H[k]-a[k]
    w[k]=area[k]*(d/(b[k]-a[k]))*(d/(c[k]-a[k]))
    v[k]=w[k]*d/3.
    j[k]=w[k]*d*d/12.
    # Wet quadrilateral above the middle corner. Split into two triangles.
    k=(H>b)&(H<c)
    d=H[k]-a[k]
    e=H[k]-b[k]
    f=e/(c[k]-b[k])
    w1=area[k]*f
    w2=area[k]*(1.-f)*d/(c[k]-a[k])
    w[k]=w1+w2
    v[k]=(w1*(d+e)+w2*d)/3.
    j[k]=(w1*(d*d+d*e+e*e)+w2*d*d)/12.
    # Complete triangle.
    k=wet&(H>=c)
    x=H[k,None]-z[k]
    p=x.sum(1)
    w[k]=area[k]
    v[k]=area[k]*p/3.
    j[k]=area[k]*(p*p+(x*x).sum(1))/24.
    return field


def energy(z,area,level,target):
    # Direct integral avoids subtraction of nearly equal potentials.
    cost=np.zeros(len(z),REAL)
    a,b,c=z.T
    for left,right in [(a,b),(b,c),(c,target)]:
        lo=np.maximum(left,level)
        hi=np.minimum(right,target)
        k=lo<hi
        delta=(hi[k]-lo[k])/2.
        for sign in (-1.,1.):
            p=lo[k]+delta*(1.+sign/np.sqrt(REAL(3.)))
            cost[k]+=delta*(p-level)*moments(z[k],area[k],p)[0]
    return cost


def graph(m,ground):
    # Local edge number indexes its first corner in the outward circuit.
    left,right,mode,a,b,c,d=m.faces.T
    index=np.empty(m.t.shape,'i4')
    edges=np.arange(len(left))
    index[left,a]=edges
    inner=right>=0
    index[right[inner],d[inner]]=edges[inner]
    if not np.all(np.bincount(index.ravel())==1+inner):
        raise ValueError('incidence')
    first=ground[left,a]
    last=ground[left,b]
    low=np.minimum(first,last)
    low[inner]=lower_sill(first[inner],last[inner],ground[right[inner],c[inner]],
                          ground[right[inner],d[inner]])
    ij=index.ravel()
    ik=np.roll(index,1,axis=1).ravel()
    return ij,ik,np.maximum(low[ij],low[ik])


def distances(m,ij,ik,cost):
    paths=[[] for j in range(len(m.bc))]
    for a,b,d in zip(ij,ik,cost):
        paths[a].append((b,d))
        paths[b].append((a,d))
    starts=np.flatnonzero(m.bc==3)
    heap=[(REAL(0.),k) for k in starts]
    found=np.full(len(m.bc),np.inf,REAL)
    found[starts]=0.
    while heap:
        v,i=heapq.heappop(heap)
        if v>found[i]:
            continue
        for j,d in paths[i]:
            if v+d<found[j]:
                found[j]=v+d
                heapq.heappush(heap,(v+d,j))
    return found


def higher(value,budget):
    return value-budget>1.e-10+1.e-11*abs(budget)


def measures(m,row,f,expected,remote):
    state=f['state_3'].astype(REAL)
    column=f['column_3'].astype(REAL)
    area=m.area.astype(REAL)
    cover=state[:,S.B0:].reshape(-1,2,3).sum(1)
    ground=m.x[m.t,2].astype(REAL)+3.*cover/area[:,None]
    z=np.sort(ground,axis=1)
    stored=state[:,S.V].sum()
    admitted=row['observations'][3]['total_in']
    depth=column[:,C.Depth]
    if stored<=0.:
        raise ValueError('empty patch')
    def difference(H):
        return float(moments(z,area,H)[1].sum()-stored)
    level=REAL(brentq(difference,float(z.min()-1.),
                      float(z.max()+1.+stored/area.sum()),xtol=1.e-13))
    _,equilibrium,J=moments(z,area,level)
    # The dual bound holds for any common level, also at a numerical root.
    potential=column[:,C.WaterP].sum()-level*stored+J.sum()
    kinetic=column[:,C.Kinetic].sum()
    budget=potential+kinetic
    if potential< -1.e-10 or budget<0.:
        raise ArithmeticError('negative rearrangement energy')
    ij,ik,target=graph(m,ground)
    heights=z.repeat(3,axis=0)
    areas=area.repeat(3)
    _,water,square=moments(heights,areas,target)
    cost=energy(heights,areas,level,target)
    direct=np.where(target>level,water*(target-level)-square+J.repeat(3),0.)
    np.testing.assert_allclose(cost,direct,rtol=1.e-11,atol=1.e-11)
    active=depth.repeat(3)>(target-heights[:,0])
    choices=m.bc==1
    actual=np.isfinite(distances(m,ij,ik,np.where(active,0.,np.inf)))[choices]
    volume=distances(m,ij,ik,water)[choices]
    work=distances(m,ij,ik,cost)[choices]
    if actual.sum()!=int(expected['reaches']) or (actual&remote).sum()!=int(expected['remote']):
        raise ValueError('instantaneous component mismatch')
    case=expected['key']
    if not (np.isfinite(volume).all() and np.isfinite(work).all()):
        raise ValueError('geometrically disconnected domain')
    dry=higher(volume,stored)
    empty=higher(volume,admitted)
    low=higher(work,budget)
    if (actual&(dry|empty|low)).any() or (empty&~dry).any():
        raise ArithmeticError('bound excludes a wet path')
    out=f['face_3'][choices,F.SendV]
    ids=np.flatnonzero(choices)
    excess=volume-stored
    work_excess=work-budget
    result=dict(key=case,level=level,equilibrium_residual=equilibrium.sum()-stored,
                stored=stored,admitted=admitted,available_potential=potential,kinetic=kinetic,
                energy_budget=budget,max_quadrature_difference=abs(direct-cost).max(),
                other=len(volume),remote=remote.sum(),observed=actual.sum(),
                observed_remote=(remote&actual).sum(),minimum=volume.min(),
                remote_minimum=volume[remote].min(),energy_minimum=work.min(),
                remote_energy_minimum=work[remote].min(),out=out.sum())
    for name,mask in [('disconnected',~actual),('stored',dry),('admitted',empty),
                      ('energy',low),('either',low|dry)]:
        result[name+'_excluded']=mask.sum()
        result[name+'_excluded_remote']=(mask&remote).sum()
        result[name+'_out']=out[mask].sum()
    detail=[dict(key=case,edge=k,remote=int(remote[i]),observed=int(actual[i]),
                 out=out[i],volume=volume[i],energy=work[i],excess=excess[i],
                 energy_excess=work_excess[i],past_dose=int(empty[i]))
            for i,k in enumerate(ids)]
    return result,detail


def study(work,evidence):
    source=inputs(work)
    with gzip.open(evidence/'connectivity.csv.gz','rt') as f:
        checks={r['key']:r for r in csv.DictReader(f)
                if float(r['at'])==120. and float(r['threshold'])==0.}
    summaries=[]
    faces=[]
    for row in records(work):
        if row['status']!='integrated' or row['day'] is None:
            continue
        seed=row['seed']
        item=source[seed,row['label'],row['radius']]
        base=mesh(work,seed,item,1,True)
        m=layout(mesh(work,seed,item,row['division'],True))
        remote=~near_edges(base,m)[m.bc[m.boundary]==1]
        with np.load(work/(row['key']+'.npz')) as f:
            result,detail=measures(m,row,f,checks[row['key']],remote)
        summaries.append(result)
        faces.extend(detail)
    table(evidence/'paths.csv',summaries,False)
    for i,start in enumerate(range(0,len(faces),1200),1):
        table(evidence/f'path-faces-{i:02}.csv.gz',faces[start:start+1200],False)
    print(len(summaries),'trajectories and',len(faces),'candidate exits')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT/'conditioned')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    args=p.parse_args()
    study(args.work,args.evidence)
