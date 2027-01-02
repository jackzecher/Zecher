"""Hydrostatic free-surface bounds around a TIN depression, SI."""
from collections import Counter
import math
from numba import njit
import numpy as np

K=math.sqrt(9.81)*(2./3.)**1.5


def perimeter(xy,z,faces,saddle,level):
    """External edges of the complete union. A closed walk may touch itself."""
    counts=Counter()
    for tri in faces:
        for i in range(3):
            a,b=sorted([int(tri[i-1]),int(tri[i])])
            counts[(a,b)]+=1
    if max(counts.values())>2:raise ArithmeticError('nonmanifold')
    boundary=sorted(k for k,v in counts.items() if v==1)
    valence=Counter(k for edge in boundary for k in edge)
    if not valence or any(v%2 for v in valence.values()):raise ArithmeticError('open fence')
    edges=[]
    for i,j in boundary:
        length=np.linalg.norm(xy[i]-xy[j])
        lo,hi=sorted([z[i]-level,z[j]-level])
        if lo<0 or length<=0:raise ArithmeticError('invalid fence edge')
        edges.append((lo,hi,length,float(saddle in (i,j))))
    return np.array(edges)


@njit(cache=True)
def segment(h,lo,hi):
    """Line means of max(h−z,0)^1.5 and its derivative w.r.t. h."""
    a=h-lo
    if a<=0:return 0.,0.
    b=h-hi
    x=math.sqrt(a)
    if b<=0:
        return .4*a*a*x/(hi-lo),a*x/(hi-lo)
    y=math.sqrt(b)
    # Factor divided differences in powers of sqrt(depth). Includes hi=lo.
    return .4*(a*a+a*x*y+a*b+x*y*b+b*b)/(x+y),(a+x*y+b)/(x+y)


@njit(cache=True)
def rating(h,edges,start,end,local):
    q=0.
    dq=0.
    for i in range(start,end):
        if local and edges[i,3]==0.:continue
        y,dy=segment(h,edges[i,0],edges[i,1])
        q+=edges[i,2]*y
        dq+=edges[i,2]*dy
    return K*q,K*dq


@njit(cache=True)
def root(value,storage,scale,edges,start,end,local):
    # Solve storage*h + scale*Q(h) = value. With no available segment
    # the implicit volume equation reduces to storage*h=value.
    if value<=0:return 0.,0.
    if storage<0 or scale<=0:raise ValueError('invalid scale')
    bottom=math.inf
    width=0.
    for j in range(start,end):
        if not local or edges[j,3]>0:
            bottom=min(bottom,edges[j,0])
            width+=edges[j,2]
    if width==0:
        if storage>0:return value/storage,0.
        return math.inf,0.
    l=0.
    u=value/storage if storage>0 else math.inf
    h=min(u,bottom+(value/(K*width*scale))**(2./3.))
    for _ in range(96):
        q,d=rating(h,edges,start,end,local)
        err=storage*h+scale*q-value
        if abs(err)<=5.e-13*value:
            return h,q
        if err>0:u=h
        else:l=h
        if math.isinf(u):
            h=2*h
            continue
        nxt=h-err/(storage+scale*d) if storage+scale*d>0 else -1.
        if nxt<=l or nxt>=u:nxt=.5*(l+u)
        h=nxt
    raise ArithmeticError('head failed')


@njit(cache=True)
def integrate(order,down,local,weight,rate,cap,area,steps,edges,ptr,assigned):
    """Time-dependent sensitivity with energy envelope used as the rating."""
    days,n=local.shape
    dt=86400./steps
    prev=cap.copy()
    hist=np.zeros((days+1,n))
    hist[0]=prev
    loss=np.zeros_like(local)
    flux=np.zeros_like(local)
    height=np.zeros_like(local)
    residual=0.
    for day in range(days):
        for sub in range(steps):
            add=local[day]/steps
            for i in order:
                available=prev[i]+add[i]
                evap=min(available,area[i]*rate[i]*weight[day]/steps)
                net=available-evap
                excess=net-cap[i]
                h,q=root(excess,area[i],dt,edges,ptr[i],ptr[i+1],assigned)
                # Retain the solved stock. Derive conservative release by
                # subtraction where stock is small, rating where flux is small.
                out=0.
                if excess>0:
                    out=q*dt if q*dt<=.5*excess else excess-area[i]*h
                    residual=max(residual,abs(out-q*dt))
                if out<0 or out>net:raise ArithmeticError('rate')
                prev[i]=net-out
                hist[day+1,i]=prev[i]
                flux[day,i]+=out
                loss[day,i]+=evap
                height[day,i]=max(height[day,i],h)
                if down[i]>=0:add[down[i]]+=out
    return flux,hist,loss,height,residual


@njit(cache=True)
def evaluate(q,h,edges,ptr):
    n,m=q.shape
    result=np.zeros((n,m,4))
    for j in range(m):
        i,k=ptr[j],ptr[j+1]
        for t in range(n):
            for l in range(2):
                result[t,j,l]=rating(h[t,j],edges,i,k,l==1)[0]
                result[t,j,l+2]=root(q[t,j],0.,1.,edges,i,k,l==1)[0]
    return result
