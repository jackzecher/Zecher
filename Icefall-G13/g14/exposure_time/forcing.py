"""Local sea threshold intervals on the G13 curve, for fixed or linearly moving ground.

All times are chronological model years (negative to present). The event spans
are half-open up to measure-zero boundaries. No routing or ocean membership.
"""
from dataclasses import dataclass
from math import expm1, fsum, isfinite, log1p, sin, tau

# Literal model prescription from engine/world.py. The tests compare with
# that source at interior points, knots and either side of each regime change.
AGES = (0,7,10,14,18,21,30,45,60,65,75,82,90,100,110,122,128,135,140)
LEVELS = (0,0,-35,-85,-122,-125,-90,-70,-65,-85,-30,-20,-45,-25,-45,5,3,-90,-125)
AMPLITUDES = (118,95,122,85,120,110,78,100)
KNOTS = tuple(sorted({-1000*y for y in AGES} | {-2700000,-900000} |
                     {-140000-100000*k-r for k in range(8) for r in (0,86000)
                      if 140000+100000*k+r < 900000}))


@dataclass(frozen=True)
class Branch:
    base: float
    rate: float = 0.
    origin: float = 0.
    waves: tuple = ()
    cusp: float = 0.

    @property
    def linear(self):
        return not self.waves and self.cusp == 0.

    def height(self, t):
        level = self.base+self.rate*(t-self.origin)
        if self.cusp:
            level += self.cusp*((t-self.origin)/86000.)**.8
        for amp,w in self.waves:
            level += amp*sin(w*t)
        return level

    def mean(self, a, b):
        """Exact smooth-branch average. Use midpoint sinc and stable power differences."""
        half = (b-a)*.5
        mid = a+half
        s = self.base+self.rate*(mid-self.origin)
        if self.cusp:
            # x^0.8 integrates to x^1.8/1.8. Avoid cancellation for short intervals.
            x = b-self.origin
            diff = 1. if a == self.origin else -expm1(1.8*log1p(-(b-a)/x))
            s += self.cusp*(x/86000.)**.8*(x/(b-a))*diff/1.8
        for amp,w in self.waves:
            d = w*half
            s += amp*sin(w*mid)*(sin(d)/d if d else 1.)
        return s


def branch(t):
    """Choose the exact endpoint convention. Use a segment interior to get one-sided limits."""
    age = -t
    if age > 2700000:
        return Branch(-6.,waves=((-12.,tau/41000),(-4.,tau/405000)))
    if age >= 900000:
        return Branch(-44.,waves=((-34.,tau/41000),(10.,tau/96000)))
    if age > 140000:
        k, r = divmod(age-140000,100000)
        k = int(k)
        origin = -226000-k*100000
        waves = ((7.,tau/41000),(4.5,tau/23000))
        if r < 86000:
            return Branch(-6.5,0.,origin,waves,-.86*AMPLITUDES[k])
        return Branch(-6.5,.86*AMPLITUDES[(k+1)%8]/14000.,origin,waves)
    if age < 0:
        raise ValueError('time in future')
    for i in range(1,len(AGES)):
        if age <= AGES[i]*1000:
            rate = (LEVELS[i-1]-LEVELS[i])/((AGES[i]-AGES[i-1])*1000.)
            return Branch(LEVELS[i],rate,-AGES[i]*1000)


def validate(t0, t1, z0=0., z1=0.):
    if not all(map(isfinite,(t0,t1,z0,z1))) or not -11000000 <= t0 < t1 <= 0:
        raise ValueError('finite bed elevations and a forward interval in [-11 Ma, 0] required')


def sea(t):
    if not -11000000 <= t <= 0:
        raise ValueError('outside G13 calendar')
    # Knot elevations in the prescribed table are exact even under strict >.
    if t >= -140000 and -t/1000 in AGES:
        return LEVELS[AGES.index(-t/1000)]
    return branch(t).height(t)


def pieces(t0, t1):
    validate(t0,t1)
    a = t0
    for b in (*(x for x in KNOTS if t0 < x < t1), t1):
        yield a,b,branch(a+(b-a)*.5)
        a = b


@dataclass(frozen=True)
class Exposure:
    years: float
    head_m_years: float
    unresolved_years: float
    unresolved_m_years: float
    spans: tuple


def integrate(t0, t1, z0, z1=None, *, tol=1e-5):
    """Return duration and integral of positive sea-minus-bed plus chronological spans.

    tol (years) is a maximum bracket size per unresolved leaf. Read the
    returned totals for uncertainty over the full request. Floating errors
    from input data and arithmetic are outside this subdivision bound.
    """
    if z1 is None:
        z1 = z0
    validate(t0,t1,z0,z1)
    if not isfinite(tol) or tol < 1e-8:
        raise ValueError('time tolerance below supported resolution')
    spans, heads = [], []
    dt_err = h_err = 0.
    rate = (z1-z0)/(t1-t0)

    def bed(t):
        return z1 if t == t1 else z0+(t-t0)*rate

    def add(a,b,mean):
        if mean < -1e-9:
            raise ArithmeticError('negative integrated head on positive interval')
        if b <= a:
            return
        if spans and spans[-1][1] == a:
            spans[-1] = spans[-1][0],b
        else:
            spans.append((a,b))
        heads.append(max(0.,mean)*(b-a))

    def linear(a,b,x,y):
        if max(x,y) <= 0:
            return
        if min(x,y) >= 0:
            add(a,b,.5*(x+y))
            return
        zero = a+(b-a)*(x/(x-y))
        if x > 0:
            add(a,zero,x*.5)
        else:
            add(zero,b,y*.5)

    for left,right,p in pieces(t0,t1):
        if p.linear:
            linear(left,right,sea(left)-bed(left),sea(right)-bed(right))
            continue
        # For a twice differentiable function the maximum departure from its
        # chord is bounded by ||f''|| times dt^2 / 8. Bed has zero curvature.
        curv = sum(abs(amp)*w*w for amp,w in p.waves)/8.
        stack = [(left,right,p.height(left)-bed(left),p.height(right)-bed(right))]
        while stack:
            a,b,x,y = stack.pop()
            dt = b-a
            dev = curv*dt*dt
            if p.cusp:
                u = (a-p.origin)/86000.
                if u:
                    dev += .02*abs(p.cusp)*u**-1.2*(dt/86000.)**2
                else:
                    # At the singular end the power is monotone, bounded by its range.
                    dev += abs(p.cusp)*(dt/86000.)**.8
            if max(x,y)+dev <= 0:
                continue
            if min(x,y) >= dev:
                add(a,b,p.mean(a,b)-.5*(bed(a)+bed(b)))
                continue
            if dt <= tol:
                dt_err += dt
                h_err += dev*dt
                linear(a,b,x,y)
                continue
            mid = a+dt*.5
            h = p.height(mid)-bed(mid)
            stack.append((mid,b,h,y))
            stack.append((a,mid,x,h))
    return Exposure(fsum(b-a for a,b in spans),fsum(heads),dt_err,h_err,tuple(spans))
