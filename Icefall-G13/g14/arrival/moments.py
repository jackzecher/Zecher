"""Linear water layers on one triangle, including their exact cross moments."""
from dataclasses import dataclass
from decimal import Decimal as D,getcontext

getcontext().prec=68
ZERO=D(0)
ONE=D(1)
HALF=D('.5')
BASIS=((ONE,ZERO,ZERO),(ZERO,ONE,ZERO),(ZERO,ZERO,ONE))
MODES=('original','plain','primary')


class Jet:
    """A real number and first variation along one specified direction."""
    __slots__=('x','d')

    def __init__(self,x,d=ONE):
        self.x=x
        self.d=d

    def __add__(self,y):
        return Jet(self.x+value(y),self.d+tangent(y))

    __radd__=__add__

    def __neg__(self):
        return Jet(-self.x,-self.d)

    def __sub__(self,y):
        return self+(-y)

    def __rsub__(self,y):
        return y+(-self)

    def __mul__(self,y):
        return Jet(self.x*value(y),self.d*value(y)+self.x*tangent(y))

    __rmul__=__mul__

    def __truediv__(self,y):
        b=value(y)
        q=self.x/b
        return Jet(q,(self.d-q*tangent(y))/b)

    def __rtruediv__(self,y):
        a=y/self.x
        return Jet(a,-a*self.d/self.x)


def value(x):
    return x.x if isinstance(x,Jet) else x


def tangent(x):
    return x.d if isinstance(x,Jet) else ZERO


def fixed(p):
    return tuple(value(x) for x in p)


def positive(x):
    return x if value(x)>0 else ZERO


def dot(p,q):
    return p[0]*q[0]+p[1]*q[1]+p[2]*q[2]


def orient(a,b,c):
    return (b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1])


def line(a,b):
    return tuple(orient(a,b,x) for x in BASIS)


def lerp(a,b,t):
    return tuple((ONE-t)*x+t*y for x,y in zip(a,b))


def sides(p):
    return zip(p,p[1:]+p[:1])


def fan(p):
    for i in range(1,len(p)-1):
        a,b,c=p[0],p[i],p[i+1]
        base=orient(a,b,c)
        if base>0:
            yield base,a,b,c


def overlap(p,q):
    """Clip one oriented convex polygon against a second."""
    for u,v in sides(q):
        n=line(u,v)
        a=p[-1]
        x=dot(a,n)
        keep=[]
        for b in p:
            y=dot(b,n)
            if x<0<y or y<0<x:
                keep.append(lerp(a,b,x/(x-y)))
            if y>=0:
                keep.append(b)
            a,x=b,y
        if len(keep)<3:
            return ()
        p=keep
    return p


def matrix(f):
    return ((ZERO,f[0],f[1]),(f[3],ZERO,f[2]),(f[4],f[5],ZERO))


@dataclass(frozen=True)
class State:
    h:tuple
    z:tuple
    f:tuple
    area:D=ONE


def weights(f):
    """Integrated volume per metre of corner depth for unit plan area."""
    r=matrix(f)
    answer=[]
    for i in range(3):
        j=(i+1)%3
        k=(i+2)%3
        u,v=r[i][j],r[i][k]
        a=positive(u+r[j][i]-ONE)
        b=positive(v+r[k][i]-ONE)
        answer.append((u*v+HALF*(a*r[j][k]*(ONE-v)+b*r[k][j]*(ONE-u)))/3)
    return tuple(answer)


def stores(s):
    return tuple(h*w*s.area for h,w in zip(s.h,weights(s.f)))


def hold(z,f,area,water):
    """Static reconstruction for given measured amounts, with no flow update."""
    h=[]
    for w,v in zip(weights(f),water):
        if value(w)==0 and value(v)!=0:
            raise ValueError('positive water without any area')
        h.append(v/(w*area) if value(w)>0 else ZERO)
    return State(tuple(h),z,tuple(f),area)


@dataclass(frozen=True)
class Layer:
    boundary:tuple
    peak:tuple
    height:object
    index:int
    blend:object=ZERO


def layers(s,mode):
    """Every mode has identical height amplitudes and bounding polygons."""
    if mode not in MODES:
        raise ValueError(mode)
    f=matrix(s.f)
    for i in range(3):
        j=(i+1)%3
        k=(i+2)%3
        a,b,c=BASIS[i],BASIS[j],BASIS[k]
        if value(s.h[i])>0:
            yield Layer((a,lerp(a,b,f[i][j]),lerp(a,c,f[i][k])),a,s.h[i],i)
        joint=positive(f[i][j]+f[j][i]-ONE)
        u,v=f[i][k],f[j][k]
        norm=u+v-u*v
        if value(norm)==0 or value(joint)==0:
            continue
        p=v*(ONE-u)/norm
        q=u*(ONE-v)/norm
        w=u*v/norm
        x=p*s.h[i]
        y=q*s.h[j]
        height=HALF*joint*(x+y)
        if value(height)==0:
            continue
        cross=tuple(a0*p+b0*q+c0*w for a0,b0,c0 in zip(a,b,c))
        poly=(a,b,lerp(b,c,v),lerp(a,c,u))
        centre=tuple(sum(t)/4 for t in zip(*poly))
        if mode=='original':
            ratio=ONE if any(value(d) in (ZERO,ONE) for d in [u,v]) else ZERO
        else:
            imbalance=(x-y)/(x+y)
            ratio=imbalance*imbalance
            if mode=='primary':
                ratio*=(ONE-w)
        assert ZERO<=value(ratio)<=ONE
        yield Layer(poly,lerp(cross,centre,ratio),height,3+i,ratio)


@dataclass(frozen=True)
class Patch:
    poly:tuple
    coeff:tuple
    group:int


def direct(s,mode):
    """Cones integrated individually, plus every pairwise linear product."""
    water=bed=square=ZERO
    history=[]
    for item in layers(s,mode):
        a=item.peak
        if value(item.height)<0:
            raise ValueError('negative amplitude')
        for b,c in sides(item.boundary):
            w=orient(a,b,c)
            if w<=0:
                continue
            h=item.height
            coeff=tuple(d*h/w for d in line(b,c))
            poly=(a,b,c)
            water+=w*h/3
            bed+=w*h*(2*dot(a,s.z)+dot(b,s.z)+dot(c,s.z))/12
            square+=w*h*h/12
            for prior in history:
                if item.index==prior.group:
                    continue
                region=overlap(poly,prior.poly)
                for size,p,q,r in fan(region):
                    x=tuple(dot(coeff,t) for t in (p,q,r))
                    y=tuple(dot(prior.coeff,t) for t in (p,q,r))
                    square+=size*(sum(x)*sum(y)+dot(x,y))/12
            history.append(Patch(poly,coeff,item.index))
    return dict(volume=water*s.area,bed=bed*s.area,quadratic=square*s.area,
                potential=(bed+square)*s.area)


def primitives(s,mode):
    """An independent expression for each tent as an envelope of planes."""
    shapes=[]
    for item in layers(s,mode):
        planes=[]
        for a,b in sides(item.boundary):
            norm=orient(a,b,item.peak)
            if value(norm)>0:
                planes.append(tuple(t*item.height/norm for t in line(a,b)))
        if not planes:
            raise ArithmeticError('degenerate layer')
        shapes.append(planes)
    return shapes


def depth(p,shapes):
    return sum((max(ZERO,min(dot(n,p) for n in group)) for group in shapes),ZERO)


def check_trace(s,mode):
    shapes=primitives(s,mode)
    f=matrix(s.f)
    discrepancy=section=pressure=ZERO
    for i in range(3):
        j=(i+1)%3
        u=f[i][j]
        v=f[j][i]
        a=s.h[i]
        b=s.h[j]
        joint=max(ZERO,u+v-ONE)
        areas=(a*u+b*v)/2
        second=(a*a*u+b*b*v)/3
        if joint>0:
            second+=a*b*joint**3/(3*u*v)
        cuts=sorted({ZERO,ONE,u,ONE-v})
        integral=moment=ZERO
        for left,right in zip(cuts,cuts[1:]):
            for t,n in [(left,1),((left+right)/2,4),(right,1)]:
                x=lerp(BASIS[i],BASIS[j],t)
                observed=depth(x,shapes)
                expected=a*(ONE-t/u) if u>t else ZERO
                if v>ONE-t:
                    expected+=b*(ONE-(ONE-t)/v)
                discrepancy=max(discrepancy,abs(observed-expected))
                integral+=n*observed*(right-left)/6
                moment+=n*observed*observed*(right-left)/6
        section=max(section,abs(integral-areas))
        pressure=max(pressure,abs(moment-second))
    return dict(trace_error=discrepancy,section_error=section,pressure_error=pressure)
