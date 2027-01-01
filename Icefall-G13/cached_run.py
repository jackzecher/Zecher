"""Optional single-thread geometry cache. Reuse only the immobile shoreline neighbourhood
within each drift call. Compile once per invocation to a temporary file as in the paired audit.
Use 'python cached_run.py --check' to verify both operators on the first two geological steps.
Otherwise the command accepts exactly the command-line options of run.py.
"""
from pathlib import Path
import os,sys,time,tempfile,json
from validation.drift.bench import build
import numpy as np
def check(form,folder):
    import run
    standard=form.lib.drift
    for seed in (281115,321492):
        save=[]
        for label,op in [('original',standard),('cache',form.lib.trial)]:
            form.lib.drift=op
            fn=folder/(str(seed)+label)
            obj=form.Island(seed,fn,level=1.)
            pitch,_,dt,begin=run.PLAN[0][0]
            obj.run([(pitch,begin+2*dt,dt,begin)])
            obj.save('small')
            with np.load(fn/'small.npz',allow_pickle=False) as f:
                d={n:f[n] for n in f.files}
            save.append(d)
            del obj
        a,b=save
        assert set(a)==set(b)
        diff=[k for k in a if a[k].shape!=b[k].shape or a[k].dtype!=b[k].dtype or a[k].tobytes()!=b[k].tobytes()]
        print('initial two steps',seed,'fields',len(a),'different',diff,flush=True)
        assert not diff
    form.lib.drift=standard
def main():
    with tempfile.TemporaryDirectory() as scratch:
        t=time.perf_counter()
        form=build(Path(scratch))
        print('Cached drift paired build seconds',time.perf_counter()-t,flush=True)
        if sys.argv[1:]==['--check']:return check(form,Path(scratch))
        form.lib.drift=form.lib.trial
        import run
        assert run.form is form and run.form.lib.drift is form.lib.trial
        os.environ['ICE_DRIFT_MODE']='geometry-cache'
        run.main()
if __name__=='__main__':main()
