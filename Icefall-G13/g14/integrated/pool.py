"""Combine one spill node per terrain depression with every dry control volume."""
from pathlib import Path
from types import SimpleNamespace as NS
import sys, numpy as np
from numba import njit
HOME=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(HOME/'g14/lakes'))
from census import geometry,parts
from daily import spill

@njit(cache=True)
def partitions(order,rec,labels):
    """First impoundment reached from every vertex. Ocean returns belong to -1."""
    group=labels.copy()
    for i in order[::-1]:
        if group[i]<0:group[i]=group[rec[i]]
    return group

def topology(m,mesh,surface):
    p,nb,span,tri=mesh.p,mesh.nb,mesh.span,mesh.tri
    wet=(m.stage>surface)&~m.sea
    n=len(wet)
    def around(i):return nb[p[i]:p[i+1]]
    pools=sorted(parts(np.flatnonzero(wet),around),key=lambda x:x[0])
    count=len(pools)
    members=np.full(n,-1,np.int32)
    level=np.zeros(count)
    width=np.zeros(count)
    lowest=np.zeros(count)
    sill=np.empty(count,np.int32)
    old=np.empty(count)
    exits=np.empty(count,np.int32)
    meanpet=np.empty(count)
    for k,ids in enumerate(pools):
        members[ids]=k
        if np.ptp(m.stage[ids])>0.:raise ValueError('non-horizontal fill')
        level[k]=m.stage[ids[0]]
        lowest[k]=surface[ids].min()
        old[k]=m.volume[ids].sum()
        meanpet[k]=np.average(m.pet[ids],weights=m.area[ids])
    rank=np.empty(n,np.int32)
    rank[m.order]=np.arange(n)
    for k,ids in enumerate(pools):
        edge=ids[members[m.rec[ids]]!=k]
        targets=np.unique(m.rec[edge])
        if len(targets)!=1:raise ValueError(('ambiguous outlets',k,targets))
        j=targets[0]
        sill[k]=j
        if members[j]>=0 or np.max(rank[ids])>=rank[j] or abs(surface[j]-level[k])>1.e-9:
            raise ValueError(('unsupported sill',k,j,level[k],surface[j]))
        exits[k]=len(edge)
        for i in edge:
            x,=np.flatnonzero(around(i)==j)
            width[k]+=span[p[i]+x]
    part=partitions(m.order,m.rec,members)
    down=part[sill]
    if np.any(width<=0) or np.any((down>=0)&(rank[sill]>=rank[sill[down]])):
        raise ValueError('cyclic spill graph or nonpositive width')
    index=np.argsort(sill,kind='stable').astype(np.int32)
    ptr=np.empty(n+1,np.int32)
    ptr[0]=0
    np.cumsum(np.bincount(sill,minlength=n),out=ptr[1:])
    # Each incident face belongs to exactly one inundated component.
    touched=tri[wet[tri].any(axis=1)]
    tag=members[touched].max(axis=1)
    if np.any(wet[touched]&(members[touched]!=tag[:,None])):raise ValueError('crossed components')
    depth=level[tag,None]-surface[touched]
    if np.any((depth>0.)!=wet[touched]):raise ValueError('incomplete inundation mask')
    uv=m.xy[touched[:,1]]-m.xy[touched[:,0]]
    uw=m.xy[touched[:,2]]-m.xy[touched[:,0]]
    areas=.5*np.abs(uv[:,0]*uw[:,1]-uv[:,1]*uw[:,0])
    if (areas<=0.).any():raise ValueError('degenerate triangle')
    a,v=geometry(depth,areas)
    cap=np.bincount(tag,v,minlength=count)
    area=np.bincount(tag,a,minlength=count)
    if not (np.all(cap>0.) and np.all(area>0.)):raise ValueError('nonpositive geometry')
    return NS(sill=sill,exits=exits,down=down,members=members,part=part,index=index,ptr=ptr,
              width=width,area=area,cap=cap,level=level,lowest=lowest,old=old,pet=meanpet,
              faces=touched,face_depth=depth,face_area=areas,face_id=tag)

def build(m,path):
    with np.load(path,allow_pickle=False) as f:
        ice=f['l_H']
        mesh=NS(p=f['p'],nb=f['nb'],span=f['fw'],tri=f['tri'])
    result=topology(m,mesh,m.bed+ice)
    overlap=(m.stage>m.bed+np.where(ice>5.,ice,0.))&~m.sea
    result.changed=np.flatnonzero(overlap!=(result.members>=0))
    return result

@njit(cache=True)
def dispatch(order,rec,sea,members,ptr,index,cap,area,width,demand,stock,q,seconds):
    n=len(cap)
    arrival=np.zeros(n)
    release=np.zeros(n)
    evap=np.zeros(n)
    ocean=0.
    # Flight and wave travel times are unresolved by this daily step.
    for i in order:
        k=members[i]
        if k>=0:
            arrival[k]+=q[i]
            q[i]=0.
            continue
        for pos in range(ptr[i],ptr[i+1]):
            k=index[pos]
            total=stock[k]+arrival[k]
            evap[k]=min(total,demand[k])
            vol=total-evap[k]
            release[k]=spill(vol-cap[k],area[k],width[k],seconds)
            stock[k]=vol-release[k]
            q[i]+=release[k]
        if sea[i]:ocean+=q[i]
        else:q[rec[i]]+=q[i]
    return arrival,release,evap,ocean

def step(m,g,stock,local,weight,dt=1.):
    if (stock<0).any() or (local<0).any() or dt<=0. or weight<0:raise ValueError('negative water')
    initial=stock.copy()
    q=local.copy()
    demand=weight*dt*g.pet*g.area
    inflow,outflow,vap,sea=dispatch(m.order,m.rec,m.sea,g.members,g.ptr,g.index,
                                g.cap,g.area,g.width,demand,stock,q,86400.*dt)
    # Independent, one contraction to the next pool or final ocean return.
    lumped=np.bincount(g.part+1,local,minlength=len(g.cap)+1)
    lumped+=np.bincount(g.down+1,outflow,minlength=len(lumped))
    mismatch=np.max(np.abs(lumped[1:]-inflow),initial=0.)
    enderr=np.max(np.abs(stock-initial+vap+outflow-lumped[1:]),initial=0.)
    error=max(float(mismatch),float(enderr),abs(lumped[0]-sea),abs(q[m.sea].sum()-sea))
    if (not np.isfinite(error) or error>2.e-5 or not np.isfinite(stock).all() or (stock<0).any()
            or (q<0.).any() or (outflow<0.).any() or not np.isfinite(q).all()):
        raise ArithmeticError(('pool closure',error))
    return NS(q=q,change=stock-initial,evap=vap,out=outflow,inflow=inflow,sea=sea,error=error)
