"""Rebuild one full geological history. No seed filtering, early stopping or scoring feedback."""
import os,sys,time,argparse,json
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'engine'))
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
import numpy as np,form
# Coarser time steps are limited to early formation phases. Compare --profile reference.
# A step near the period of the original orbital forcing would alias it.
# Before northern glaciation resolve the long trend, retaining orbital ice cycles after 2.7 Ma.
PLAN=[[(120.,-2.7e6,25000.,-1.1e7)],[(120.,-1.2e6,10000.)],[(60.,-.2e6,5000.)],
      [(30.,-.06e6,1750.)],[(30.,-.022e6,750.)],[(20.,-.016e6,500.),(20.,0.,400.)]]
def main():
 a=argparse.ArgumentParser()
 a.add_argument('seed',type=int)
 a.add_argument('--profile',choices=['standard','half','reference'],default='standard')
 a.add_argument('--level',default=1.,type=float)
 a.add_argument('--folder',type=Path,default=root/'runs')
 a.add_argument('--stage',type=int,default=6)
 o=a.parse_args()
 directory=o.folder/str(o.seed)
 if (directory/'stage1.npz').exists():raise SystemExit('Use a fresh --folder to keep raw results separate')
 plan=form.PLAN if o.profile=='reference' else PLAN
 if o.profile=='half':plan=[[(p,e,dt/2,*aa) for p,e,dt,*aa in stage] for stage in plan]
 form.lib=form.Timed(form.lib)
 wall=time.time();cpu=time.process_time()
 obj=form.Island(o.seed,directory,level=o.level)
 info=dict(drift_mode=os.environ.get('ICE_DRIFT_MODE','standard'),profile=o.profile,seed=o.seed,physical_plan=plan[:o.stage],relative_rain=o.level,stages=[])
 for ix,stage in enumerate(plan[:o.stage],1):
    obj.run(stage)
    obj.save(f'stage{ix}')
    record=dict(stage=ix,nodes=obj.mesh.N,wall_s=time.time()-wall,cpu_s=time.process_time()-cpu,kernel_times=dict(form.lib.t))
    info['stages'].append(record)
    print('STAGE',json.dumps(record),flush=True)
    (directory/'timing.json').write_text(json.dumps(info,indent=2))
    form.lib.t.clear()
if __name__=='__main__':main()
