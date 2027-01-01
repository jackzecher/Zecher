"""C6 and C7 single-call controls. Legacy files are only read."""
import ctypes as ct
import os,json,sys,hashlib,subprocess
from pathlib import Path
from capture import KEYS,WRITES,CONSTANT
import numpy as np

OLD='D pre=rock[i]?min(sed[i],1e9):0.;'
NEW='D pre=rock[i]?sed[i]*(1.-Kr[i]/Ks[i]):0.;'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def build(buildroot,root):
    eng=(buildroot/'engine').resolve()
    src=eng/'land.cpp'
    if sha(src)[:16]!='fe3c7882b44604bb':raise ValueError('Expected F1 C6 source')
    root.mkdir(exist_ok=True,parents=True)
    text=src.read_text()
    assert text.count(OLD)==1
    changed=root/'modified.cpp'
    changed.write_text(text.replace(OLD,NEW))
    flags=['-O3','-std=c++17','-fno-math-errno','-fopenmp','-shared','-fPIC']
    for j,opt in enumerate([['-march=native'],['-march=x86-64','-ffp-contract=off']]):
        subprocess.run([os.environ.get('CXX','g++'),*flags,*opt,'-I',eng,changed,'-o',root/f'column{j}.so'],check=True)

def read(path):
    with np.load(path,allow_pickle=False) as z:
        return dict(z)

def load(path):
    func=ct.CDLL(str(path.resolve())).fluvial13
    func.restype=ct.c_int
    func.argtypes=[ct.c_int]+[ct.c_double if k in CONSTANT else ct.c_void_p for k in KEYS]
    return func

def call(func,x):
    n=len(x['rec'])
    a={k:np.ascontiguousarray(x[k]).copy() if k not in CONSTANT else float(x[k]) for k in KEYS}
    args=[]
    for k,z in a.items():
        if k in CONSTANT:
            args.append(z)
            continue
        dtype='i4' if k in {'p','nb','rec','ord'} else ('u1' if k in {'ocean','mode'} else 'f8')
        m=dict(p=n+1,book=8,floodlog=6).get(k,n)
        if k in ('nb','L'):m=int(a['p'][-1])
        assert z.dtype==np.dtype(dtype) and z.shape==(m,)
        args.append(z.ctypes.data_as(ct.c_void_p))
    result=func(n,*args)
    y={k:a[k] for k in sorted(WRITES)}
    y['passes']=int(result)
    for k in KEYS:
        if k not in WRITES:np.testing.assert_array_equal(x[k],a[k])
        elif not np.isfinite(y[k]).all():raise ValueError('nonfinite '+k)
    return y

def close(x,y):
    volume=np.dot(y['bed']-x['bed'],x['area'])
    residual=volume+y['out'][x['ocean']>0].sum()-np.dot(x['extra'],np.full(len(x['extra']),float(x['dt'])))
    if y['passes']>=12 or y['book'][5]!=0:raise ArithmeticError('iteration limit')
    if np.min(y['sed']) < -1.e-9:raise ArithmeticError('negative sediment')
    return dict(residual_m3=float(residual),net_m3=float(volume),min_sed_m=float(np.min(y['sed'])),
                passes=y['passes'],ledger=y['book'].tolist(),overbank=y['floodlog'].tolist())

def check(x,y):
    if y['passes']!=int(x['passes']):raise AssertionError('pass count')
    for k in WRITES:
        assert y[k].tobytes()==x['post_'+k].tobytes(),k

def difference(a,b):
    d=np.abs(a-b)
    return dict(maximum=float(d.max()),argmax=int(d.argmax()),count=int(np.count_nonzero(d)),
                over_um=int((d>1e-6).sum()),over_mm=int((d>.001).sum()),
                over_cm=int((d>.01).sum()),median_p95_p99_p999=np.quantile(d,[.5,.95,.99,.999]).tolist())

def summary(x,y,i):
    reg=(x['mode']==0)&(x['ocean']==0)
    bare=reg&(x['sed']>0)&(y['sed']==0)
    loss=(x['bed']-x['sed'])-(y['bed']-y['sed'])
    return dict(**close(x,y),bare=int(bare.sum()),rock_loss_m3=float(np.dot(x['area'][reg],loss[reg])),
                target_m=float(y['bed'][i]),target_sed_m=float(y['sed'][i]),
                target_rock_loss_m=float(loss[i]),target_hist_m=float(y['hist'][i]-x['hist'][i]))

if __name__=='__main__':build(*map(Path,sys.argv[1:]))
