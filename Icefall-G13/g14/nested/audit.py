"""Direct C ABI comparison and compact lossless archive of all observations."""
from pathlib import Path
from fractions import Fraction as F
import argparse
import ctypes as ct
import hashlib
import json
import math
import struct
from oracle import solve,units,physical,variants,restore
from panel import panel,digest

METRICS = ('case variant inputs rounding_count max_ulp over_levels over_m3 over_ulp '
           'share_spread share_inversion transformed_count change_m3 change_base_ulp').split()


def library(path):
    func = ct.CDLL(str(path.resolve())).quota
    func.argtypes = [ct.c_int]+[ct.POINTER(ct.c_double)]*3
    func.restype = None
    def call(c,d):
        n = len(c)
        A = ct.c_double*n
        cap,req = A(*c),A(*d)
        out = (ct.c_double*(n+2))(*([-71.]+[math.nan]*n+[19.]))
        data = ct.cast(ct.byref(out,ct.sizeof(ct.c_double)),ct.POINTER(ct.c_double))
        before = bytes(cap),bytes(req)
        func(n,cap,req,data)
        assert before==(bytes(cap),bytes(req)), 'mutated input'
        assert out[0]==-71. and out[-1]==19., 'output boundary'
        assert all(math.isfinite(y) and 0.<=y<=v for y,v in zip(out[1:-1],d))
        return out[1:-1]
    return call


def bits(v):
    return struct.unpack('<Q',struct.pack('<d',v))[0]


def summarize(c,d,actual):
    """Assess every ceiling and represented sharing ratio without float sums."""
    overs = 0
    largest = 0
    relative = F(0)
    spread = F(0)
    maximum = F(0)
    inversion = F(0)
    for h in sorted(set(c)):
        extra = sum(v for z,v in zip(c,actual) if z<=h)-h
        if extra>0:
            overs += 1
            largest = max(largest,extra)
            relative = max(relative,F(extra,units(math.ulp(physical(h)))))
        shares = [F(y,w) for z,w,y in zip(c,d,actual) if z==h and w]
        if shares:
            spread = max(spread,max(shares)-min(shares))
            inversion = max(inversion,maximum-min(shares))
            maximum = max(maximum,max(shares))
    return overs,physical(largest),float(relative),float(spread),float(inversion)


def evaluate(rows,call=None,archive=None,detail=False,solver=solve):
    """If no library is supplied, reconstruct each vector via sparse exceptions."""
    if (call is None)==(archive is None):
        raise ValueError('supply either a native callable or archived observations')
    checks,profiles,exceptions,details = [],[],{},[]
    stream = hashlib.sha256()
    for row in rows:
        name = row['name']
        n = len(row['cap'])
        base = None
        for label,cap,request,mapping,factor in variants(row):
            key = name+'/'+label
            c = list(map(units,cap))
            d = list(map(units,request))
            exact,maximum = solver(c,d)
            rounded = [physical(a) for a in exact]
            if call:
                actual = call(cap,request)
            else:
                actual = rounded.copy()
                for index,hex_value in archive.get(key,[]):
                    actual[index] = float.fromhex(hex_value)
            assert all(math.isfinite(v) and w>=v>=0. for w,v in zip(request,actual))
            stream.update(struct.pack('<I',len(d)))
            stream.update(struct.pack('<%dd'%len(d),*actual))
            mismatch = [[i,v.hex()] for i,v in enumerate(actual) if bits(v)!=bits(rounded[i])]
            if mismatch:
                exceptions[key] = mismatch
            peak = max(abs(bits(v)-bits(w)) for v,w in zip(actual,rounded))
            measured = list(map(units,actual))
            original = restore(measured,mapping,factor,n)
            invariant = restore(exact,mapping,factor,n)
            if label=='base':
                base,reference,feasible = original,invariant,maximum
                achieved = sum(exact)
                profiles.append(dict(case=name,group=row['group'],inputs=n,
                    exact_m3=physical(achieved),maximum_m3=physical(maximum),
                    utilization=float(achieved/maximum) if maximum else None,
                    below_maximum=achieved<maximum))
            assert reference==invariant and maximum/factor==feasible
            diffs = [abs(v-w) for v,w in zip(original,base)]
            change = max(F(v)/units(math.ulp(physical(w))) for v,w in zip(diffs,base))
            checks.append([name,label,len(c),len(mismatch),peak,*summarize(c,d,measured),
                           sum(bool(v) for v in diffs),physical(max(diffs)),float(change)])
            if detail:
                details.append(dict(variant=label,capacities=cap,requests=request,
                    native_m3=actual,correctly_rounded_m3=rounded,
                    source_indices=mapping,scale=float(factor)))
    obj = dict(panel_sha256=digest(rows),output_sha256=stream.hexdigest(),
               profiles=profiles,columns=METRICS,checks=checks,exceptions=exceptions)
    if detail:
        obj['details'] = details
    return obj


def run(path,case=None):
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    rows = [r for r in panel() if case is None or case==r['name']]
    if not rows:
        raise ValueError('unknown case')
    result = evaluate(rows,call=library(path),detail=case is not None)
    return dict(library=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                long_double_bytes=ct.sizeof(ct.c_longdouble),**result)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--case',help='one named profile, include full observed arrays')
    print(json.dumps(run(**vars(p.parse_args())),separators=(',',':'),allow_nan=False))

