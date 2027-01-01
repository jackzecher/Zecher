"""Conservative transfer to the actual next triangle mesh after a stage-2 step."""
import argparse
import ctypes as ct
import json
import os
import resource
import sys
from stage_till import LAB
import support

if not __debug__:
    raise RuntimeError('Checks require asserts')
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
from scipy.ndimage import maximum_filter,zoom


def project(source):
    with np.load(source) as x:
        src=form.Mesh.__new__(form.Mesh)
        src.xy,src.tri,src.area=x['xy'],x['tri'],x['area']
        src.N=len(src.area)
        src.maps={}
        fields={k:x[k] for k in ('onice','inside','ice_landing')}
        bed=x['bed']
        seed=int(x['seed'])
        assert float(x['pitch'])==120.
        H=x['H']
    # Follow G13 Island.remesh and Island.ice for the next pitch. Holding
    # the ice outline fixed isolates conservative material transfer and
    # change in nominal support due to sampling, before any new advance.
    marking=src.grid(160,bed)
    dest=form.Mesh(60.,maximum_filter(marking,5)>-90.,seed)
    new=conservative.transfer(dest,src,fields)
    orig_active=src.node(H)>5.
    next_H=dest.node(np.maximum(zoom(H,320./len(H),order=1),0.))
    next_active=next_H>5.
    report=dict(seed=seed,source_nodes=src.N,target_nodes=dest.N,
        old_area_km2=float(src.area[orig_active].sum()/1.e6),
        next_area_km2=float(dest.area[next_active].sum()/1.e6),stocks={})
    for key,a in fields.items():
        before=src.area@a
        after=dest.area@new[key]
        assert min(new[key])>=0. and np.isfinite(new[key]).all()
        assert abs(after-before)<=max(.001,2.e-10*before)
        output=dict(initial_m3=before,final_m3=after,residual_m3=after-before,
            initial_max_m=a.max(),new_max_m=new[key].max())
        if key!='ice_landing':
            output.update(old_nonice_m3=src.area[~orig_active]@a[~orig_active],
                          next_nonice_m3=dest.area[~next_active]@new[key][~next_active])
        report['stocks'][key]=output
    if args.support:
        try:
            constrained,stats=support.move(lib,src,dest,fields,next_H,form.W)
        except ArithmeticError as error:
            report['support_error']=str(error)
        else:
            report['constrained']=stats
            for k,row in constrained.items():
                start=src.area@fields[k]
                end=dest.area@row
                stats[k]=dict(initial_m3=start,final_m3=end,
                    minimum_m=row.min(),maximum_m=row.max(),residual_m3=end-start,
                    airborne_m3=dest.area[~next_active]@row[~next_active],
                    absolute_reallocation_m3=.5*dest.area@abs(row-new[k]))
                if start>0.:
                    old_point=((src.area*fields[k])@src.xy)/start
                    new_point=((dest.area*row)@dest.xy)/end
                    stats[k]['centroid_shift_m']=np.linalg.norm(new_point-old_point)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build')
    parser.add_argument('--seeds',type=int,nargs='+',default=[321492,281115])
    parser.add_argument('--support',action='store_true')
    parser.add_argument('--stage',type=int,choices=[1,2],default=2)
    parser.add_argument('--years',type=float,default=2500.)
    args=parser.parse_args()
    path=LAB/args.build
    sys.path.insert(0,str(path/'engine'))
    import form,conservative
    if args.support:
        lib=ct.CDLL(str(path/'engine/support.so'))
        print(support.controls(lib))
    reports=[]
    for seed in args.seeds:
        report=project(path/f'interface-{seed}-{args.stage}-{args.years:g}.npz')
        reports.append(report)
        print(seed,report['source_nodes'],report['target_nodes'],
              {k:row['residual_m3'] for k,row in report['stocks'].items()},flush=True)
    (path/f'remesh-{args.stage}-{args.years:g}.json').write_text(json.dumps(dict(runs=reports,stage=args.stage,years=args.years,
        max_rss_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.),
        indent=1,allow_nan=False)+'\n')
    assert all('support_error' not in r for r in reports)
