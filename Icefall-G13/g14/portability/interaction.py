"""Complete grouped substitution table at the frozen shoreline input, without evolving hybrids."""
import argparse, itertools, json
from pathlib import Path
from shore_probe import replay,setup

FIELDS=('bed','sed','mob','pot')

def terms(np,f):
    bed,sed,mob,pot=[f[k] for k in FIELDS]
    u=np.repeat(np.arange(len(bed)),np.diff(f['p']))
    v=f['nb']
    use=u<v
    u,v=u[use],v[use]
    raw=(mob>.03)&(mob*25000.>.05*f['area'])&(sed>1e-4)
    nearby=raw.copy()
    nearby[u[raw[v]]]=True
    nearby[v[raw[u]]]=True
    # Upwind choice and active coefficient used to assemble the symmetric matrix.
    height=bed+pot
    moving=np.where((mob>0.)&(sed>1.e-4),mob*np.minimum(1.,sed/.5),0.)
    diff=height[u]-height[v]
    speed=np.where(nearby[u]&nearby[v],np.where(diff>0,moving[u],
          np.where(diff<0,moving[v],.5*(moving[u]+moving[v]))),0.)
    return dict(raw=raw,active=nearby,diff=diff,mov=moving,speed=speed,u=u,v=v)

def test(np,form,work,n,step):
    def read(i):
        with np.load(work/f'a{i}-{step}.npz') as d:return dict(d)
    a=read(0);b={**a,**read(n)}
    left,right=[terms(np,f) for f in (a,b)]
    assert np.array_equal(left['u'],right['u'])
    edges=np.flatnonzero((np.sign(left['diff'])!=np.sign(right['diff']))&
                         (np.maximum(left['speed'],right['speed'])>0))
    flags={k:int(np.sum((left[k]>0.)!=(right[k]>0.))) for k in ('raw','active','speed','mov')}
    witness=[]
    for i in edges[np.argsort(abs(left['speed'][edges]-right['speed'][edges]))[::-1][:8]]:
        u,v=int(left['u'][i]),int(left['v'][i])
        w=dict(pair=[u,v])
        for j,(q,f) in enumerate([(left,a),(right,b)]):
            w[j]=dict(upwind_speed=float(q['speed'][i]),difference=float(q['diff'][i]),
                  mobility=q['mov'][[u,v]].tolist(),sed_m=f['sed'][[u,v]].tolist())
        witness.append(w)
    base=a['result']-a['bed']
    compare=b['result']-b['bed']
    i=int(np.argmax(abs(base-compare)))
    rows=[]
    for mask in itertools.product((False,True),repeat=4):
        f=dict(a)
        swap=[k for k,t in zip(FIELDS,mask) if t]
        for k in swap:f[k]=b[k]
        z,s,m=replay(np,form,f)
        if not swap: np.testing.assert_array_equal(z,a['result'])
        d=(z-f['bed'])-base
        rows.append(dict(swap=swap,delta_peak_m=float(abs(d).max()),signed_at_witness_m=float(d[i]),
                       remaining_peak_m=float(abs(z-f['bed']-compare).max()),
                       iterations=int(m[-1]),true_residual_m=float(m[3])))
    return dict(n=n,step=step,flags=flags,flipped=len(edges),witnesses=witness,
        location=i,coordinates=a['xy'][i].tolist(),native=a['diagnostics'].tolist(),
        trial=b['diagnostics'].tolist(),input_max={k:float(abs(a[k]-b[k]).max()) for k in FIELDS},
        rows=rows)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['build','root','work']:p.add_argument(k,type=Path)
    args=p.parse_args()
    np,form,_=setup(args.build,args.root,0)
    results=[test(np,form,args.work,n,step) for n in [1,2,3] for step in [9,50,73]]
    print(json.dumps(results,indent=1,allow_nan=False))
