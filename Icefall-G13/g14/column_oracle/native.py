"""Minimal independent fluvial13 wire format and post-call diagnostics."""
import os
for name in ('OMP_NUM_THREADS','OMP_THREAD_LIMIT','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name] = '1'

import ctypes as c
import math

DEPTH_TOL = 2.e-9
KEYS = ('rec length order area ocean mode stage q Kr Ks Kt qc m dt ice supply trap '
        'bed sed out book p nb L fast hist age freq floodlog').split()
SCALARS = {'Kt','m','dt','trap'}
WRITES = {'bed','sed','out','book','hist','age','freq','floodlog'}
TYPES = dict(rec=c.c_int32,order=c.c_int32,p=c.c_int32,nb=c.c_int32,
             ocean=c.c_uint8,mode=c.c_uint8)


def load(path):
    func = c.CDLL(str(path.resolve())).fluvial13
    func.argtypes = [c.c_int32]+[c.c_double if key in SCALARS else c.POINTER(
        TYPES.get(key,c.c_double)) for key in KEYS]
    func.restype = c.c_int
    return func


def buffers(x,transformed):
    n = x['n']
    N = n+1
    # Reverse storage identifiers for the second observation. The mathematical
    # upstream order is unchanged and all elevations share the shifted datum.
    index = list(range(N))
    if transformed:
        index.reverse()
    datum = 512.375 if transformed else 0.
    def reorder(values):
        y = [None]*N
        for i,v in enumerate(values):
            y[index[i]] = v
        assert None not in y
        return y
    z = reorder([v+datum for v in x['initial']])
    data = dict(
        rec=reorder([index[j] for j in x['receiver']+[n]]),
        order=index[::-1],ocean=reorder([0]*n+[1]),mode=[0]*N,stage=z[:],
        q=reorder(x['q']),Kt=x['Kt'],m=x['m'],dt=x['dt'],ice=[0.]*N,
        trap=1200.,bed=z,sed=reorder(x['cover']+[0.]),out=[0.]*N,
        book=[0.]*8,p=[0]*(N+1),nb=[],L=[],fast=[0.]*N,hist=[0.]*N,
        age=[0.]*N,freq=[0.]*N,floodlog=[0.]*6)
    for key in ('area','length','Ks','Kr','qc'):
        data[key] = reorder(x[key]+[x[key][-1]])
    data['supply'] = reorder(x['supply']+[0.])
    arrays = {}
    for key in KEYS:
        if key in SCALARS:
            arrays[key] = data[key]
        else:
            item = TYPES.get(key,c.c_double)
            arrays[key] = (item*len(data[key]))(*data[key])
    return arrays,index


def invoke(func,x,transformed=False):
    a,index = buffers(x,transformed)
    n = x['n']
    names = [k for k in KEYS if k not in SCALARS]
    snapshot = {k:bytes(a[k]) for k in names}
    initial = [a['bed'][i] for i in index]
    code = int(func(n+1,*(a[k] for k in KEYS)))
    changed = [k for k in names if bytes(a[k])!=snapshot[k]]
    record = dict(code=code,changed=changed,initial=initial)
    if code>=0:
        record.update({k:[a[k][i] for i in index] for k in ('bed','sed','out')})
        record.update(book=list(a['book']),floodlog=list(a['floodlog']))
        record['finite'] = all(math.isfinite(v) for k in WRITES for v in a[k])
    return record


def score(x,truth,record):
    if record['code']<0:
        return dict(status='altered_rejection' if record['changed'] else 'rejected',
                    code=record['code'],changed=record['changed'])
    if not record['finite']:
        return dict(status='nonfinite',code=record['code'])
    failures = []
    if set(record['changed'])-WRITES:
        failures.append('immutable')
    n = x['n']
    bed = record['bed']
    T = x['dt']
    d = [a-b for a,b in zip(record['initial'],bed)]
    F = x['supply'][:]+[0.]
    limits = []
    residuals = []
    adverse = 0
    for i,j in enumerate(x['receiver']):
        q = x['q'][i]
        area = x['area'][i]
        F[i] += area*d[i]/T
        F[j] += F[i]
        c = x['cover'][i]
        Ks,Kr = x['Ks'][i],x['Kr'][i]
        B = x['Kt']*q
        power = q**x['m']*(-math.expm1(-q/x['qc'][i]))/x['length'][i]
        cost = min(d[i],c)/Ks+max(0.,d[i]-c)/Kr
        grade = bed[i]-bed[j]
        R = math.fsum([cost/T,F[i]/B,-power*grade])
        diag = power+(1./(Kr if d[i]>c else Ks)+area/B)/T
        q_depth = F[i]*T/area
        limits.append(max(0.,-q_depth))
        residuals.append(abs(min(q_depth,R/diag)))
        adverse += grade<0.
    transfer = [a*v for a,v in zip(x['area'],d)]
    source = T*math.fsum(x['supply'])
    gross = abs(record['out'][n])+source+math.fsum(abs(v) for v in transfer)
    mass_tol = 1.e-7+5.e-12*gross
    total = math.fsum(transfer+[source,-record['out'][n]])
    err = dict(cut_m=max(abs(a-b) for a,b in zip(d,truth['cut_m'])),
        cover_m=max(abs(a-b) for a,b in zip(record['sed'],truth['sed_m'])),
        supply_m=max(limits),complement_m=max(residuals),
        export_m3=abs(record['out'][n]-truth['export_m3']),balance_m3=abs(total))
    for key,value in err.items():
        if value>(mass_tol if key.endswith('m3') else DEPTH_TOL):
            failures.append(key)
    if any(record['floodlog']) or any(record['out'][:n]):
        failures.append('side_flux')
    if d[n]!=0. or record['sed'][n]!=0. or min(record['sed']) < -DEPTH_TOL:
        failures.append('stock_or_outlet')
    if record['book'][5]!=0.:
        failures.append('pending_changes')
    return dict(status='failed' if failures else 'passed',code=record['code'],
        failures=failures,**err,adverse=adverse,ledger4=record['book'][4],
        volume_tol_m3=mass_tol)

