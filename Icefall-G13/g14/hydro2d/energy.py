"""Challenge the imposed inlet with a critical-flow sensitivity and a supply cut.

No edits to the input bed, water tables or reference observer. SI everywhere.
"""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
from flume import G,evolve,HERE
from trial import inlet_at

def critical(z,dx,q):
    """Global minimum stage + velocity head on a piecewise constant cross section.

    On an interval with k inundated strips, area = k dx (stage - mean_z).
    Its minimum is analytic. Inspect every interval, including both endpoints.
    """
    z=np.asarray(z,float)
    if z.ndim!=1 or not len(z) or not np.isfinite(z).all() or not (dx>0 and q>0 and np.isfinite(dx+q)):
        raise ValueError('section')
    z0=z.min()
    b=np.sort(z-z0)
    k=np.arange(1,len(b)+1)
    width=k*dx
    m=b.cumsum()/k
    opt=m+np.cbrt((q/width)**2/G)
    candidate=np.clip(opt,b,np.r_[b[1:],np.inf])
    area=width*(candidate-m)
    head=np.full(len(b),np.inf)
    ok=area>0
    head[ok]=candidate[ok]+(q/area[ok])**2/(2*G)
    j=head.argmin()
    h=np.maximum(0.,candidate[j]-(z-z0))
    u=q/(dx*h.sum())
    return h,u,float(z0+candidate[j]+u*u/(2*G))

def alternative(a):
    z=a['z'][:,0].astype(float)
    q=float(a['q']); dx=float(a['dx']); w=float(a['half_width'])
    within=np.abs(a['across'])<=w
    h,u,head=critical(z[within],dx,q)
    source=np.zeros((len(z),3))
    source[within,0]=h
    source[within,1]=h*u
    observed,old=inlet_at(a)
    info=dict(i=int(a['i']),dx=dx,q=q,width=2*w,
              critical_head=head,critical_u=float(u),critical_active_m=float(dx*(h>0).sum()),
              critical_bands=int(np.count_nonzero(np.diff(np.r_[0,h>0,0]))//2),status=old['inlet'])
    if observed is not None:
        oldhead=np.average(z+observed[:,0],weights=observed[:,1])+old['entry_velocity_head_m']
        info.update(observed_head=float(oldhead),observed_u=float(old['entry_v_mps']),
                    observed_Fr=old['entry_Fr'],head_delta_m=float(head-oldhead),
                    measured_flux_outside=float(observed[~within,1].sum()*dx/q))
    return source,info

def trial(path,cut=False,rough=.043):
    with np.load(path) as f:
        a={k:f[k] for k in f.files}
    src,info=alternative(a)
    if cut:
        src,_=inlet_at(a)
    info.update(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        mode='measured-cut' if cut else 'critical-cut',n=rough)
    if src is None:return info
    d,q=info['dx'],info['q']
    z=a['z'].astype(float)
    state=np.zeros(z.shape+(3,))
    rows=[]
    for step in range(8):
        supply=step<4
        state,r,flux=evolve(z,state,d,6.,(3,1,1,1) if supply else (1,1,1,1),
                             src if supply else None,rough,band=float(a['half_width']))
        if abs(r['inflow']-6.*q*int(supply))>1.e-9*q:raise ArithmeticError('supply')
        if abs(flux.sum()-r['east'])>1.e-9*q:raise ArithmeticError('outlet')
        keep=['before','after','west','east','south','north','middle','inflow','residual','correction','inner_exit','peak_mps']
        rows.append({k:r[k] for k in keep})
    info.update(windows=rows)
    return info

def batch(source,dest,dx,ids,cut):
    dest.mkdir(exist_ok=True,parents=True)
    code={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in ('energy.py','swe.cpp','trial.py','flume.py')}
    for j in ids:
        p=source/f'{j:02d}-{dx}.npz'
        out=dest/(p.stem+('-observed' if cut else '-critical')+'.json')
        if out.exists():
            r=json.loads(out.read_text())
            if r['code']!=code or r['source_sha256']!=hashlib.sha256(p.read_bytes()).hexdigest():
                raise ValueError('changed experiment')
            continue
        r=trial(p,cut)
        r['code']=code
        tmp=out.with_suffix('.part')
        tmp.write_text(json.dumps(r,indent=1,allow_nan=False)+'\n')
        tmp.replace(out)
        w=r.get('windows')
        print(j,r['i'],r['status'],(round(w[3]['east']/(6.*r['q']),4),round(w[-1]['after']/w[3]['after'],4)) if w else '-',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--dx',type=int,choices=(5,10),default=10)
    p.add_argument('--ids',type=int,nargs='+',default=range(12))
    p.add_argument('--cut',action='store_true',help='Original measured inflow then cut. Otherwise critical inflow then cut.')
    a=p.parse_args()
    batch(a.source,a.output,a.dx,a.ids,a.cut)
