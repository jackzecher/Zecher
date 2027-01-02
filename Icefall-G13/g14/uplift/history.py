"""Time-integrated prescribed displacement. Units are years and metres."""
from math import exp,expm1,fsum
import numpy as np

def boundaries(q,t0,t1):
    a,b=max(t0,q['t0']),min(t1,q['t1'])
    if not t1>t0 or q['wane']<=0 or q['t1']<=q['t0']:raise ValueError('bad interval')
    if b<=a:return []
    # Rising, saturated, falling branches can meet below unity on short events.
    cross=q['t0']+.4*(q['t1']-q['t0'])
    cuts=[q['t0']+2e5,q['t1']-3e5,cross,-2.2e6]
    return sorted(set([a,b]+[p for p in cuts if a<p<b]))

def ramp(q,t):return max(0.,min(1.,(t-q['t0'])/2e5,(q['t1']-t)/3e5))

def area(q,t0,t1):
    pts=boundaries(q,t0,t1)
    def integrate(a,b):
        first,last=ramp(q,a),ramp(q,b)
        width=b-a
        if b<=-2.2e6:return width*(first+last)*.5
        z=width/q['wane']
        # Normalized zeroth and first moments on [0,1] of exp(-z u).
        zero=-expm1(-z)/z
        if z<.1:
            one=0.
            for j in range(12,-1,-1):
                one=1./(j+2.)-z*one/(j+1.)
        else:one=(zero-exp(-z))/z
        return width*exp(-(a+2.2e6)/q['wane'])*(first*zero+(last-first)*one)
    return fsum(integrate(a,b) for a,b in zip(pts,pts[1:]))

def mean(geo,g,t0,t1):
    u=np.full(len(g['z0']),geo.sub)
    for q,f in zip(geo.faults,g['fu']):
        u+=f*(area(q,t0,t1)/(t1-t0))
    return u

def baseline(q,t0,t1):
    a,b=max(t0,q['t0']),min(t1,q['t1'])
    if b<=a:return 0.
    mid=.5*(a+b)
    return (b-a)*ramp(q,mid)*exp(-max(0.,mid+2.2e6)/q['wane'])

