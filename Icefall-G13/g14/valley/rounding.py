"""Reproduce large relative discrepancies with a separate recovery counter."""
import argparse
import ctypes as ct
import hashlib
import json
from pathlib import Path
import subprocess
from decimal import Decimal, localcontext
import numpy as np
from terrain import DEFAULT, HERE, SEEDS, digest, emit, ptr
from water import Water, audit
from windows import read
from pulses import observer

# Add a side record at the point where the frozen solver already measures
# the maximum momentum/pressure ratio. Neither the transfer nor the returned
# diagnostic arrays are changed. Reject any physical or ledger discrepancy.
DECLARE = """
static double peak_face[11]={};
extern "C" void take_peak(double *out){
    for(int i=0;i<11;i++){out[i]=peak_face[i];peak_face[i]=0.;}
}
"""
TRACE = """
                if(p.force==0.)peak_face[9]+=1.;
                else if(std::fpclassify(p.force)==FP_SUBNORMAL)peak_face[10]+=1.;
                if(p.force>0.&&p.u_momentum/p.force>peak_face[0]){
                    int k=0;
                    for(double val:{p.u_momentum/p.force,H,L,f.a.z,f.b.z,
                                    f.length,f.drag,p.force,p.u_momentum})peak_face[k++]=val;
                }
"""


def traced(work):
    code = (HERE/'storage.cpp').read_text()
    tag = 'max_force_ratio=max(max_force_ratio,p.u_momentum/p.force);'
    if code.count(tag)!=1 or code.count('struct Solver {')!=1:
        raise ValueError('diagnostic location changed')
    src = code.replace('struct Solver {',DECLARE+'struct Solver {').replace(tag,tag+TRACE)
    key = hashlib.sha256(src.encode()).hexdigest()[:16]
    so = work/f'trace-{key}.so'
    if not so.exists():
        file = so.with_suffix('.cpp')
        file.write_text(src)
        subprocess.run(['g++','-std=c++17','-O3','-fno-fast-math','-ffp-contract=off',
                        '-fPIC','-shared','-o',so,file],check=True)
    w = Water(work)
    w.lib = ct.CDLL(str(so.resolve()))
    w.lib.storage_error.restype = ct.c_char_p
    w.lib.take_peak.restype = None
    return w


def pressure(w):
    x = np.zeros(11)
    w.lib.take_peak(ptr(x))
    counts = dict(zeros=int(x[9]),subnormal=int(x[10]))
    if x[0] <= 8./9.+1.e-10:
        return counts,None
    with localcontext() as c:
        c.prec = 70
        ratio,H,L,a,b,width,drag,force,momentum = [Decimal.from_float(float(v)) for v in x[:9]]
        hi = H-a
        lo = max(H-b,Decimal(0))
        W = width*hi/(b-a) if H<b else width
        expected = Decimal('9.80665')*W*(hi*hi+hi*lo+lo*lo)/6
        D = H-L
        g = Decimal('9.80665')
        R = (hi+lo)/3
        inv = 1/(1/(2*g)+drag/R**(Decimal(4)/3))
        exact = Decimal(0)
        if lo < 3*D:
            end = min(hi,3*D)
            part = W if hi<=3*D else width*(end-lo)/(b-a)
            exact += 2*inv*part*(end*end+end*lo+lo*lo)/27
        if hi > 3*D or lo==3*D:
            start = max(lo,3*D)
            part = W if lo>=3*D else width*(hi-start)/(b-a)
            exact += D*inv*part*((hi+start)/2-D)
        if exact/expected > Decimal(8)/9+Decimal('1.e-30'):
            raise ArithmeticError('unexpected momentum')
        norm = Decimal.from_float(float(np.nextafter(0.,1.)))
        return counts,dict(ratio=x[0],max_depth_m=float(hi),width_m=float(W),pressure=x[7],momentum=x[8],
                    pressure_decimal=format(expected,'.10e'),momentum_decimal=format(exact,'.10e'),
                    momentum_ratio_decimal=format(exact/expected,'.15g'),
                    pressure_error_subnormal_steps=float(abs(expected-force)/norm),
                    momentum_error_subnormal_steps=float(abs(exact-momentum)/norm))


def cells(m,before,r):
    i,j = m.conn[:,:2].T
    inside = j>=0
    k = r.edge
    def groups(source,flux):
        return np.column_stack([np.bincount(source,weights=x,minlength=len(m.tri))
                                for x in flux.T])
    v = r.supplied+groups(i,k[:,3:6])+groups(j[inside],k[inside,:3])
    out = groups(i,k[:,:3])+groups(j[inside],k[inside,3:6])
    out[:,1:] += r.state[:,3:5]-before[:,3:5]
    delta = r.state[:,:3]-before[:,:3]
    err = v-out-delta
    scale = np.maximum.reduce([v,out,abs(delta)])
    rel = np.zeros_like(err)
    np.divide(abs(err),scale,out=rel,where=scale>0.)
    return err,scale,rel


def replay(w,work,meta):
    seed,label = meta['seed'],meta['site']['label']
    case,radius,s,dt = [meta[k] for k in ('case','radius','sub','dt')]
    m = read(work,seed,label,radius,s)
    q = m.q*m.fan*(4. if case=='surge' else 1.)
    init = np.zeros((len(m.tri),8))
    kwargs = dict(friction=0. if case=='free' else .043,reverse=case=='reverse')
    a = w.interval(m,init,q,dt,120.,**kwargs)
    counts_a,peak_a = pressure(w)
    b = w.interval(m,a.state,q*0.,dt,240.,**kwargs)
    counts_b,peak_b = pressure(w)
    result = observer(m,init,a,b)
    compare = lambda obj:obj.item() if isinstance(obj,np.generic) else obj.tolist()
    if json.loads(json.dumps(result,default=compare)) != meta['result']:
        raise ValueError('trace replay differs')
    previous = a.state.copy()
    old = previous[:,3:5].copy()
    previous[:,3:5] = 0.
    recovery = w.interval(m,previous,q*0.,dt,240.,**kwargs)
    pressure(w)
    np.testing.assert_array_equal(recovery.edge,b.edge)
    np.testing.assert_array_equal(recovery.state[:,:3],b.state[:,:3])
    np.testing.assert_array_equal(recovery.state[:,5:],b.state[:,5:])
    final_difference = old+recovery.state[:,3:5]-b.state[:,3:5]
    revised = audit(m,previous,recovery)
    flags = []
    for name,initial,end in [('pulse',init,a),('recovery',a.state,b)]:
        err,scale,rel = cells(m,initial,end)
        err1,_,rel1 = cells(m,previous,recovery) if name=='recovery' else (err,scale,rel)
        for i,k in zip(*np.where(rel>.001)):
            flags.append(dict(phase=name,triangle=i,substance=['water','fine','sand'][k],
                             old_deposit_m3=initial[i,k+2] if k else 0.,
                             throughput_m3=scale[i,k],residual_m3=err[i,k],relative=rel[i,k],
                             separated_residual_m3=err1[i,k],separated_relative=rel1[i,k]))
    original_count = sum(sum(result[p]['large_cell_count']) for p in ('pulse','recovery'))
    return dict(label=label,case=case,radius=radius,division=2**s,dt=dt,original_flags=original_count,
                independent_flags=len(flags),cells=flags,pressure_outliers=[p for p in (peak_a,peak_b) if p],
                pressure_evaluations=[counts_a,counts_b],
                separated_recovery_max_ratio=revised['max_cell_ratio'],
                separated_recovery_large=revised['large_cell_count'],
                final_deposit_difference_m3=abs(final_difference).max(0))


def run(work,s):
    w = traced(work)
    audit_rows = []
    counts = {}
    components = ('rounding.py','water.py','storage.cpp','windows.py','pulses.py','terrain.py','ROUNDING.md')
    marks = {name:digest(HERE/name) for name in components}
    for prefix in ('pulses','refined','diversion/pulses'):
        inputs = sorted((work/prefix/str(s)).glob('*/*.json'))
        counts[prefix] = len(inputs)
        if prefix == 'diversion/pulses':
            data = json.loads((work/f'{s}-diversion.json').read_text())
            expected = 2*len(data['sample']['sites'])
        else:
            expected = 120 if prefix == 'pulses' else 12
        if counts[prefix]!=expected:
            raise ArithmeticError('incomplete input set')
        for path in inputs:
            meta = json.loads(path.read_text())
            phases = [meta['result'][p] for p in ('pulse','recovery')]
            if any(sum(p['large_cell_count']) or p['peak_pressure_ratio']>8./9.+1.e-10 for p in phases):
                print(s,path.parent.name,path.name,flush=True)
                base = work/'diversion' if prefix.startswith('diversion') else work
                mesh = base/f"{s}-{meta['site']['label']}-{meta['radius']}.npz"
                if digest(mesh)!=meta['signature']['input']:
                    raise ValueError('stale mesh')
                key = digest(path)
                checkpoint = work/'audit'/f'{key}.json'
                if checkpoint.exists() and json.loads(checkpoint.read_text())['code']==marks:
                    record = json.loads(checkpoint.read_text())['record']
                else:
                    record = replay(w,base,meta)
                    record.update(group=prefix,signature=key)
                    emit(checkpoint,dict(code=marks,record=record))
                audit_rows.append(record)
    details = []
    for k,record in enumerate(audit_rows):
        for cell in record.pop('cells'):
            details.append([k]+list(cell.values()))
    fields = ['replay_index','phase','triangle','substance','previous_deposit_m3','throughput_m3',
              'residual_m3','relative','separated_residual_m3','separated_relative']
    chunks = {}
    for left in range(0,len(details),400):
        path = work/f'{s}-cells-{left//400}.json'
        emit(path,dict(fields=fields,values=details[left:left+400]))
        chunks[path.name] = digest(path)
        if path.stat().st_size>150000:
            raise ArithmeticError('split cell records')
    emit(work/f'{s}-rounding.json',dict(seed=s,code=marks,checked=counts,
              protocol=digest(HERE/'ROUNDING.md'),replays=audit_rows,details=chunks))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT)
    args = p.parse_args()
    for s in SEEDS:
        run(args.work,s)
