"""T15. Replace only the amount of retreat during an active bank attack."""
import os,sys,hashlib,ctypes as ct,subprocess
from pathlib import Path
import numpy as np
from trace import BUILD
from chronology import view
import candidate12


def build(folder):
    raw = (BUILD/'engine'/'land.cpp').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='fe3c7882b44604bbc913caf7a3e4d0a2c433269ddc43a89507517dc3362ba773'
    src = raw.decode()
    code = src[:src.index('#include "watershed.hpp"')]
    bank = src[src.index('X D lateral('):src.index('// ---- soil production')]
    assert bank.count('acc[j]+=')==1 and bank.count('D v=(H-.1)')==1
    changed = bank[:bank.index('acc[j]+=')].replace('X D lateral(','X D gradual(')
    changed += '''D increment=Cl*K*pow(q[i],m)*pow(S,.7)*bend*dt/lj*(12./(12.+H));
    D amount=swept(H,acc[j],increment);
    acc[j]+=increment;
    if(acc[j]>=1.){acc[j]=0.;bed[j]=bed[i]+.1;}
    else bed[j]-=amount;
    D v=amount*A[j]; pend[i]+=v; tot+=v; sed[j]=max(0.,sed[j]-amount);
  }
  return tot;
}
'''
    folder.mkdir(exist_ok=False,parents=True)
    file = folder/'bank.cpp'
    file.write_text(code+bank+'''
X D swept(D height,D previous,D increment){
    if(height<.4 || increment<=0.)return 0.;
    return (height-.1)*(previous+increment>=1. ? 1. : min(1.,increment/(1.-previous)));
}
'''+changed)
    subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-march=native',
                    '-fopenmp','-fno-math-errno','-shared','-fPIC',file,'-o',folder/'bank.so'],check=True)


def library(folder):
    lib = ct.CDLL(str((folder/'bank.so').resolve()))
    lib.swept.restype = ct.c_double
    lib.swept.argtypes = [ct.c_double]*3
    for fn in (lib.gradual,lib.lateral):
        fn.restype = ct.c_double
        fn.argtypes = [ct.c_int]+[ct.c_void_p]*12+[ct.c_double]*4+[ct.c_uint64]+[ct.c_void_p]*4
    return lib


class Attack:
    def __init__(self,op,form,n,seed,policy):
        assert policy in ('spread','shared','both')
        self.op,self.form,self.n,self.seed,self.policy = op,form,n,seed,policy
        self.index = 0
        self.rows = []
        self.legacy = form.lib.lateral

    def __call__(self,*args):
        n = args[0]
        d = self.form.v
        area = view(args[5],n)
        credit,b,s,pend = [view(k,n) for k in args[-4:]]
        old = [z.copy() for z in (credit,b,s,pend)]
        raw = self.seed*7919+319+self.index
        assert args[17].value==raw and args[16].value==25000./self.n
        shared = self.seed*7919+319+self.index*8//self.n
        selected = shared if self.policy in ('shared','both') else raw
        self.index += 1
        # Require both independent compilations of the original bank calculation
        # to give identical results on the very same incoming geography.
        inputs = [*args[:17],ct.c_uint64(selected)]
        a,c = [[v.copy() for v in old] for _ in range(2)]
        va = self.legacy(*inputs,*map(d,a))
        vc = self.op.lateral(*inputs,*map(d,c))
        assert va==vc
        for r,t in zip(a,c):
            np.testing.assert_array_equal(r,t)
        fn = self.op.lateral if self.policy=='shared' else self.op.gradual
        amount = fn(*inputs,*args[-4:])
        assert min(credit.min(),s.min(),pend.min())>=0 and credit.max()<1.
        dh = old[1]-b
        ds = old[2]-s
        delivered = float((pend-old[3]).sum())
        tol = max(1.e-4,amount*1.e-10)
        assert min(dh.min(),ds.min(),(dh-ds).min())>=-1.e-9
        assert abs(delivered-amount)<tol and abs(float(dh@area)-amount)<tol
        if self.policy=='shared':
            for expected,value in zip(a,[credit,b,s,pend]):
                np.testing.assert_array_equal(expected,value)
        self.rows.append(dict(n=self.n,draw=selected,original=raw,m3=amount,
            delivered_m3=delivered,rock_m3=float((dh-ds)@area),loose_m3=float(ds@area),
            old_on_same_m3=va,max_m=float(dh.max()),sites=int((dh>0).sum()),
            max_legacy_m=float((old[1]-a[1]).max()),change_m3=float(abs(b-a[1])@area)))
        return amount


def run(work,dest,build,seed,n,policy):
    import json
    assert n in (8,16) and (n==16 or policy=='spread')
    setup = candidate12.history.setup
    hit = None
    def arm(*args):
        nonlocal hit
        result = setup(*args)
        hit = Attack(library(build),result[1],n,seed,policy)
        result[1].lib.lateral = hit
        return result
    candidate12.history.setup = arm
    candidate12.cycle_for = lambda path,f:candidate12.turns.cycle
    try:
        candidate12.integrate(work,dest,seed,n,build,0.)
    finally:
        candidate12.history.setup = setup
        if hit:
            hit.form.lib.lateral = hit.legacy
    assert len(hit.rows)==13*n
    with (dest/'banks.json').open('x') as out:
        json.dump(dict(seed=seed,n=n,policy=policy,steps=hit.rows),out,allow_nan=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    if sys.argv[1]=='build':
        build(Path(sys.argv[2]))
    elif sys.argv[1]=='run':
        run(*map(Path,sys.argv[2:5]),*map(int,sys.argv[5:7]),sys.argv[7])
    else:
        raise ValueError('mode')
