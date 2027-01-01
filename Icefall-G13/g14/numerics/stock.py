"""Additional negative control for the *other* deferred queue in G13.

All material that has reached a fan, bank toe, slope failure terminus or ice
surface becomes explicit solid storage in this experiment. Previously queued
material enters the same settling law. No location or seed dependent treatment.
Run after the base build, using the same input states as trial.py.
"""
import argparse
from pathlib import Path
import trial
from build import HERE,LAB,fragment,once


def closure(src,switches):
    original=trial.transform_base(src,switches)
    if 'solid' not in switches:
        return original
    route=fragment(original,'        n=lib.route(', '        run,fast,wb=')
    # Carry the original transfer stock through one unambiguous inventory
    # boundary. If it previously sat on ice, release is recovered in the same
    # gravity step when that support melts.
    initialization='''        pend=f.setdefault('pend',np.zeros(N))
        on=f.setdefault('onice',np.zeros(N))
        vp0=float(pend@A)
        on0=float(on@A)
        if pend.any():
            f['onice']+=pend
            material.move(s,lib,v,d,H,(H>5)&(ocean==0),'prior_local')
'''+route.replace('        n=lib.route','            n=lib.route')
    original=once(original,route,route+initialization)
    legacy=fragment(original,"        pend=f.setdefault('pend',np.zeros(N)); gs=pend*A/dt;",
                    "        gs=gs-np.where(iced,q['fm']*gl*A/dt,0.)")
    original=once(original,legacy,'''        gs=np.zeros(N)
        gone=0.
''')
    original=once(original,"        f['pend']=vol/A; dp=vol.sum()-vp0+gone",'''        f['pend']=np.zeros(N)
        f['onice']+=vol/A
        material.move(s,lib,v,d,H,iced,'local')
        dp=vol.sum()-vp0+gone''')
    return original


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('release',type=Path)
    parser.add_argument('--levels',nargs='+',type=int,choices=(1,2,4,8),default=[1,2])
    parser.add_argument('--repeats',type=int,default=1)
    parser.add_argument('--seeds',nargs='+',type=int,choices=(321492,281115),default=[321492,281115])
    parser.add_argument('--variants',nargs='+',choices=(*trial.VARIANTS,'stock'),
                        default=['repose','clock','debris','cadence','shield','fresh',
                                 'trial','refreshed','stock'])
    args=parser.parse_args()
    if any(b!=2*a for a,b in zip(args.levels,args.levels[1:])):
        parser.error('provide consecutive doublings')
    trial.transform_base=trial.transform
    trial.transform=closure
    trial.VARIANTS['stock']=trial.VARIANTS['refreshed']|{'solid'}
    for seed in args.seeds:
        trial.world.Geology.cache_clear()
        for variant in args.variants:
            trial.evaluate_set(seed,args.release/str(seed)/'stage5.npz',variant,args.levels,args.repeats)
