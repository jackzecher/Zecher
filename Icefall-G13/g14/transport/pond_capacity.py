"""Steady hydrostatic bounds under a fixed head, evaluated after a trajectory."""
from collections import deque
from math import fsum,isfinite,isclose,sqrt

G=9.80665
COEFF=sqrt(8.*G/27.)


def mean_capacity(a,b):
    """Mean critical capacity over a unit line with linear available head."""
    if a<b:
        a,b=b,a
    if a<=0.:
        return 0.
    width=1. if b>=0. else a/(a-b)
    if b<=0.:
        return width*.4*COEFF*a**1.5
    if a==b:
        return COEFF*a**1.5
    # Factor fifth and second powers of the square roots.
    r=sqrt(b/a)
    return .4*COEFF*a**1.5*(1.+r+r*r*(1.+r*(1.+r)))/(1.+r)


def profile(length,head,first,second,wet):
    """Split the common wet interval at the crossing of both bed profiles.

    Each bed record is (left elevation, right elevation, lowest cell
    elevation, water depth at that cell minimum). Use a common orientation.
    """
    start,end=0.,1.
    beds=[first] if second is None else [first,second]
    if wet:
        for a,b,_,_ in beds:
            for _,_,low,depth in beds:
                left=(low-a)+depth
                right=(low-b)+depth
                if left<=0. and right<=0.:
                    return 0.,0.
                if left<0.:
                    start=max(start,left/(left-right))
                if right<0.:
                    end=min(end,left/(left-right))
    if start>=end:
        return 0.,0.
    pieces=[start,end]
    if second is not None:
        u=first[0]-second[0]
        v=first[1]-second[1]
        if u*v<0.:
            t=u/(u-v)
            if start<t<end:
                pieces.insert(1,t)
    def available(t):
        return min((head-a)*(1.-t)+(head-b)*t for a,b,_,_ in beds)
    q=0.
    for a,b in zip(pieces,pieces[1:]):
        q+=(b-a)*mean_capacity(available(a),available(b))
    return float(length*(end-start)),float(length*q)


def maxflow(count,arcs,partition=None):
    """Augment shortest paths, then retain the exact positive residual reach."""
    source=count
    sink=count+1
    capacity=[{} for _ in range(count+2)]
    for _,i,j,v,_ in arcs:
        if not isfinite(v) or v<0.:
            raise ArithmeticError('invalid capacity')
        capacity[i][j]=capacity[i].get(j,0.)+v
        capacity[j].setdefault(i,0.)
    flows=[]
    while True:
        previous={source:None}
        queue=deque([source])
        while queue and sink not in previous:
            i=queue.popleft()
            for j,value in capacity[i].items():
                if j not in previous and value>0.:
                    previous[j]=i
                    queue.append(j)
        if sink not in previous:
            break
        j=sink
        path=[]
        while j!=source:
            i=previous[j]
            path.append((i,j))
            j=i
        step=min(capacity[i][j] for i,j in path)
        for i,j in path:
            capacity[i][j]-=step
            capacity[j][i]+=step
        flows.append(step)
    cut=[a for a in arcs if a[1] in previous and a[2] not in previous]
    value=fsum(a[3] for a in cut)
    if not isclose(value,fsum(flows),rel_tol=1.e-11,abs_tol=1.e-16):
        raise ArithmeticError('flow differs from cut')
    if partition is not None:
        partition.update(i for i in previous if i<count)
    return value,cut,len(flows),fsum(flows)


def network(m,z,depth,head,wet,remote,omitted,partition=None):
    n=len(m.t)
    low=z.min(1)
    edges=[]
    for k,(i,j,bc,a,b,c,d) in enumerate(m.faces):
        first=(z[i,a],z[i,b],low[i],depth[i])
        second=(z[j,c],z[j,d],low[j],depth[j]) if j>=0 else None
        width,q=profile(m.length[k],head,first,second,wet)
        if bc==3:
            edges.append((k,n,i,q,width))
        elif bc==1:
            if not remote or not omitted[k]:
                edges.append((k,i,n+1,q,width))
        elif bc==0:
            edges.extend(((k,i,j,q,width),(k,j,i,q,width)))
        else:
            raise ValueError('unrecognized boundary')
    bound,cut,npaths,flow=maxflow(n,edges,partition)
    metrics=dict(bound=bound,flow=flow,paths=npaths,cut_count=len(cut),
                 positive=sum(a[3]>0. for a in cut),cut_length=sum(a[4] for a in cut),
                 entry=sum(a[3] for a in edges if a[1]==n),
                 exit=sum(a[3] for a in edges if a[2]==n+1))
    return metrics,cut


def controls():
    # A plane edge, a partly wet edge, and two steps crossing halfway.
    cases=[(5.,2.,(1.,1.,1.,.5),None,5.,5.*COEFF),
           (5.,2.,(1.,3.,1.,.5),None,1.25,COEFF*(1.-.5**2.5)),
           (10.,1.,(0.,1.,0.,1.),(1.,0.,0.,1.),10.,8.*COEFF*.5**2.5),
           (10.,1.,(0.,1.,0.,.75),(1.,0.,0.,1.),5.,
            8.*COEFF*(.5**2.5-.25**2.5)),
           (10.,1.,(0.,1.,0.,.5),(1.,0.,0.,1.),0.,0.)]
    for l,h,a,b,width,q in cases:
        for order in [(a,b),(b,a)]:
            if order[0] is None:
                continue
            w,c=profile(l,h,*order,True)
            if not isclose(w,width) or not isclose(c,q,rel_tol=1.e-13):
                raise ArithmeticError('edge control')
    if not isclose(mean_capacity(-1.,1.),COEFF/5.,rel_tol=1.e-13):
        raise ArithmeticError('partly dry energy ceiling')
    # Rerouting a previous transfer is necessary to get both units through.
    arcs=[(k,i,j,1.,0.) for k,(i,j) in
          enumerate([(4,0),(4,1),(0,2),(0,3),(1,2),(2,5),(3,5)])]
    if maxflow(4,arcs)[0]!=2.:
        raise ArithmeticError('second augmenting path')
    if maxflow(4,arcs[:2])[0]!=0.:
        raise ArithmeticError('disconnected network')


if __name__=='__main__':
    controls()
    print('edge, head, maximum flow and cut controls passed')
