"""C10: outside iteration closing the solid outflux split before the next column."""
import ctypes as ct,sys,os,subprocess,json,csv,hashlib
from pathlib import Path
import numpy as np
from column import load,call,read,difference,WRITES,sha
from probe_active import volume


def build(src,dest):
    # Build only after active.py. Check the exact source replacement points.
    code=(src/'c9/active.cpp').read_text()
    def once(a,b):
        nonlocal code
        assert code.count(a)==1,a
        code=code.replace(a,b)
    once('X int fluvial13(','''static thread_local const double* portion;
static thread_local double *projected, *before, *after;
X void pass_fraction(const double* T,double* F,double* U,double* V){
  portion=T;projected=F;before=U;after=V;
}
X int fluvial13(''')
    once('a[r]+=sa+fac*c0[i];','a[r]+=portion[i]*(sa+fac*c0[i]);')
    once('b[r]+=fac*c1[i];','b[r]+=portion[i]*(fac*c1[i]);')
    once('Q[rec[i]]+=f;','Q[rec[i]]+=mode[i]==0 ? portion[i]*f : f;')
    once('D dh=-h1[i];','''D dh=-h1[i];
    if(mode[i]==0)
      projected[i]=rock[i]==starved ? 0. : portion[i]*(a[i]+extra[i]+(b[i]+rate(i))*h1[i]);''')
    once('if(p&&mode[i]==0)flux=event.spill','before[i]=flux; if(p&&mode[i]==0)flux=event.spill')
    once('event.route(i,rec[i]);Q[rec[i]]+=flux;', 'after[i]=flux; event.route(i,rec[i]);Q[rec[i]]+=flux;')
    loc=src/'c10'
    loc.mkdir(exist_ok=True)
    path=loc/'coupled.cpp'
    path.write_text(code)
    subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-march=x86-64','-ffp-contract=off',
                 '-fPIC','-fno-math-errno','-shared','-fopenmp','-DC9_LIMIT=128','-I',dest/'engine',path,
                 '-o',loc/'coupled.so'],check=True)


def trial(lib,x,mask,t):
    n=len(t)
    F,U,V=[np.zeros(n) for _ in range(3)]
    lib.pass_fraction(*[ct.c_void_p(z.ctypes.data) for z in (t,F,U,V)])
    y=call(lib.fluvial13,x)
    if y['passes']<0:raise ArithmeticError('invalid solve')
    delta=(F-V)*x['dt']*mask
    thickness=abs(delta)/x['area']
    i=int(np.argmax(thickness))
    split=np.divide(V,U,out=t.copy(),where=mask&(U>0))
    assert (split>=0).all() and (split<=1.).all()
    diverted=(U-V)[mask]*x['dt']
    np.testing.assert_allclose(diverted.sum(),y['floodlog'][0],rtol=1.e-11,atol=1.e-7)
    balance=volume(x,y)
    data=dict(max_abs_m3=float(abs(delta).max()),peak_m=float(thickness[i]),peak_id=i,
              l1_m3=float(abs(delta).sum()),active=int((diverted>0.).sum()),ledger_m3=balance,
              limiter_m3=float(y['book'][4]),flood_m3=float(y['floodlog'][0]),export_m3=float(y['book'][1]),
              min_sed_m=float(y['sed'].min()),passes=int(y['passes']),reverse=float(y['book'][6]))
    return y,split,data


def ok(r):
    return r['max_abs_m3']<.0001 and r['peak_m']<1.e-9 and r['limiter_m3']<.00001 and abs(r['ledger_m3'])<.00001


def run(src):
    output=src/'c10'
    so=output/'coupled.so'
    module=ct.CDLL(str(so.resolve()))
    module.pass_fraction.restype=None
    module.fluvial13=load(so)
    base=load(src/'c9/active1.so')
    results=dict(binary=sha(so),cases={})
    rows=[]
    for j in range(2):
        x=read(src/f'c6/capture{j}.npz')
        mask=(x['mode']==0)&(x['ocean']==0)
        one=np.ones(len(mask))
        control={**x,'fast':np.zeros_like(x['fast'])}
        a=call(base,control)
        b,r,info=trial(module,control,mask,one)
        for k in WRITES:assert a[k].tobytes()==b[k].tobytes(),k
        assert ok(info) and np.all(r==1.) and info['active']==0
        y=call(base,x)
        initial,proposed,first=trial(module,x,mask,one)
        for k in WRITES:assert y[k].tobytes()==initial[k].tobytes(),k
        states=results['cases'][j]=dict(null=info,baseline=first,solutions={},pairs={})
        accepted={}
        for name,relax,t in [('full',1.,one),('half',.5,one),('perturbed',1.,np.where(proposed<1.,.7,1.))]:
            status=False
            for step in range(64):
                z,p,row=trial(module,x,mask,t)
                rows.append(dict(capture=j,arm=name,step=step,**row))
                if ok(row):
                    status=True
                    accepted[name]=z
                    break
                t=t+relax*(p-t)
            states['solutions'][name]=dict(converged=status,steps=step+1,last=row)
            if status:
                states['solutions'][name]['change_m']=difference(initial['bed'],z['bed'])
                for label,other in accepted.items():
                    if name!=label:states['pairs'][name+'_'+label]=difference(z['bed'],other['bed'])
            print(j,name,status,step+1,row['max_abs_m3'],row['peak_m'],flush=True)
            with (output/'iterations.csv').open('w') as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
                w.writeheader();w.writerows(rows)
            (output/'results.json').write_text(json.dumps(results,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    src=Path(sys.argv[1])
    if len(sys.argv)==3:build(src,Path(sys.argv[2]))
    run(src)

