"""Dry-head controls and an isolated algebraic zero-flux alternative. No formation."""
from pathlib import Path
import argparse,ctypes as ct,subprocess,collections
import numpy as np
from audit import digest,write
from gauge import read
from test_forks import problem
from test_pivot import TestOperator
from sheetbuild import invoke,identify,change

def prepare(w,b,out):
    cfg=identify(w)
    ref=read(b/'probe.json')
    assert digest(b/'probe.cpp')==ref['source'] and ref['binary']==digest(b/'probe.so')
    assert ref['original']==digest(w/'c7/sheets.cpp')
    out.mkdir(parents=True,exist_ok=False)
    src=out/'probe.cpp'
    where='      D iK=1/(dt*K), it=1/(Kt*q[i]);'
    identity="""      // Zero slope power and identically zero incoming solids imply h1=h0.
      // The loose branch includes cut=0 even on a bare head. Its outgoing
      // affine coefficients are also zero. Avoid nearly equal products.
      if(pivot && !rock[i] && P[i]==0. && sa==0. && sb==0.){
        c0[i]=h0;c1[i]=0.;continue;
      }
"""
    body=change((b/'probe.cpp').read_text(),where,identity+where)
    with src.open('x') as f:f.write(body)
    so=out/'probe.so'
    subprocess.run(['g++',*cfg['compiler'],'-I',w/'c7','-I',w/'build/engine',src,'-o',so],check=True)
    write(out/'probe.json',dict(ref,source=digest(src),binary=digest(so),
            unmodified=ref['binary'],dry_identity=digest(Path(__file__))))

def column(index,mode):
    rng=np.random.default_rng([1049,index])
    args,prof,_=problem(1,index)
    # A single land vertex at an arbitrary offset above its fixed receiver.
    # Use model-style dt, area and strengths. Test q at both ends of the switch.
    dt=float(rng.choice([100.,400.,2500.]))
    args[14]=ct.c_double(dt)
    a=args[4][1]=rng.uniform(120.,1300.)
    h=args[18][1]=rng.uniform(3.,1800.)
    length=args[2][1]=rng.uniform(14.,40.)
    kr=args[9][1]=10.**rng.uniform(-7.,-4.)
    ks=args[10][1]=10.**rng.uniform(-5.,-2.)
    kt=args[11].value
    args[18][0]=0.
    prof[0][1]=.5*(prof[5][prof[1][1]]+prof[5][prof[1][1]+1])
    sediment=args[19][1]=rng.uniform(.1,3.) if mode=='covered' else 0.
    args[19][0]=0.
    q=args[8][1]=np.nextafter(.001,np.inf) if mode=='live' else .001
    source=args[16][1]=rng.uniform(1.e-5,.01) if mode=='supply' else 0.
    # Solve directly in cut, with no affine elimination. All live roots
    # lie strictly inside the uppermost rock unit.
    power=np.sqrt(q)*(-np.expm1(-q/2.))/length if q>.001 else 0.
    k=kr if power else ks
    depth=(dt*power*h-source*dt/(kt*q))/(1./k+dt*power+a/(kt*q))
    if mode=='live':assert 0.<depth<prof[0][1]-prof[5][prof[1][1]]
    if mode=='supply':assert depth<0
    return args,prof,(np.array([0.,h-depth]),np.array([0.,max(0.,sediment-depth)]),dt*source+a*depth)

def tree(index,mode):
    args,prof,truth=problem(7,index)
    if mode=='dry_tree':
        args[8][:]=.001
        args[16][:]=0.
        args[19][:]=0.
        return args,prof,(args[18].copy(),args[19].copy(),0.)
    # Add a terminal dry contributor to an otherwise unchanged live network.
    # The real discharge of this branch is zero before the API floor.
    assert mode=='dry_fork'
    height=2000.+float(index)*.031
    for i in (1,2,3,4,5,6,7,8,9,10,12,15,16,18,19,20,25,26,27,28):
        v=args[i]
        assert v.shape==(8,)
        value={1:1,3:8,8:.001,16:0.,18:height,19:0.}.get(i,v[-1])
        args[i]=np.r_[v,np.asarray([value],dtype=v.dtype)]
    args[0]=9
    prof=tuple(np.r_[x,x[-1:]] for x in prof[:5])+prof[5:]
    return args,prof,(np.r_[truth[0],height],np.r_[truth[1],0.],truth[2])

def test(op,index,mode):
    args,profile,(z,sed,sent)=(tree if mode.startswith('dry_') else column)(index,mode)
    x=[a.ctypes.data_as(ct.c_void_p) if isinstance(a,np.ndarray) else a for a in args]
    try:code,work=invoke(op.sheet_fluvial,x,*profile)
    except ValueError as exc:
        if exc.args[0]!=('column',-17):raise
        return dict(index=index,state='budget')
    bed,stock,export,book=args[18:22]
    errors=[np.max(abs(z-bed)),np.max(abs(sed-stock)),abs(sent-export.sum())]
    if not np.isfinite(errors).all():raise ArithmeticError('nonfinite')
    ok=errors[0]<=1.e-8 and errors[1]<=1.e-8 and errors[2]<=1.e-7 and work['peak_defect_m']<=1.e-8
    if mode in ('bare','covered','dry_tree'):ok=ok and max(errors)==0. and book[4]==0.
    if mode=='dry_fork':ok=ok and bed[-1]==z[-1] and stock[-1]==0.
    return dict(index=index,state='ok' if ok else 'deviation',passes=code+1,
                bed_m=errors[0],stock_m=errors[1],export_m3=errors[2],clipped_m3=book[4])

def compare(b,out,report):
    result={}
    for name,root in [('I7',b),('identity',out)]:
        meta=read(root/'probe.json')
        assert digest(root/'probe.so')==meta['binary']
        op=TestOperator(ct.CDLL(str((root/'probe.so').resolve())))
        group={}
        for kind in ['bare','covered','dry_tree','dry_fork','supply','live']:
            tests=[test(op,j,kind) for j in range(256)]
            counts=dict(collections.Counter(t['state'] for t in tests))
            high={k:max((t[k] for t in tests if k in t),default=None)
                  for k in ['passes','bed_m','stock_m','export_m3','clipped_m3']}
            group[kind]=dict(counts=counts,maximum=high,
              examples={state:next(t for t in tests if t['state']==state) for state in counts if state!='ok'})
            print(name,kind,counts,flush=True)
        result[name]=dict(binary=meta['binary'],tests=group)
    write(report,dict(method=digest(Path(__file__)),results=result))
    if any(v['counts']!={'ok':256} for v in result['identity']['tests'].values()):
        raise AssertionError('identity controls')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['w','b','out','report']:p.add_argument(k,type=Path)
    a=p.parse_args()
    prepare(a.w,a.b,a.out)
    compare(a.b,a.out,a.report)
