"""Where do full and half steps part after stage 1? Runs stages 2 and 3 (2.7 million to 200,000 years ago) from one saved state at the end of stage 1, with chosen step lengths, and books every process.
Run:  python later_steps.py BUILD STAGE1.npz OUT STEP2 STEP3 [draw=N] [options of steps.py that split one process: river=N, slides=N, creep=N, sandevery=N] [rain=1] [only3=1] [reposeevery=N] [until=YEAR] [soilbook=1] [loss=rate|stripped]
Standard steps are 10000 and 5000 years. BUILD is a full build with its repairs, and the options act on top of it. Engine files are not changed. draw shifts every random seed. rain=1 makes the rain map new in every step instead of every fourth. only3=1 leaves stage 2 as it is, so that the other options act in stage 3 alone. until=-1e6 ends stage 3 at that date, for short tests. reposeevery=N lets loose slopes settle to their angle of rest only in every Nth step. loss changes, in stage 3 only, how soil_follow.py carries the soil loss of the last step into the soil making of this one: rate as metres per year instead of as a share of the soil, stripped does so only where less than 5% of the soil was left. soilbook=1 books soil making in stage 3 by the thickness of soil a point has when its step makes soil: area times time in km2 million years, rock that bare ground there would lose in km3, the same after the factor exp(-soil / 0.45 m), rock really made into soil. bare: the same four for ground with less than 5 cm, by the process that last took its soil below 5 cm, the last row if none did. moved: per process, ground lowered and raised on the land of the step, km3. high: the four for ground with less than 5 cm by height above the lowest ground that makes soil.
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


def follow(mode):
    """soil_follow.py with the loss of the last step as a rate. A share cannot tell how long a stripped point was bare: it takes the soil to be gone at once."""
    def by_rate(s, skip, prod, dt, h0=.45):
        N = s.mesh.N; P = prod.copy(); on = (skip == 0) & (P > 0); s0 = s.f['sed'].copy(); k, r = np.zeros(N), np.zeros(N); had = getattr(s, 'had', None)
        if had is not None and len(had) == N:
            m = on & (had > 1e-6); lost = np.zeros(N); lost[m] = np.maximum(had[m] - s0[m], 0); flat = m if mode == 'rate' else m & (s0 < .05 * had)
            r[flat] = lost[flat] / s.span; m = m & ~flat; k[m] = -np.log(np.maximum(1 - lost[m] / had[m], 1e-9)) / s.span
        i = np.flatnonzero(on & (s0 < 5) & ((k > 0) | (r > 0))); z = s0[i].copy(); made = np.zeros(len(i)); parts = 32 if dt > 3000 else 8; h = dt / parts; keep = np.exp(-k[i] * h)
        for _ in range(parts): g = h0 * np.log1p(P[i] * h * np.exp(-z / h0) / h0); made += g; z = np.maximum((z + g) * keep - r[i] * h, 0)
        plain = h0 * np.log1p(P * dt * np.exp(-s0 / h0) / h0); G = plain.copy(); G[i] = np.maximum(made, plain[i]); P[i] = h0 * np.expm1(G[i] / h0) * np.exp(s0[i] / h0) / dt
        s.had = np.where(on, s0 + G, 0.); s.span = dt; return P
    return by_rate


class Soil:
    THICK = (-1e9, .01, .05, .1, .2, .3, .45, .6, .8, 1, 1.5, 2, 5, 1e9)
    HIGH = (-1e9, 1, 2, 3, 6, 11, 21, 51, 101, 201, 401, 1e9)
    def __init__(s, lib, I, plain):
        s.lib, s.isl, s.book = lib, I, np.zeros((4, len(s.THICK) - 1)); s.who = np.zeros(0, int); s.on = np.zeros(0, bool); n = len(steps.MOVERS); s.bare, s.moved, s.high = np.zeros((4, n + 1)), np.zeros((2, n)), np.zeros((4, len(s.HIGH) - 1))
        def follow(skip, prod, dt, *a): s.base = np.where(skip == 0, prod, 0.); s.dt = dt; s.on = skip == 0; return plain(I, skip, prod, dt, *a)
        I.follow = follow
    def __getattr__(s, k):
        g = getattr(s.lib, k); return (lambda *a: s.watch(k, g, a)) if k in steps.MOVERS else g
    def watch(s, k, g, a):
        f, A, i = s.isl.f, s.isl.mesh.area, steps.MOVERS.index(k); h, b = f['sed'].copy(), f['bed'].copy(); r = g(*a)
        if len(s.who) != len(h): s.who = np.full(len(h), len(steps.MOVERS))
        s.was = s.who.copy() if k == 'creep' else None; s.who[(h >= .05) & (f['sed'] < .05)] = i
        if len(s.on) == len(h): x = ((f['bed'] - b) * A / 1e9)[s.on]; s.moved[0, i] -= x[x < 0].sum(); s.moved[1, i] += x[x > 0].sum()
        return r
    def creep(s, *a):
        f, A = s.isl.f, s.isl.mesh.area; h = f['sed'].copy(); b0 = f['bed'].copy(); low = b0[s.on].min(); rock = b0 - h; r = s.watch('creep', s.lib.creep, a); last = s.was; made = rock - f['bed'] + f['sed']
        for i, w in enumerate((A * s.dt / 1e12, s.base * s.dt * A / 1e9, s.base * np.exp(-np.maximum(h, 0) / .45) * s.dt * A / 1e9, made * A / 1e9)):
            s.book[i] += np.histogram(h[s.on], s.THICK, weights=w[s.on])[0]; m = s.on & (h < .05); s.bare[i] += np.bincount(last[m], w[m], s.bare.shape[1]); s.high[i] += np.histogram(b0[m] - low, s.HIGH, weights=w[m])[0]
        return r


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
        std = (1e4, 5e3)[n - 2]; trace = []; sp = steps.Split(lib, form, {} if n == 2 and 'only3' in o else o); mid = Rests(sp, int(o['reposeevery'])) if n == 3 and 'reposeevery' in o else sp; mid.isl = I; way = follow(o['loss']) if n == 3 and 'loss' in o else type(I).follow; I.follow = way.__get__(I); mid = book = Soil(mid, I, way) if n == 3 and 'soilbook' in o else mid; bk = form.lib = steps.Books(mid, int(o.get('draw', 0))); bk.isl = sp.isl = I; k = len(I.led); I.run([plan]); I.save('end'); f = out / 'end.npz'; q = score(f, world.sealevel(float(I.t))); f.unlink(); (out / 'end-hist.npz').unlink(missing_ok=True); L = I.led[k:]
        rep['stages'].append(dict(stage=n, bands=bands(I, world.sealevel(float(I.t))), trace=trace, **(dict(soil_edges=Soil.THICK[1:-1], soil=book.book.round(5).tolist(), movers_order=steps.MOVERS, bare=book.bare.round(5).tolist(), moved=book.moved.round(5).tolist(), high_edges=Soil.HIGH[1:-1], high=book.high.round(5).tolist()) if n == 3 and 'soilbook' in o else {}), seconds=round(time.time() - t, 1), steps=len(L), exported_km3=sum(r[4] for r in L) / 1e9, uplift_km3=sum(r[3] for r in L) / 1e9, mean_sea_m=sum(r[1] * r[2] for r in L) / sum(r[2] for r in L), land_km2_over_time=sum(r[14] * r[2] for r in L) / sum(r[2] for r in L), ice_cut_km3=sum(r[19] for r in L) / 1e9, worst_mass_error=max(abs(r[6]) for r in L), **{k: q[k] for k in q if isinstance(q[k], float)},
            movers={k: dict(zip(('rock_removed', 'lowered', 'raised'), (round(x, 3) for x in v))) for k, v in bk.sum.items()})); (out / 'later.json').write_text(json.dumps(rep, indent=1)); q = rep['stages'][-1]
        print(I.seed, a, b, *opt, 'stage', n, 'height %.1f land %.1f |' % (q['mean_height_m'], q['land_km2']), ' '.join('%s %.2f' % (k, v['rock_removed']) for k, v in q['movers'].items() if abs(v['rock_removed']) > .005), '| %.0f s' % q['seconds'], flush=True)


if __name__ == '__main__': main(*sys.argv[1:])
