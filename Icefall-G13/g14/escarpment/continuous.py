"""Independent continuum reconstruction of quasi-static dry one-way runout.

For each descending strip let R be the rock height plus mu*x and S the sum
of R and initial mobile depth. A wet deposit is level in these coordinates
where material crosses it. Dry remaining rock may descend more steeply.
Inflow reaches a downstream low only after filling the intervening saddle.
No physical or analytical use of water, flight or a target drop.
"""
from dataclasses import dataclass
import numpy as np

from archive import moments,potential


@dataclass(frozen=True)
class Reach:
    level: float
    end: float
    overflow: float


def candidate(x,r,s,v):
    """Find first level that can accommodate the inflow by some y>x[0].

    A(y) = [v + integral(S,x0,y)] / (y-x0). A free wet front can stop
    at an interior minimum of A where A = S and S rises. A saddle instead
    requires at least the intervening maximum of R. For a fixed y this
    imposes max(A(y),max R). On an interval A'=(S-A)/(y-x0), so a rising
    R cannot intercept a falling A before its minimum, since R <= S.
    Test all knots and all interior minima, excluding R(x0) and the zero-
    width y=x0. They correspond to stripping down to rock and to material
    left in place. If the minimum is a crest, transfer the excess across it.
    """
    # x is relative to the current upstream boundary, x[0] = 0.
    dx = np.diff(x)
    volume = v + np.cumsum(.5*dx*(s[:-1]+s[1:]))
    crests = np.maximum.accumulate(r[1:])
    average = volume/x[1:]
    required = np.maximum(average,crests)
    j = int(np.argmin(required))
    level,end,stop = required[j],x[j+1],j
    # g t² / 2 + g xj t = Vj - xj Sj for t = y-xj.
    # A shear toe and original vertex can differ by one ulp. Changing
    # origin during bisection may make *remote* abscissae coincide.
    # Permit only zero measure, equal elevation coincidences, then check
    # all original vertices in check(). Reject unresolved vertical faces.
    co = dx==0.
    if (x[1]<=0. or np.any(dx<0.) or np.any(co & ((abs(np.diff(r))>1.e-9)
                                               | (abs(np.diff(s))>1.e-9)))):
        raise ArithmeticError("unresolvable shear contact")
    slope = np.divide(np.diff(s),dx,out=np.zeros_like(dx),where=~co)
    deficit = np.r_[v,volume[:-1]] - x[:-1]*s[:-1]
    rising = np.flatnonzero((slope>0.) & (deficit>0.) &
                            (deficit<slope*dx*(x[:-1]+.5*dx)))
    if rising.size:
        p = x[rising]
        h = 2.*deficit[rising]/slope[rising]
        run = h/(np.sqrt(p*p+h)+p)
        wet = s[rising]+slope[rising]*run
        # The crest at the rising endpoint itself lies beyond the front.
        prior = np.where(rising>0,crests[rising-1],-np.inf)
        threshold = np.maximum(prior,wet)
        k = int(np.argmin(threshold))
        if threshold[k]<level:
            level,end,stop = threshold[k],p[k]+run[k],rising[k]-1
    if stop>=0 and level<=crests[stop]:
        # Use first occurrence. Earlier local depressions have priority.
        i = int(np.argmax(r[1:stop+2]))
        rem = volume[i]-level*x[i+1]
        # Negative remainder is legitimate in a trial with stationary
        # prefix. A prefix moves the boundary before any actual transfer.
        return Reach(float(level),float(x[i+1]),float(rem))
    return Reach(float(level),float(end),0.)


def shifted(x,r,s,v,u,strip):
    """Move within the leading interval, carrying stripped volume forward."""
    r1 = r[0]+u*(r[1]-r[0])/x[1]
    s1 = s[0]+u*(s[1]-s[0])/x[1]
    added = .5*u*(s[0]-r[0]+s1-r1) if strip else 0.
    return (np.r_[0.,x[1:]-u],np.r_[r1,r[1:]],np.r_[s1,s[1:]],
            max(0.,v+added))


def extent_bisect(x,r,s,v,strip):
    """Extent of a dry or stationary prefix, stopping at a wet plateau.

    For dry R' < 0 and trial level R(u), the remaining storage capacity
    to y, after crediting incoming mass, has derivative R'*(y-u) < 0.
    For undisturbed S' > 0, derivative S'*(y-u) > 0. A saddle disappearing
    or becoming reachable changes capacity in the same direction.
    """
    def prefix(u):
        X,R,S,V = shifted(x,r,s,v,u,strip)
        lev = candidate(X,R,S,V).level
        return lev<=R[0] if strip else lev>=S[0]

    end = x[1]
    if end<1.e-9 or prefix(end*(1.-1.e-8)):
        return end
    lo,hi = 0.,end
    for _ in range(45):
        mid = .5*(lo+hi)
        if prefix(mid):
            lo=mid
        else:
            hi=mid
    return .5*(lo+hi)


def extent(x,r,s,v,strip):
    """Algebraic end of a dry or stationary prefix on the leading span.

    P = R for a drying bed and P = S for a stationary deposit. Write
    P(u) = b+k*u. The deficit at an endpoint y downstream of x[1] is
    F(u,y) = v + integral(S-b,0,y) - k*u*(y-u/2).
    F/k decreases with u. A knot is an endpoint, as is a point where
    S(y) rises through P(u). At either candidate a root of F is quadratic.
    A rock saddle at B also requires P(u)>=B for any throughflow.
    Retention ends at min_y max(uF,uB) with k>0. Stripping ends at
    max_y min(uF,uB) with k<0. All extents are clipped to the span.
    """
    a = x[1]
    p = r if strip else s
    b,k = p[0],(p[1]-p[0])/a
    if a<1.e-9 or abs(k*a)<1.e-9:
        return extent_bisect(x,r,s,v,strip)
    # Deficit F(0,y)/k at every knot. Evaluate F(a,y) separately to
    # avoid a spurious double root at y=a when the first span is intact.
    dx = np.diff(x)
    y = x[1:]
    q = s-b
    f = (v+np.cumsum(.5*dx*(q[:-1]+q[1:])))/k
    q = s-p[1]
    carried = .5*a*((s[0]-p[0])+(s[1]-p[1]))
    end = (v+carried+np.cumsum(np.r_[0.,.5*dx[1:]*(q[1:-1]+q[2:])]))/k
    u = np.zeros_like(y)
    u[end>=0.] = a
    active = (f>0.)&(end<0.)
    if np.any(active):
        z = y[active]
        root = np.sqrt(np.maximum(0.,(z-a)**2-2.*end[active]))
        u[active] = 2.*f[active]/(z+root)
    threshold = (np.maximum.accumulate(r[1:])-b)/k
    combine = np.minimum if strip else np.maximum
    reduce = np.max if strip else np.min
    answer = reduce(combine(u,threshold))
    # A moving endpoint y(u) on a rising supply segment. Only interior
    # crossings matter, since the knot tests handle transitions at ends.
    rising = np.flatnonzero(np.diff(s[1:])>0.)
    if rising.size:
        g = rising+1
        pos = (s[g]-b)/k
        last = (s[g+1]-b)/k
        start = np.maximum(0.,np.minimum(pos,last))
        stop = np.minimum(a,np.maximum(pos,last))
        use = start<stop
        if np.any(use):
            ids = rising[use]
            j = ids+1
            lo,hi = start[use],stop[use]
            ds = s[j+1]-s[j]
            dydx = k*dx[j]/ds
            def gap(t):
                ray = t-(s[j]-b)/k
                return f[ids]-t*(x[j]-.5*t)-.5*dydx*ray*ray
            low = gap(lo)
            high = gap(hi)
            # A stationary prefix can be exactly empty when a previous
            # plateau ends at this front. Likewise dry all the way to
            # the knot. Preserve endpoint contacts despite roundoff.
            left = (lo==0.) & (low<=0.)
            right = (hi==a) & (high>=0.)
            for at,mask in [(0.,left),(a,right)]:
                if np.any(mask):
                    answer = reduce([answer,reduce(combine(at,threshold[ids[mask]]))])
            keep = (low>0.) & (high<0.)
            if np.any(keep):
                p0 = lo[keep]
                grad = dydx[keep]
                offset = x[j[keep]]+grad*(p0-(s[j[keep]]-b)/k)-p0
                A = low[keep]
                t = p0+2.*A/(offset+np.sqrt(np.maximum(0.,offset**2-2.*A*(1.-grad))))
                answer = reduce([answer,reduce(combine(t,threshold[ids[keep]]))])
    if not np.isfinite(answer):
        raise ArithmeticError("no finite algebraic front")
    return float(np.clip(answer,0.,a))


def settle(x,rock,h,mu,*,boundary=extent):
    """Continuous static one-way solution on a closed domain.

    Inputs share the same strictly increasing horizontal abscissae.
    Output adds only necessary release points, deposition fronts or
    saddle crossings. The solver checks the mechanical conditions in
    the original physical frame after removing the mu*x transformation.
    """
    if (x.shape!=rock.shape or x.shape!=h.shape or x.ndim!=1 or len(x)<2
            or min(h)<0. or mu<0. or min(np.diff(x))<=0.
            or not np.isfinite(np.r_[x,rock,h,mu]).all()):
        raise ValueError("inadmissible strip")
    y = x-x[0]
    R = rock-rock[0]+mu*y
    S = R+h
    v = 0.
    pos = 0.
    segments = []
    eps = 2.e-10
    while pos<y[-1]:
        if len(segments)>20*len(x):
            raise ArithmeticError("runout failed to terminate")
        k = np.searchsorted(y,pos,side="right")
        X = np.r_[0.,y[k:]-pos]
        r = np.r_[np.interp(pos,y,R),R[k:]]
        s = np.r_[np.interp(pos,y,S),S[k:]]
        b = candidate(X,r,s,v)
        u = 0.
        strip = False
        if v==0. and r[0]==s[0] and r[1]==s[1]:
            u=X[1]
        elif v==0. and b.level>=s[0]-eps and s[1]>=s[0]:
            u = boundary(X,r,s,v,False) if s[1]>s[0]+eps else X[1]
        elif b.level<r[0]-eps and r[1]<r[0]:
            strip=True
            u=boundary(X,r,s,v,True)
        if u>eps:
            X2,r2,s2,v = shifted(X,r,s,v,u,strip)
            a,d = (r[0],r2[0]) if strip else (s[0],s2[0])
        else:
            a=d=b.level
            u=b.end
            if b.overflow<-1.e-7:
                raise ArithmeticError("crest would require upstream transfer")
            v=max(0.,b.overflow)
        end = pos+u
        # Close roundoff-width gaps when the solution lands on a knot.
        nearest = int(np.argmin(abs(y-end)))
        if abs(y[nearest]-end)<eps and y[nearest]>pos:
            end=y[nearest]
        if end<=pos or end>y[-1] or not np.isfinite(a+d):
            raise ArithmeticError("invalid contact boundary")
        if segments and abs(segments[-1][-1]-a)>1.e-6:
            raise ArithmeticError(f"support discontinuity at {pos}")
        segments.append((pos,end,a,d))
        pos=end
    if v>1.e-7:
        raise ArithmeticError("nonzero boundary discharge")
    xp = np.r_[0.,np.array([b for _,b,_,_ in segments])]
    levels = np.r_[segments[0][2],np.array([d for _,_,_,d in segments])]
    q = np.unique(np.r_[y,xp])
    rd = np.interp(q,y,R)
    depth = np.interp(q,xp,levels)-rd
    if min(depth)<-1.e-7:
        raise ArithmeticError("bed penetration")
    depth = np.maximum(0.,depth)
    substrate = np.interp(q,y,rock-rock[0])
    loaded = np.interp(q,y,h)
    budget = check(q,substrate,loaded,depth,mu)
    return q+x[0],depth,budget


def check(x,rock,source,h,mu):
    """Check flux at every knot AND internal extrema and exact work."""
    dx = np.diff(x)
    delta = source-h
    flux = np.r_[0.,np.cumsum(.5*dx*(delta[:-1]+delta[1:]))]
    minimum = min(flux)
    idx = np.flatnonzero((delta[:-1]<0.)&(delta[1:]>0.))
    if idx.size:
        f = flux[idx]-.5*dx[idx]*delta[idx]**2/(delta[idx+1]-delta[idx])
        minimum = min(minimum,min(f))
    wet = np.maximum(h[:-1],h[1:])>1.e-7
    slope = -np.diff(rock+h)
    over = np.maximum(0.,slope-mu*dx)
    excess = float(max(over[wet],default=0.))
    # Complementarity of transport and repose. At every interior point
    # with positive throughflow the final transformed surface cannot rise.
    # If it is also covered, it must be exactly at repose. Flux is
    # quadratic on each span. Its interior maximum may exceed both ends.
    max_flux = np.maximum(flux[:-1],flux[1:])
    j = np.flatnonzero((delta[:-1]>0.) & (delta[1:]<0.))
    max_flux[j] = flux[j]+.5*dx[j]*delta[j]**2/(delta[j]-delta[j+1])
    carrying = max_flux>1.e-7
    rise = np.maximum(0.,mu*dx-slope)
    stall = float(max(rise[carrying],default=0.))
    # Independent work identity by integrating F'*(rock+mu*x+h).
    # Negative forward slopes on *dry* rock can dissipate extra energy.
    # All integrals below are per unit weight and strip width.
    mix = float(np.sum(dx*(delta[:-1]**2+delta[1:]**2+delta[:-1]*delta[1:]))/6.)
    flux_mean = flux[:-1]+dx*(2.*delta[:-1]+delta[1:])/6.
    bed = float(flux_mean@(slope-mu*dx))
    terminal_work = float(flux[-1]*(rock[-1]+h[-1]+mu*x[-1]))
    energy = potential(x,rock,source)-potential(x,rock,h)
    cost = -mu*moments(x,delta)[1]
    work_error = energy-cost-bed-mix-terminal_work
    if (abs(flux[-1])>1.e-6 or minimum<-1.e-6 or excess>1.e-6 or
            cost< -1.e-5 or energy<cost-1.e-4 or stall>1.e-6 or
            abs(work_error)>1.e-5 or bed< -1.e-4):
        raise ArithmeticError(
            f"unbalanced strip {flux[-1]} {minimum} {excess} {energy} {cost} "
            f"stalled {stall} work {work_error} {bed}")
    return dict(change=float(flux[-1]),min_flux=float(minimum),energy=energy,
                mix=mix,bed=bed,work_error=work_error,max_stall=stall,
                cost=cost,max_excess=excess,terminal=bool(h[-1]>1.e-7),
                reverse=bool(np.any(wet & (-slope>mu*dx+1.e-7))))
