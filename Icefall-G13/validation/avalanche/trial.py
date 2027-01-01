"""Controlled counterfactual only. Checkpoint states, generation code and viewer are unchanged.
Run from the root: python validation/avalanche/trial.py 321492 281115
"""
from pathlib import Path
import os,sys,ctypes as ct,subprocess,tempfile,json,inspect,textwrap,hashlib
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
import recurrence as R
import form
root=here.parents[1]
out=root/'evidence'/'avalanche';out.mkdir(exist_ok=True,parents=True)
trace=[]
def relax(x,ice,at):
    a=x.mesh;f=x.f
    A=a.area
    before=f['onice'].copy()
    stock=before.copy()
    H=ice.copy()
    record=np.zeros(2)
    arrays=[a.p,a.nb,a.L,A,f['bed'],H,stock,record]
    assert all(v.flags.c_contiguous for v in arrays)
    assert all(v.dtype==np.int32 for v in arrays[:2])
    assert all(v.dtype==np.float64 for v in arrays[2:])
    n=lib.equilibrate(a.N,*map(form.v,arrays[:7]),form.d(.68),form.d(.001),form.v(record))
    if n<0:raise ArithmeticError(n)
    src=np.repeat(np.arange(a.N),np.diff(a.p))
    z=f['bed']+H+stock
    exceeds=float(np.where(stock[src]>0,np.maximum(0,z[src]-z[a.nb]-.68*a.L),0).max())
    residual=float((stock-before)@A)
    assert abs(residual)<=1e-6+1.e-12*float(before@A) and np.min(stock)>=0 and exceeds<=.00100001 and record[1]>=0
    # At the ice margin the same sliding debris becomes sediment on bare ground.
    ground=np.where(H>5.,0.,stock)
    f['sed']+=ground;f['bed']+=ground;f['onice']=stock-ground
    trace.append(dict(step=at,sweeps=n,stock_m3=float(A@before),delivered_to_ground_m3=float(A@ground),
        volume_residual_m3=residual,peak_prior_m=float(before.max()),peak_new_m=float(stock.max()),
        edge_overrun_m=exceeds,cumulative_moved_m3=float(record[0]),gravitational_drop_m4=float(record[1])))
def trial(seed):
    path=root/'release'/str(seed)/'stage5.npz'
    h=R.hashfile(path)
    with np.load(path) as z:
        xy=z['xy'];area=z['area']
    case={}
    outputs=[]
    with tempfile.TemporaryDirectory() as td:
        for key,schedule in [('coarse',[500]),('split',[250,250])]:
            trace.clear()
            report,state=R.branch(path,Path(td)/key,schedule)
            case[key]=dict(trace=trace.copy(),report=report)
            outputs.append(state)
    case['difference']=R.difference(*outputs,xy,area)
    case['checkpoint_sha256']=h
    assert h==R.hashfile(path)
    (out/f'{seed}.json').write_text(json.dumps(case,indent=2,allow_nan=False))
    print(seed,case['coarse']['trace'][0],case['difference']['both_nonmarine'],flush=True)
with tempfile.TemporaryDirectory() as td:
    so=Path(td)/'equil.so'
    subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(here/'equilibrate.cpp'),'-o',str(so)],check=True)
    lib=ct.CDLL(str(so))
    old=form.Island.advance
    source=textwrap.dedent(inspect.getsource(old))
    marker='    both=dt>250'
    assert source.count(marker)==1
    source=source.replace(marker,"    relax(s,H,'delivery')\n"+marker)
    ns={**form.__dict__,'relax':relax}
    exec(compile(source,'trial_advance','exec'),ns)
    def adv(s,dt):
        if s.t==-22000.:
            relax(s,s.f['iceprev'],'checkpoint')
        ns['advance'](s,dt)
    form.Island.advance=adv
    for seed in sys.argv[1:]:trial(int(seed))
