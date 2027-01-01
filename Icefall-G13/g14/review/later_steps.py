"""Where do full and half steps part after stage 1? Runs stages 2 and 3 (2.7 million to 200,000 years ago) from one saved state at the end of stage 1, with chosen step lengths, and books every process.
Run:  python later_steps.py BUILD STAGE1.npz OUT STEP2 STEP3 [draw=N] [options of steps.py that split one process: river=N, slides=N, creep=N, sandevery=N, upliftevery=N] [rain=1]
Standard steps are 10000 and 5000 years. BUILD is a full build with its repairs, and the options act on top of it. Engine files are not changed. draw shifts every random seed. rain=1 makes the rain map new in every step instead of every fourth.
Writes later.json: per stage the measures of early_table.py, and per process in km3 over the whole model: rock removed, ground lowered, ground raised. The state files are removed again after scoring.
The loaded state has no memory of soil loss in the step before, so the standard run need not equal the whole history exactly. All runs here start alike.
"""
import json, re, sys, time
from pathlib import Path
import steps


def main(build, state, out, a, b, *opt):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form, world; from early_table import score
    out = Path(out); out.mkdir(parents=True); o = dict(x.split('=') for x in opt); sp = steps.Split(form.lib, form, o); I = form.Island.load(state, out); I.shot = lambda: None; I.snap = {}; go = I.advance
    def advance(dt):
        sp.isl_dt = dt
        if 'rain' in o: I.rainN = None
        return go(dt)
    I.advance = advance; rep = dict(seed=I.seed, build=Path(build).name, steps=[float(a), float(b)], options=opt, stages=[]); t = time.time()
    for n, plan in ((2, (120., -1.2e6, float(a))), (3, (60., -2e5, float(b)))):
        bk = form.lib = steps.Books(sp, int(o.get('draw', 0))); bk.isl = sp.isl = I; k = len(I.led); I.run([plan]); I.save('end'); f = out / 'end.npz'; q = score(f, world.sealevel(float(I.t))); f.unlink(); (out / 'end-hist.npz').unlink(missing_ok=True); L = I.led[k:]
        rep['stages'].append(dict(stage=n, seconds=round(time.time() - t, 1), steps=len(L), exported_km3=sum(r[4] for r in L) / 1e9, uplift_km3=sum(r[3] for r in L) / 1e9, mean_sea_m=sum(r[1] * r[2] for r in L) / sum(r[2] for r in L), land_km2_over_time=sum(r[14] * r[2] for r in L) / sum(r[2] for r in L), ice_cut_km3=sum(r[19] for r in L) / 1e9, worst_mass_error=max(abs(r[6]) for r in L), **{k: q[k] for k in q if isinstance(q[k], float)},
            movers={k: dict(zip(('rock_removed', 'lowered', 'raised'), (round(x, 3) for x in v))) for k, v in bk.sum.items()})); (out / 'later.json').write_text(json.dumps(rep, indent=1)); q = rep['stages'][-1]
        print(I.seed, a, b, *opt, 'stage', n, 'height %.1f land %.1f |' % (q['mean_height_m'], q['land_km2']), ' '.join('%s %.2f' % (k, v['rock_removed']) for k, v in q['movers'].items() if abs(v['rock_removed']) > .005), '| %.0f s' % q['seconds'], flush=True)


if __name__ == '__main__': main(*sys.argv[1:])
