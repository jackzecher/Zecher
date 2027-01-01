"""Profile the first eight 60 m steps from an existing 120 m development state.
No generated outputs, checkpoint replacement, reselection, or mutation of archived files.
"""
from pathlib import Path
import os,sys,argparse,cProfile,pstats,time,tempfile
sys.dont_write_bytecode=True
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[key]='1'
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'engine'))
from speed.from_b import load_b
form=load_b()
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('stage2',type=Path)
p.add_argument('--steps',type=int,choices=range(4,9),default=8)
p.add_argument('--out',type=Path,default=root/'evidence'/'solver'/'step-profile.txt')
args=p.parse_args()
args.out.parent.mkdir(exist_ok=True,parents=True)
with tempfile.TemporaryDirectory(dir=args.out.parent) as dest,args.out.open('w') as report:
    planet=form.Island.load(args.stage2,dest)
    assert planet.t==-1200000 and planet.pitch==120
    form.lib=form.Timed(form.lib)
    t0=time.process_time()
    planet.pitch=60.
    planet.remesh(60.)
    print('Remesh CPU seconds, excluded',time.process_time()-t0,file=report)
    form.lib.t.clear()
    profile=cProfile.Profile(timer=time.process_time)
    before=time.process_time()
    wall=time.perf_counter()
    profile.enable()
    for _ in range(args.steps):planet.advance(5000.)
    profile.disable()
    print('Seed',planet.seed,'nodes',planet.mesh.N,'steps',args.steps,'step 5000 years',file=report)
    print('CPU seconds',time.process_time()-before,'wall seconds',time.perf_counter()-wall,file=report)
    print('Timed kernels, wall seconds',file=report)
    for k,v in sorted(form.lib.t.items(),key=lambda kv:-kv[1]):print(k,v,file=report)
    pstats.Stats(profile,stream=report).strip_dirs().sort_stats('cumtime').print_stats(45)
    planet.log.close()
print(args.out.read_text()[:3700])
