"""Does the length of the time step change the island? Form stage 1 (11 to 2.7 million years ago) from nothing with a chosen step and book every process.
Run:  python steps.py BUILD SEED OUT STEP [draw=N]      STEP in years, 25000 is the standard. draw shifts every random seed. Engine files are not changed.
Per process, in km3 over the whole domain: rock removed, ground lowered (sum over places that went down in the call) and ground raised. Ends with land area, mean and highest land, and the sea level used.
"""
import ctypes as ct, json, os, sys, time
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ[k] = '1'
import numpy as np

MOVERS = 'fluvial13 dump lateral chutes slips creep slides repose coast13 mouths13 drift spread_pc'.split()


class Books:
    def __init__(s, lib, draw): s.lib, s.draw, s.isl, s.sum, s.calls = lib, draw, None, {}, {}
    def __getattr__(s, k):
        f = getattr(s.lib, k)
        def call(*a):
            if s.draw: a = tuple(ct.c_uint64(x.value + s.draw * 10 ** 12) if isinstance(x, ct.c_uint64) else x for x in a)
            if k not in MOVERS: return f(*a)
            F = s.isl.f; b, d = F['bed'].copy(), F['sed'].copy(); r = f(*a); A = s.isl.mesh.area; g = (F['bed'] - b) * A / 1e9; rk = (F['bed'] - F['sed'] - b + d) * A / 1e9
            q = s.sum.setdefault(k, [0., 0., 0.]); q[0] -= rk.sum(); q[1] -= g[g < 0].sum(); q[2] += g[g > 0].sum(); s.calls[k] = s.calls.get(k, 0) + 1; return r
        return call


def main(build, seed, out, step, *opt):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form
    out = Path(out); out.mkdir(parents=True); bk = form.lib = Books(form.lib, int(dict(x.split('=') for x in opt).get('draw', 0))); I = form.Island(int(seed), out); bk.isl = I; I.shot = lambda: None; I.snap = {}; t = time.time(); err = []; go = I.advance; trace = []
    def advance(dt):
        r = go(dt); err.append(abs(r[6])); b, A = I.f['bed'], I.mesh.area; L = b > 0
        if len(err) % max(1, round(500000 / float(step))) == 0: trace.append([float(I.t), round(float(A[L].sum() / 1e6), 2), round(float((b * A)[L].sum() / A[L].sum()), 1), round(float(b.max()), 1)])
        return r
    I.advance = advance; I.run([(120., -2.7e6, float(step), -1.1e7)]); b, A, f = I.f['bed'], I.mesh.area, I.f; L = b > 0
    rep = dict(seed=int(seed), step=float(step), options=opt, steps=len(err), nodes=len(b), seconds=round(time.time() - t, 1), worst_mass_error=max(err), land_km2=float(A[L].sum() / 1e6), mean_height=float((b * A)[L].sum() / A[L].sum()), highest=float(b.max()),
        land_above_200m_km2=float(A[b > 200].sum() / 1e6), loose_km3=float((f['sed'] * A).sum() / 1e9), loose_on_land_km3=float((f['sed'] * A)[L].sum() / 1e9), uplift_km3=float((f['cum'] * A).sum() / 1e9), movers={k: dict(zip(('rock_removed', 'lowered', 'raised'), (round(x, 3) for x in v))) for k, v in bk.sum.items()}, trace_year_land_mean_max=trace)
    (out / 'run.json').write_text(json.dumps(rep, indent=1)); I.save('stage1'); (out / 'stage1-hist.npz').unlink(missing_ok=True)
    print(seed, step, *opt, 'land %.1f km2 mean %.0f m max %.0f m | rivers lower %.1f raise %.1f' % (rep['land_km2'], rep['mean_height'], rep['highest'], rep['movers']['fluvial13']['lowered'], rep['movers']['fluvial13']['raised']), 'err %.0e' % rep['worst_mass_error'], '%.0f s' % rep['seconds'])


if __name__ == '__main__':
    main(*sys.argv[1:])
