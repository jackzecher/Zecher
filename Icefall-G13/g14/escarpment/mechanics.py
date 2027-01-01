"""Plane-strain release on a projected discontinuity. All distances in metres.

No hydraulics, target loss, site identity, randomness or terrain editing
enters failure selection. Strip width is one metre. The geometry is fixed
before any launch calculation. This is a conditional mechanism experiment.
"""
from dataclasses import dataclass
from math import radians, sin, cos, hypot, tan
import numpy as np

GAMMA = 26500.  # G13 rock unit weight in N/m³


@dataclass(frozen=True)
class Block:
    b: float          # tangent of rear crack inclination
    d: float          # apparent outward basal dip tangent
    p: float          # horizontal abscissa of base of crack
    t: float          # toe abscissa
    volume: float     # m³ per m width
    trace: float      # rear trace length
    shear: float      # sliding plane length
    bridge: float     # cohesion Pa which exactly prevents sliding, given phi
    fs: float
    limit: bool       # toe controlled by near-contact with internal rock
    capped: str       # constraint(s) active at minimum FS


def resistance(volume, length, d, phi, cohesion):
    """Dry effective-stress limit with zero lateral or tension-crack force."""
    if volume <= 0. or length <= 0. or d <= 0. or cohesion < 0. or not 0 <= phi < 90:
        raise ValueError("inadmissible constitutive state")
    normal = GAMMA*volume/hypot(1., d)
    bound = (d-tan(radians(phi)))*normal/length
    return (cohesion*length + normal*tan(radians(phi))) / (normal*d), bound


def critical(x, rock, d, beta=82.5, rear=50., basal=300., phi=35., cohesion=5000.):
    """Least stable dry block whose basal surface daylights in this profile.

    x starts at zero. Rock elevation consists of linear segments. Tallest
    permitted joint is a sensitivity bound. Basal intercept is NOT prescribed.

    Write R=rock[0]-rock-d*x. At positive intercept a, the crack reaches
    p=a/(b-d), and the basal plane first daylights where R=a at t>p.
    On each new record interval for R, t is affine in a and
      A = a*(t-p/2)-integral(R,0,t),  A' = T = t-p.
    Minimize FS by maximizing A/T (the limit as c approaches zero from above
    breaks ties). Its derivative has sign T²-A*T'. For T'>0 this numerator
    increases since T*T'>0. For T'<=0 the derivative is positive throughout.
    Thus only interval endpoints need be evaluated. At a prior crest or
    vanishing joint the downstream solution is a one-sided limit and
    individually flagged. The zero-joint endpoint can have nonzero area
    where an entire spur lies above the basal plane.
    """
    if x.size < 2:
        return None
    if not (0. < beta < 90. and rear > 0. and basal > 0.):
        raise ValueError("invalid structural bounds")
    b = tan(radians(beta))
    if d <= 0. or d >= b:
        return None
    # The crack must lie strictly inside the solid until it meets the base.
    relief = rock[0]-rock
    rear_gap = b*x-relief
    if rear_gap[1] <= 0.:
        return None
    a_cap = rear*(sin(radians(beta))-d*cos(radians(beta)))
    where = np.flatnonzero(rear_gap[1:]<=0.)
    if where.size:
        j = where[0]
        cross = x[j]+(x[j+1]-x[j])*rear_gap[j]/(rear_gap[j]-rear_gap[j+1])
        a_cap = min(a_cap, (b-d)*cross*(1.-1.e-8))
    r = relief-d*x
    if r.max() <= 0.:
        return None
    old = np.maximum.accumulate(r)
    integral = np.cumsum(np.r_[0.,.5*(r[:-1]+r[1:])*np.diff(x)])
    maximum = basal/hypot(1.,d)
    best, score = None, 0.
    for j in np.flatnonzero((r[1:]>old[:-1]) & (old[:-1]<a_cap)):
        lo, hi = old[j], min(r[j+1],a_cap)
        run = (x[j+1]-x[j])/(r[j+1]-r[j])
        t0 = x[j]-run*r[j]
        slope = run-1./(b-d)
        if slope>0.:
            hi = min(hi,(maximum-t0)/slope)
        elif slope<0.:
            lo = max(lo,(maximum-t0)/slope)
        elif t0>maximum:
            continue
        if hi <= lo or hi < 1.e-8:
            continue
        endpoints = [(hi,False)]
        if lo>old[j] or r[j]<old[j] or (lo==0. and t0>1.e-8) or (j and r[j-1]==r[j]):
            # A downstream tangent point would touch the slip surface inside
            # the block at the exact lower endpoint. Flag near-pinched cases.
            pinched = lo==old[j]
            # Evaluate exactly at lo. This also catches a zero-length
            # joint with nonzero run or a plateau on the limiting plane.
            endpoints.append((lo,pinched))
        for a, limit in endpoints:
            t = t0+run*a
            p = a/(b-d)
            if t <= p+1.e-8:
                continue
            I = integral[j]+.5*(t-x[j])*(r[j]+a)
            A = a*(t-.5*p)-I
            if A<=0. or A/(t-p)<=score:
                continue
            shear = (t-p)*hypot(1.,d)
            fs, bound = resistance(A,shear,d,phi,cohesion)
            flags = ''.join(name for name, value in [
                ("R",abs(p*hypot(1.,b)-rear)<1.e-6),
                ("B",abs(shear-basal)<1.e-6),
                ("E",abs(x[-1]-t)<1.e-6)] if value)
            best = Block(b,d,p,t,A,p*hypot(1.,b),shear,bound,fs,limit,flags)
            score = A/(t-p)
    return best


def after(x, rock, block):
    """Discontinuity geometry. Never change the section outside the wedge."""
    if block.fs >= 1.:
        raise ValueError("stable block")
    p, t = block.p, block.t
    xx = np.unique(np.r_[x,p,t])
    upper = np.interp(xx,x,rock)
    z = np.where(xx <= t,rock[0]-block.b*np.minimum(xx,p)
                 -block.d*np.maximum(0.,xx-p),upper)
    if (np.any(z>upper+1.e-7)
        or abs(np.trapezoid(upper-z,xx)-block.volume)>1.e-6):
        raise ArithmeticError("block crosses air or volume mismatched")
    return xx,z


def means(x, z, bounds):
    """Exact finite-volume means of a continuous piecewise-linear profile."""
    j = np.searchsorted(x,bounds,side="right")-1
    j = np.clip(j,0,len(x)-2)
    I = np.cumsum(np.r_[0.,.5*(z[:-1]+z[1:])*np.diff(x)])
    F = I[j]+.5*(bounds-x[j])*(z[j]+np.interp(bounds,x,z))
    return np.diff(F)/np.diff(bounds)


def splash(x, z, speed, pitch=0., gravity=9.80665):
    """Dry, point-streamline first impact. z positive up and x horizontal.

    Zero clearance at the origin gives immediate contact when the ray
    points into the bed. None represents a censored trajectory.
    """
    if speed < 0. or gravity<=0. or x[0] != 0. or np.any(np.diff(x)<=0.):
        raise ValueError("bad trajectory")
    if speed == 0.:
        return 0.,0.
    c = gravity * (1.+pitch*pitch)/(2.*speed*speed)
    gap = z[0]-z-pitch*x-c*x*x
    hits = np.flatnonzero(gap[1:]<=0.)
    if not hits.size:
        return None
    j = hits[0]
    s = (z[j]-z[j+1])/(x[j+1]-x[j])
    u = s-pitch-2*c*x[j]
    t = (u+np.sqrt(u*u+4*c*max(0.,gap[j])))/(2*c)
    xx = x[j]+t
    if xx > x[j+1]+1.e-7:
        raise ArithmeticError("missed contact")
    return float(xx), float(xx*(pitch+c*xx))


def collapse(ops, x, rock, sediment, block, dx=1., mu=.68):
    """Conservative dry granular readjustment on the actual section.

    Existing sediment is transported in both the unfailed control and the
    event. Compare them to isolate an affected boundary or reverse slope.
    Equal density is the compact-volume convention used by G13.
    """
    if dx <= 0 or not np.isfinite(x).all() or np.any(np.diff(x)<=0.) or x[0]!=0.:
        raise ValueError("section must be ordered and finite")
    # Fixed cell widths from the source. Stop the strip short of the last
    # complete interval, and exclude wedges that cross this boundary.
    n = int(x[-1]//dx)
    if n<1 or block.t>n*dx:
        raise ValueError("domain too short for block")
    bounds = np.arange(n+1)*dx
    centers = .5*(bounds[:-1]+bounds[1:])
    xx, floor = after(x,rock,block)
    z0 = means(x,rock,bounds)
    z1 = means(xx,floor,bounds)
    freed = z0-z1
    if freed.min() < -1.e-7 or abs(freed.sum()*dx-block.volume) > 1.e-6:
        raise ArithmeticError("failed to integrate the slide")
    background = means(x,sediment,bounds)
    before, _ = ops.settle(z0,np.maximum(0.,background),dx,mu)
    h, meta = ops.settle(z1,np.maximum(0.,freed+background),dx,mu)
    affected = (np.abs(h-before)>1.e-7) | (freed>1.e-7)
    back = (np.diff(z1+h)/dx>mu+1.e-7) & (h[1:]>1.e-7)
    dV = (h-before).sum()*dx
    if abs(dV-block.volume)>1.e-6:
        raise ArithmeticError("lost rock")
    meta.update(increment=float(dV), change_error=float(dV-block.volume),
                edge_affected=bool(affected[-1]), head_buried=bool(h[0]>1.e-7),
                back_affected=bool(np.any(back & (affected[1:]|affected[:-1]))),
                last_affected_m=float(centers[np.flatnonzero(affected)[-1]]))
    # Thickness at cell centres, constant across half-cells at both ends.
    # Integrate this over the exact failed floor, without rounding the crack.
    arc = np.unique(np.r_[0.,centers,xx[xx<bounds[-1]],bounds[-1]])
    z = np.interp(arc,xx,floor)+np.interp(arc,centers,h)
    return arc, z, meta
