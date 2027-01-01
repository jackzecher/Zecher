"""One-recipient loads in m³. Deliberate corner cases, no terrain tuning."""
from random import Random
import hashlib
import json
import math
import sys


def record(name,group,cap,demand,split=None):
    c,d = list(map(float,cap)),list(map(float,demand))
    assert len(c)==len(d)>0 and all(math.isfinite(v) and v>=0 for v in c+d)
    if split is None:
        split = max(range(len(d)),key=d.__getitem__)
    return dict(name=name,group=group,cap=c,demand=d,split=split)


def fixed():
    def case(name,c,d,split=None):
        return record(name,'fixed',c,d,split)
    yield case('single',[5],[8])
    yield case('empty',[0,2,2,7],[0]*4)
    yield case('dry',[0]*3,[9,0,11])
    yield case('inactive',[4,4,9,30],[1,2,3,4])
    yield case('exact',[1,4,4,9],[1,2,1,5])
    yield case('repeated',[2,4,2,4],[3,4,1,2])
    yield case('nested',[7,3,1,4,5],[2,14,2,11,2])
    yield case('impossible',[0,10],[90,10])
    yield case('almost_dry',[1.e-12,10],[90,10])
    yield case('ten_equal',[1]*10,[1]*10)
    yield case('next_level',[math.nextafter(5.,0.),5.,math.nextafter(5.,math.inf)],[1,2,10])
    for count in (8,16):
        yield case('shared'+str(count),[500]*count+[1500],[187.5]*count+[562.5])
    yield case('crowded',[100]*32+[1000],[37.5]*32+[375.])
    # All requests fit their own ceiling. Low bits put the shared ratio near
    # a binary64 midpoint even when the accumulator has extra precision.
    common = [256.]*5+[255.5+3*2.**-45]
    yield case('bounded_split',[768.]*8,common+[.25+2.**-54]*2)
    yield case('bounded_merged',[768.]*7,common+[.5+2.**-53],6)


def precision():
    def case(name,c,d,split=None):
        return record(name,'precision',c,d,split)
    e = math.ulp(0.)
    a,b = sys.float_info.min,sys.float_info.max
    yield case('subnormal_up',[3*e]*2,[2*e]*2)
    yield case('subnormal_down',[e]*2,[e]*2)
    yield case('minimum',[e],[b])
    yield case('minimum_normal',[a],[b])
    yield case('large_total',[b]*3,[b]*3)
    yield case('huge_span',[e,a,1,b],[b,1,a,e])
    yield case('tiny_normal',[1.e-240,2.e-240,3.e-240],[1.e-239,1.e-239,1.e-238])
    yield case('tie_split',[.5]*4,[1.,2.**-54,2.**-64,2.**-64])
    yield case('tie_merged',[.5]*3,[1.,2.**-54,2.**-63],2)


def many(i):
    rng = Random(20270101+i)
    n = (4,8,16,32,64,128)[i%6]
    area = rng.randrange(6000,46001)
    # One plan area, 16 to 1500 mm of receiver room. Mix terraces and
    # independent heads, and include sparse and broadly saturated loads.
    heads = [rng.randrange(16,1501) for _ in range(4)]
    c,d = [],[]
    for _ in range(n):
        mm = rng.choice(heads) if (i//6)%2==0 else rng.randrange(16,1501)
        cap = area*mm/1000.
        power = rng.randrange(0,13) if (i//12)%2 else rng.randrange(0,3)
        need = cap*math.ldexp(rng.randrange(10,380)/1000.,-power)
        c.append(cap)
        d.append(need if rng.randrange(16) else 0.)
    assert all(v<=.38*h for h,v in zip(c,d))
    return record(f'fan{i:02d}','many',c,d)


def panel():
    return list(fixed())+list(precision())+[many(i) for i in range(48)]


def digest(rows):
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':'),
                                     allow_nan=False).encode()).hexdigest()

