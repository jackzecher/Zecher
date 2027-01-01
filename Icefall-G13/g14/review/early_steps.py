"""One whole history with the steps of stages 1 to 3 halved and the later stages as they are. For GPT task 19.
Run:  python early_steps.py BUILD SEED FOLDER [stages=1,2,3]
Same stage ends, sea level and climate dates. After stage 3 the step counter is set to the number the standard run has there, so that the later stages draw the same random numbers and update rain in the same steps. Engine files are not changed.
"""
import json, os, sys, time
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ[k] = '1'


def main(build, seed, folder, which='stages=1,2,3'):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form
    ns = {}; src = (Path(build) / 'run.py').read_text(); i = src.index('PLAN='); exec(src[i:src.index('def main')], ns); half = {int(x) for x in which.split('=')[1].split(',')}; out = Path(folder) / seed; assert not out.exists(), 'use a fresh folder'
    plan = [[(p, e, dt / 2 if n in half else dt, *a) for p, e, dt, *a in s] for n, s in enumerate(ns['PLAN'], 1)]; form.lib = form.Timed(form.lib); t = time.time(); c = time.process_time(); I = form.Island(int(seed), out); info = dict(seed=int(seed), halved_stages=sorted(half), physical_plan=plan, stages=[]); begin = -1.1e7; count = 0
    for n, (s, old) in enumerate(zip(plan, ns['PLAN']), 1):
        I.run(s); made = I.step
        for p, e, dt, *_ in old: count += round((e - begin) / dt); begin = e
        I.step = count; I.save(f'stage{n}'); info['stages'].append(dict(stage=n, nodes=I.mesh.N, steps_made=made, counter_set_to=count, wall_s=time.time() - t, cpu_s=time.process_time() - c, worst_mass_error=max(abs(r[6]) for r in I.led))); (out / 'timing.json').write_text(json.dumps(info, indent=1)); print('STAGE', json.dumps(info['stages'][-1]), flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
