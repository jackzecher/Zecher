"""Continuous line integrals and wet paths that do not cross a dry interval."""
from math import fsum
from types import SimpleNamespace as NS
import numpy as np
from build import N,T,E,G,REAL
from facets import BASIS,ZERO,subdivision,orient,dot,split
from witness import exact
from pond_capacity import mean_capacity,maxflow


class Union:
    def __init__(self,n):
        self.id=list(range(n))

    def root(self,a):
        while self.id[a]!=a:
            self.id[a]=self.id[self.id[a]]
            a=self.id[a]
        return a

    def bind(self,a,b):
        self.id[self.root(a)]=self.root(b)


def spans(a,b,u,v):
    """Start, width, height endpoints, velocity fractions and owning corner."""
    if u+v<=1.:
        if u>0.:
            yield 0.,u,a,0.,0.,0.,0
        if v>0.:
            yield 1.-v,v,0.,b,1.,1.,1
    else:
        c=u+v-1.
        left=a*(c/u)
        right=b*(c/v)
        if v<1.:
            yield 0.,1.-v,a,left,0.,0.,0
        yield 1.-v,c,left,right,0.,1.,0
        if u<1.:
            yield u,1.-u,right,b,1.,1.,1


def value(node,reach,i,j,t):
    """Independent station measurement with interpolation only where wet."""
    a,b=node[[i,j],N.Depth]
    u=reach[i,j]
    v=reach[j,i]
    if t==0. or t==1.:
        k=i if t==0. else j
        return node[k,N.Depth],node[k,N.Ux:N.Uy+1]
    h=(a*(1.-t/u) if u>t else 0.)+(b*(1.-(1.-t)/v) if v>1.-t else 0.)
    if h<=0.:
        return 0.,np.zeros(2)
    f=0. if t<=1.-v else 1. if t>=u else (t-(1.-v))/(u+v-1.)
    return h,node[i,N.Ux:N.Uy+1]*(1.-f)+node[j,N.Ux:N.Uy+1]*f


def reaches(m,r,j):
    leg={}
    for (p,q,_,_),u,v in zip(m.conn,r.edge[j,:,E.ReachI],r.edge[j,:,E.ReachJ]):
        leg[p,q]=u;leg[q,p]=v
    return leg


def profiles(m,r,j):
    edges=r.edge[j]
    node=r.node[j]
    left=m.conn[:,0]
    right=m.conn[:,1]
    h=node[:,N.Depth]
    u,v=edges[:,E.ReachI],edges[:,E.ReachJ]
    assert min(u.min(),v.min())>=0. and max(u.max(),v.max())<=1.
    assert np.array_equal(u>0.,h[left]>0.) and np.array_equal(v>0.,h[right]>0.)
    width=m.length*np.minimum(1.,u+v)
    area=.5*m.length*(h[left]*u+h[right]*v)
    for actual,expected in [(width,edges[:,E.WetLength]),(area,edges[:,E.Section])]:
        np.testing.assert_allclose(actual,expected,rtol=1.e-12,atol=1.e-14)
    n=len(m.conn)
    critical=np.zeros(n,REAL)
    actual=np.zeros(n,REAL)
    groups=[]
    pressure=np.zeros(n,REAL)
    flux=np.zeros(n,REAL)
    momentum=np.zeros((n,2),REAL)
    # Gauss integration of h, h*u and the advective and pressure impulses.
    weights=(.5-.5/np.sqrt(3.),.5+.5/np.sqrt(3.))
    for i in np.flatnonzero(width):
        a,b=m.conn[i,:2]
        p,q=m.x[[a,b],2].astype(REAL)
        x,y=node[[a,b],N.Ux:N.Uy+1]
        for t,f,l,k,lo,hi,corner in spans(h[a],h[b],u[i],v[i]):
            z1=p+t*(q-p)
            z2=z1+f*(q-p)
            w=m.length[i]*f
            maximum=w*mean_capacity(m.head-z1,m.head-z2)
            bound=w*exact(m.head-z1-l,m.head-z2-k,l,k)
            critical[i]+=maximum
            actual[i]+=bound
            groups.append((i,corner,maximum,bound,w))
            for mix in weights:
                eta=l*(1.-mix)+k*mix
                vel=lo*(1.-mix)+hi*mix
                vector=(1.-vel)*x+vel*y
                adv=.5*w*eta*(vector@m.normal[i])
                hydro=.25*G*w*eta*eta
                flux[i]+=adv
                pressure[i]+=hydro
                momentum[i]+=adv*vector+hydro*m.normal[i]
    if np.any(actual>critical*(1.+2.e-12)+1.e-14) or actual.min()<0.:
        raise ArithmeticError('head capacities')
    for a,b in [(pressure,edges[:,E.Pressure]),(flux,edges[:,E.FluxNow]),
                (momentum,edges[:,E.MomentumNowX:E.MomentumNowY+1])]:
        np.testing.assert_allclose(a,b,atol=2.e-12,rtol=2.e-12)
    return NS(groups=groups,width=width,area=area,critical=critical,actual=actual,
              pressure=max(abs(pressure-edges[:,E.Pressure])),
              discharge=max(abs(flux-edges[:,E.FluxNow])),
              impulse=abs(momentum-edges[:,E.MomentumNowX:E.MomentumNowY+1]).max())


def touching(h,i,j,f,t):
    if min(h[i],h[j])<=t:
        return False
    u=f[i,j]
    v=f[j,i]
    overlap=u+v-1.
    return overlap>0. and (t==0. or min(h[i]*overlap/u,h[j]*overlap/v)>t)


def cells(h,f,t):
    """Occupancy of an actual triangle, with each corner assigned a local region.

    In ambiguous cases split the depth function along all its break lines and
    search the remaining open superlevel portions for an interior detour.
    """
    active=np.flatnonzero(h>t)
    labels=Union(3)
    for i in active:
        for j in active:
            if i<j and touching(h,i,j,f,t):
                labels.bind(i,j)
    if not t or len({labels.root(k) for k in active})<=1:
        return labels
    # Opposing fronts can have a common point below t and still be linked
    # around an interior ridge. Decide by subdividing the actual P1 surface.
    regions=[]
    for p,level in subdivision(h,f):
        if level==ZERO or max(dot(x,level) for x in p)<=t:
            continue
        poly,_=split(p,tuple(a-t for a in level))
        if len(poly)<3:
            continue
        area=sum(orient(poly[0],poly[j],poly[j+1]) for j in range(1,len(poly)-1))
        if area>0.:
            regions.append((poly,level))
    cloud=Union(3+len(regions))
    pts=[(i,BASIS[i]) for i in active]
    for i,(p,level) in enumerate(regions,3):
        pts.extend((i,x) for x in p if dot(x,level)>t)
    for i,x in pts:
        for j,(p,level) in enumerate(regions,3):
            if i==j or dot(x,level)<=t:
                continue
            # The test applies only to the locations of points on polygon
            # boundaries, never to the depth or current.
            if all(orient(a,b,x)>=-2.e-15 for a,b in zip(p,p[1:]+p[:1])):
                cloud.bind(i,j)
    for i in active:
        for j in active:
            if i<j and cloud.root(i)==cloud.root(j):
                labels.bind(i,j)
    return labels


def topology(m,r,j,threshold):
    h=r.node[j,:,N.Depth]
    leg=reaches(m,r,j)
    groups={}
    count=0
    partial=0
    for k,tri in enumerate(m.t):
        wet=tri[h[tri]>threshold]
        if len(wet)==0:
            continue
        f=np.zeros((3,3),REAL)
        for i,p in enumerate(tri):
            for l,q in enumerate(tri):
                if i!=l:
                    f[i,l]=leg[p,q]
        local=cells(h[tri],f,threshold)
        labels={}
        for p,a in enumerate(tri):
            if h[a]<=threshold:
                continue
            root=local.root(p)
            if root not in labels:
                labels[root]=count
                count+=1
            groups[k,a]=labels[root]
        partial+=int(len(labels)>1)
    comp=Union(count+1)
    inlet={}
    outlets={}
    links=set()
    for k,(p,q,l,b,bc) in enumerate(m.faces):
        for a in (p,q):
            if h[a]<=threshold:
                continue
            t=groups[l,a]
            if bc==3:
                inlet.setdefault(k,set()).add(t)
            elif bc==1:
                outlets.setdefault(k,set()).add(t)
            elif bc==0:
                comp.bind(t,groups[b,a])
                links.add(k)
    src={comp.root(t) for group in inlet.values() for t in group}
    out=[k for k,group in outlets.items() if any(comp.root(t) in src for t in group)]
    statistics=dict(threshold=threshold,regions=count,multiple=partial,
                    groups=len({comp.root(p) for p in range(count)}),links=len(links),
                    inlet_edges=len(inlet),outlet_edges=len(outlets),reaches=len(out),
                    remote=sum(not m.adjacent[k] for k in out))
    return NS(groups=groups,count=count,statistics=statistics)


def graph(m,geometry,wet,name):
    """Steady upper bounds, with one flow node per connected triangle portion."""
    n=wet.count
    arcs=[]
    for part,(k,corner,critical,actual,width) in enumerate(geometry.groups):
        q=critical if name=='critical' else actual
        p,b,left,right,bc=m.faces[k]
        node=b if corner else p
        i=wet.groups[left,node]
        if bc==3:
            arcs.append((part,n,i,q,width))
        elif bc==1:
            if not m.adjacent[k]:
                arcs.append((part,i,n+1,q,width))
        elif bc==0:
            j=wet.groups[right,node]
            arcs.extend([(part,i,j,q,width),(part,j,i,q,width)])
    bound,cut,paths,flow=maxflow(n,arcs)
    return dict(bound=bound,flow=flow,paths=paths,cut_count=len(cut),
                cut_length=fsum(a[4] for a in cut),positive=sum(a[3]>0. for a in cut),
                entry=fsum(a[3] for a in arcs if a[1]==n),
                exit=fsum(a[3] for a in arcs if a[2]==n+1)),cut
