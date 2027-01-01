"""Read-only bounds and historical partition for a continuous edge trace."""
from collections import deque
from math import fsum
from types import SimpleNamespace as NS
import numpy as np
from field import SOURCE,rows
from model import G,B,N,T,E,REAL
from pond_capacity import mean_capacity,maxflow

OLD='321492-lowSlope-r60-day268-d2-50-pond'


def exact(a,b,h,k):
    """Integral of h sqrt(2g R_+) on a unit edge, R=E-z-h."""
    if b>a:
        a,b,h,k=b,a,k,h
    if a<=0.:
        return 0.
    w=1.
    if b<0.:
        w=a/(a-b)
        k=h*(1.-w)+k*w
        b=0.
    u=np.sqrt(b/a)
    # Factors of (1-u)^2 cancelled from both endpoint weights.
    return (w*2.*np.sqrt(2.*G*a)/(15.*(1.+u)**2)*
            (h*(3.+u*(6.+u*(4.+2.*u)))+k*(2.+u*(4.+u*(6.+3.*u)))))


def section(m,r,j):
    p,q=m.conn[:,:2].T
    h,k=r.node[j,:,N.Depth][[p,q]]
    x,y=m.x[[p,q],2].astype(REAL)
    # Submerged fragment, using its own bed heights at both ends.
    left=(h==0.)&(k>0.)&(x-y>k)
    right=(k==0.)&(h>0.)&(y-x>h)
    width=m.length.astype(REAL)
    width[left]*=k[left]/(x[left]-y[left])
    width[right]*=h[right]/(y[right]-x[right])
    width[(h==0.)&(k==0.)]=0.
    x[left]=y[left]+k[left]
    y[right]=x[right]+h[right]
    limit=m.head
    np.testing.assert_allclose(width,r.edge[j,:,E.WetLength],rtol=3.e-14,atol=1.e-18)
    np.testing.assert_allclose(width*(h+k)/2.,r.edge[j,:,E.Section],rtol=3.e-14,atol=1.e-18)
    critical=np.zeros(len(width),REAL)
    actual=critical.copy()
    for i in np.flatnonzero(width):
        a=limit-x[i]
        b=limit-y[i]
        critical[i]=width[i]*mean_capacity(a,b)
        actual[i]=width[i]*exact(a-h[i],b-k[i],h[i],k[i])
    if (actual>critical*(1.+2.e-12)+1.e-14).any() or actual.min()<0.:
        raise ArithmeticError('inconsistent bounds')
    return NS(width=width,area=width*(h+k)/2.,critical=critical,actual=actual,
              h=h,k=k,z=x,other=y)


def graph(m,s,metric):
    count=len(m.t)
    arcs=[]
    q=getattr(s,metric)
    for k,(_,_,l,r,bc) in enumerate(m.faces):
        if bc==3:
            arcs.append((k,count,l,q[k],s.width[k]))
        elif bc==1:
            if not m.adjacent[k]:
                arcs.append((k,l,count+1,q[k],s.width[k]))
        elif bc==0:
            arcs.extend([(k,l,r,q[k],s.width[k]),(k,r,l,q[k],s.width[k])])
        else:
            raise ArithmeticError('unexpected reflecting boundary')
    inside=set()
    bound,cut,paths,flow=maxflow(count,arcs,inside)
    mask=np.asarray([i in inside for i in range(count)])
    values=dict(bound=bound,paths=paths,flow=flow,cut_count=len(cut),
                positive=sum(a[3]>0 for a in cut),cut_length=fsum(a[4] for a in cut),
                entry=fsum(a[3] for a in arcs if a[1]==count),
                exit=fsum(a[3] for a in arcs if a[2]==count+1))
    return NS(**values,inside=mask,cut=cut)


def contact(m,r,j,threshold):
    depth=r.node[j,:,N.Depth]
    active=depth[m.conn[:,:2]].max(1)>threshold
    water=r.tri[j,:,T.Stored]
    included=depth[m.t].max(1)>threshold
    adj=[[] for _ in m.t]
    l,h=m.conn[:,2:].T
    connected=active&~m.boundary
    for a,b in zip(l[connected],h[connected]):
        adj[a].append(b)
        adj[b].append(a)
    ids=np.full(len(m.t),-1,'i4')
    groups=0
    entries=l[active&(m.bc==3)]
    for seed in np.flatnonzero(included):
        if ids[seed]!=-1:
            continue
        stack=[seed]
        ids[seed]=groups
        while stack:
            k=stack.pop()
            for b in adj[k]:
                if ids[b]<0:
                    ids[b]=groups
                    stack.append(b)
        groups+=1
    assert np.array_equal(ids>=0,included)
    source=np.isin(ids,ids[entries])
    out=(m.bc==1)&active
    reached=source[l]&out
    stored=water.sum()
    return dict(threshold=threshold,groups=groups,stored=stored,links=connected.sum(),
                cells=included.sum(),inlet_edges=len(entries),outlet_edges=out.sum(),
                reaches=reached.sum(),remote=(reached&~m.adjacent).sum(),
                source=water[source].sum()/stored if stored else None,
                member=water[included].sum()/stored if stored else None)


def recover_old(m):
    original=[d for d in rows(SOURCE/'pond-cuts.csv.gz') if d['key']==OLD and d['wet']==d['remote']=='1']
    assert len(original)==31
    sign=np.zeros(len(m.conn),'i4')
    left,right=m.conn[:,2:].T
    for d in original:
        ix=int(d['edge'])
        l,r=left[ix],right[ix]
        a,b=int(d['tail']),int(d['head'])
        assert {a,b}=={l,r} and r>=0
        sign[ix]=1 if a==l else -1
    blocked=(sign!=0)
    adjacency=[[] for _ in m.t]
    for _,_,a,b in m.conn[~blocked&~m.boundary]:
        adjacency[a].append(b)
        adjacency[b].append(a)
    inside=np.zeros(len(m.t),bool)
    stack=deque(left[m.bc==3])
    while stack:
        t=stack.popleft()
        if not inside[t]:
            inside[t]=True
            stack.extend(adjacency[t])
    a=inside[left].astype('i4')
    a[right>=0]-=inside[right[right>=0]]
    a[m.bc==3]-=1
    a[(m.bc==1)&m.adjacent]=0
    np.testing.assert_array_equal(a,sign)
    return inside,sign


def fixed(m,r):
    inside,sign=recover_old(m)
    ids=np.flatnonzero(sign)
    exterior=m.boundary&inside[m.conn[:,2]]
    slices=[]
    edges=[]
    for j,t in enumerate(r.times):
        e=r.edge[j]
        s=section(m,r,j)
        signed=e[:,E.LeftToRight]-e[:,E.RightToLeft]
        net=sign@signed
        prior=r.tri[j-1,inside,T.Stored].sum() if j else 0.
        stored=r.tri[j,inside,T.Stored].sum()
        required=prior-stored-signed[exterior].sum()
        residual=r.tri[j,inside,T.VolumeResidual].sum()
        np.testing.assert_allclose(required-net,residual,atol=1.e-12,rtol=1.e-12)
        duration=t-(r.times[j-1] if j else 0.)
        row=dict(at=t,duration=duration,inside=inside.sum(),cut=len(ids),stored=stored,
                 change=stored-prior,inlet=e[exterior,E.RightToLeft].sum(),
                 out=e[exterior,E.LeftToRight].sum(),need=required/duration,
                 discharge=net/duration,discrepancy=residual/duration,now=sign@e[:,E.FluxNow],
                 wetted=(s.width[ids]>0.).sum(),width=s.width[ids].sum(),
                 area=s.area[ids].sum(),critical=s.critical[ids].sum(),actual=s.actual[ids].sum())
        slices.append(row)
        for i in ids:
            edges.append(dict(at=t,edge=i,sign=sign[i],through=sign[i]*signed[i]/duration,
                              now=sign[i]*e[i,E.FluxNow],width=s.width[i],area=s.area[i],
                              critical=s.critical[i],actual=s.actual[i],first=s.h[i],second=s.k[i]))
    return slices,edges


def free(m):
    def rate(x,y,d):
        return d*mean_capacity(m.head-x,m.head-y)
    value=fsum(rate(m.x[p,2],m.x[q,2],d)
               for (p,q,_,_,bc),d in zip(m.faces,m.length) if bc==3)
    parent=m.parent
    lengths=[]
    for line in parent.aperture:
        za,zb=[parent.x[(parent.x[:,:2]==p).all(1),2].item() for p in line]
        lengths.append(rate(za,zb,np.linalg.norm(line[1]-line[0])))
    np.testing.assert_allclose(value,sum(lengths),rtol=2.e-13,atol=1.e-14)
    return value
