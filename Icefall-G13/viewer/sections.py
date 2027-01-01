"""SI. Sub-grid reconstruction of a prismatic parabolic reach inside a routed cell.
Its water datum is the resolved routed elevation. Unknown normal depths are
solved at the representative channel-forming discharge and at mean flow.
This is a local closure only. It cannot predict hydraulic jumps or jet breakup.
"""
import numpy as np
ROUGHNESS=0.043
def cross(W,h,skew=None):
    # z(x)=h*(2*x/W)^2. Wetted length is the exact integral of sqrt(1+z'²).
    r=4*h/W
    if skew is None:return 2*W*h/3,.5*W*(np.sqrt(1+r*r)+np.arcsinh(r)/np.maximum(r,1e-24))
    # x = W/2 [u+a(1-u²)], y = h*u². Each horizontal slice
    # keeps its width and area. The two wetted lengths differ.
    b=2*skew; B=np.hypot(b,r)
    def primitive(u):
        v=B*u-b/B
        c=r/B
        return (v*np.hypot(v,c)+c*c*np.arcsinh(v/c))/(2*B)
    return 2*W*h/3,.5*W*(primitive(1)-primitive(-1))
def capacity(W,h,slope,skew=None):
    area,perimeter=cross(W,h,skew)
    return area*(area/perimeter)**(2/3)*np.sqrt(slope)/ROUGHNESS
def solve(q,fast,slope,skew=None):
    q,fast,slope=np.broadcast_arrays(q,fast,slope)
    if np.any((fast<0)|(q<=0)|(fast>q+1e-8)) or not np.isfinite(q+fast+slope).all():
        raise ValueError('invalid runoff')
    # Same effective event width and minimum friction slope as the overbank law.
    S=np.maximum(slope,.00025);Q=q+3*fast;W=3.8*np.sqrt(Q)
    def invert(target,H=None):
        lo=np.zeros_like(S);hi=np.full_like(S,1.) if H is None else H.copy()
        width=lambda h:W if H is None else W*np.sqrt(h/H)
        if H is None:
            for i in range(24):
                k=capacity(W,hi,S,skew)<target
                if not k.any():break
                hi[k]*=2.
            else: raise ArithmeticError('unbracketed normal depth')
        for _ in range(42):
            h=.5*(lo+hi)
            a=skew if H is None or skew is None else skew*np.sqrt(h/H)
            k=capacity(width(h),h,S,a)<target
            lo=np.where(k,h,lo);hi=np.where(k,hi,h)
        return .5*(lo+hi)
    H=invert(Q);h=invert(q,H)
    return W,H,h

def bank_shift(W,H,q,sed,curvature):
    """Dimensionless lateral shift from centrifugal head across half a channel.
    Sign convention: positive curvature is a left turn, positive x is left.
    Bounded by the non-overturn condition, |dx/du|>0. Hypothesis for an
    unresolved bed, not a calibration of measured bend cross sections."""
    U=q/(2*W*H/3)
    relative_head=U**2*curvature*W/(2*9.80665*H)
    return -.49*np.tanh(relative_head/.49)*np.minimum(1.,np.maximum(sed,0)/H)
