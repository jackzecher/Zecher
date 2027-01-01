"""Where do full and half steps part after stage 1? Runs stages 2 and 3 (2.7 million to 200,000 years ago) from one saved state at the end of stage 1, with chosen step lengths, and books every process.
Run:  python later_steps.py BUILD STAGE1.npz OUT STEP2 STEP3 [draw=N] [options of steps.py that split one process: river=N, slides=N, creep=N, sandevery=N, upliftevery=N] [rain=1] [only3=1] [reposeevery=N] [until=YEAR]
Standard steps are 10000 and 5000 years. BUILD is a full build with its repairs, and the options act on top of it. Engine files are not changed. draw shifts every random seed. rain=1 makes the rain map new in every step instead of every fourth. only3=1 leaves stage 2 as it is, so that the other options act in stage 3 alone. until=-1e6 ends stage 3 at that date, for short tests. reposeevery=N lets loose slopes settle to their angle of rest only in every Nth step.
Writes later.json: per stage the measures of early_table.py, and per process in km3 over the whole model: rock removed, ground lowered, ground raised. bands: area in km2 by height above the sea of that date, and how much of it has rock below that sea. trace: date, sea, land area and the same bands, whenever a date of the standard step is reached. The state files are removed again after scoring.
The loaded state has no memory of soil loss in the step before, so the standard run need not equal the whole history exactly. All runs here start alike.
"""
import json, re, sys, time
from pathlib import Path
import numpy as np
import steps

EDGE = (-50, -20, -10, -5, -2, 0, .5, 1, 2, 5, 10, 20, 50, 100, 200, 400, 2000)


def bands(I, sea):
    h, A = I.f['bed'] - sea, I.mesh.area; loose = I.f['bed'] - I.f['sed'] < sea
    return [[round(float(x), 3) for x in np.histogram(h[m], EDGE, weights=A[m] / 1e6)[0]] for m in (np.ones(len(h), bool), loose)]


class Rests:
    """Skips the settling of loose slopes except in every Nth step."""
    def __init__(s, lib, n): s.lib, s.n, s.isl = lib, n, None
    def __getattr__(s, k): return getattr(s.lib, k)
    def repose(s, *a): return 0. if (s.isl.step + 1) % s.n else s.lib.repose(*a)


def main(build, state, out, a, b, *opt):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form, world; from early_table import score
    out = Path(out); out.mkdir(parents=True); o = dict(x.split('=') for x in opt); lib = form.lib; sp = steps.Split(lib, form, o); I = form.Island.load(state, out); I.shot = lambda: None; I.snap = {}; go = I.advance
    def advance(dt):
        sp.isl_dt = dt
        if 'rain' in o: I.rainN = None
        r = go(dt)
        if abs(I.t / std - round(I.t / std)) < 1e-6: trace.append([float(I.t), float(r[1]), float(r[14]), *bands(I, r[1])])
        return r
    I.advance = advance; trace = []; std = 1e4; rep = dict(edges=EDGE, seed=I.seed, build=Path(build).name, steps=[float(a), float(b)], options=opt, stages=[]); t = time.time()
    for n, plan in ((2, (120., -1.2e6, float(a))), (3, (60., float(o.get('until', -2e5)), float(b)))):
        std = (1e4, 5e3)[n - 2]; trace = []; sp = steps.Split(lib, form, {} if n == 2 and 'only3' in o else o); mid = Rests(sp, int(o['reposeevery'])) if n == 3 and 'reposeevery' in o else sp; mid.isl = I; bk = form.lib = steps.Books(mid, int(o.get('draw', 0))); bk.isl = sp.isl = I; k = len(I.led); I.run([plan]); I.save('end'); f = out / 'end.npz'; q = score(f, world.sealevel(float(I.t))); f.unlink(); (out / 'end-hist.npz').unlink(missing_ok=True); L = I.led[k:]
        rep['stages'].append(dict(stage=n, bands=bands(I, world.sealevel(float(I.t))), trace=trace, seconds=round(time.time() - t, 1), steps=len(L), exported_km3=sum(r[4] for r in L) / 1e9, uplift_km3=sum(r[3] for r in L) / 1e9, mean_sea_m=sum(r[1] * r[2] for r in L) / sum(r[2] for r in L), land_km2_over_time=sum(r[14] * r[2] for r in L) / sum(r[2] for r in L), ice_cut_km3=sum(r[19] for r in L) / 1e9, worst_mass_error=max(abs(r[6]) for r in L), **{k: q[k] for k in q if isinstance(q[k], float)},
            movers={k: dict(zip(('rock_removed', 'lowered', 'raised'), (round(x, 3) for x in v))) for k, v in bk.sum.items()})); (out / 'later.json').write_text(json.dumps(rep, indent=1)); q = rep['stages'][-1]
        print(I.seed, a, b, *opt, 'stage', n, 'height %.1f land %.1f |' % (q['mean_height_m'], q['land_km2']), ' '.join('%s %.2f' % (k, v['rock_removed']) for k, v in q['movers'].items() if abs(v['rock_removed']) > .005), '| %.0f s' % q['seconds'], flush=True)


if __name__ == '__main__': main(*sys.argv[1:])
