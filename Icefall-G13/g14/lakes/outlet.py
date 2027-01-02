"""S4. Separate changing a lake's capacity from changing its discharge law.

All supplies are volumes per day. All discharges returned by balance() are
integrated volumes per day. A trajectory can balance exactly but still be
outside the support of an inferred outlet section.
"""
import numpy as np
import math
from numba import njit

DAY=86400.
G=9.81


def section(xy,z,faces,node,receiver):
    """Intersect the two rays normal to the routed edge with its vertex star.

    Return horizontal width per vertical metre on each bank and smaller
    rise. Fail if missing a bank, either bank slopes down or ambiguous.
    """
    v=xy[receiver]-xy[node]
    if np.dot(v,v)==0:return None
    v=v/np.linalg.norm(v)
    w=np.array([-v[1],v[0]])
    ans=[[],[]]
    for f in faces:
        i,j=[k for k in f if k!=node]
        x=xy[i]-xy[node]
        y=xy[j]-xy[node]
        a,b=x@v,y@v
        if min(a,b)>1e-10 or max(a,b)<-1e-10:continue
        if abs(a-b)<1e-10:return None
        t=np.clip(a/(a-b),0.,1.)
        h=(1-t)*(z[i]-z[node])+t*(z[j]-z[node])
        k=((1-t)*x+t*y)@w
        if h<=0. or abs(k)<1e-10:return None
        ans[int(k>0)].append((abs(k)/h,h))
    if not all(ans):return None
    for face in ans:
        if not np.allclose(face,face[0],rtol=1e-9,atol=1e-10):return None
    return ans[0][0][0],ans[1][0][0],min(face[0][1] for face in ans)


def coefficient(left,right):
    # Critical area = (left+right)*y²/2, hydraulic depth = y/2,
    # specific energy H = y + y/4. Q in m³/s = coefficient * H**2.5.
    return .5*(left+right)*.8**2.5*math.sqrt(G/2.)


@njit(cache=True)
def head(excess,area,k,p,dt):
    """Backward Euler. Return metres of head and volume released in m³."""
    if excess<=0. or k==0.:return max(excess,0.)/area,0.
    # Solve f(y) = y + a*y**p = 1 for the fraction retained. Both
    # candidate initial guesses bound the root from above.
    a=k*dt*(excess/area)**(p-1.)/area
    y=min(1.,a**(-1./p))
    for i in range(40):
        b=a*y**(p-1.)
        r=(1.+(p-1.)*b*y)/(1.+p*b)
        if abs(r-y)<2.e-14*y:
            return excess*r/area,excess*(a*r**p if r>.5 else 1.-r)
        y=r
    raise ArithmeticError('rating curve convergence')


@njit(cache=True)
def balance(order,down,local,weight,rate,cap,area,k,p,steps,spill_free):
    """Integrate identical daily forcings with steps equal installments.

    A zero footprint passes all inflow. A negative coefficient means no
    measured control. With spill_free, release excess immediately there,
    otherwise store all of it as a stress case. Neither is a prediction.
    """
    days,n=local.shape
    flux=np.zeros_like(local)
    loss=np.zeros_like(local)
    peak=np.zeros_like(local)
    prev=cap.copy()
    history=np.zeros((days+1,n))
    history[0]=prev
    dt=DAY/steps
    for d in range(days):
        for _ in range(steps):
            added=local[d]/steps
            for i in order:
                supply=added[i]+prev[i]
                vap=min(supply,area[i]*rate[i]*weight[d]/steps)
                net=supply-vap
                if area[i]==0:
                    q=net
                    h=0.
                elif k[i]<0 and spill_free:
                    q=max(0.,net-cap[i])
                    h=0.
                else:
                    h,q=head(net-cap[i],area[i],max(0.,k[i]),p[i],dt)
                if q<0 or q>net or not math.isfinite(h+q):raise ArithmeticError('volume')
                prev[i]=net-q
                flux[d,i]+=q
                loss[d,i]+=vap
                peak[d,i]=max(peak[d,i],h)
                if down[i]>=0:added[down[i]]+=q
        history[d+1]=prev
    return flux,history,loss,peak
