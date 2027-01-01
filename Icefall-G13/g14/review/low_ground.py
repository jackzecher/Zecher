"""What is today's low ground made of? Replays a history with read-only tracers and sorts today's land by height and slope.
Run:  python low_ground.py BUILD SEED REFERENCE OUT.json      as hill_ledger.py. The saved stages must come out bit for bit, so this is the same history, not a new one.
Tracers ride on the ground as extra fields. The engine interpolates them when the grid changes, like its own books. Nothing reads them.
  dry     years since the spot was last under the sea, by the first routing of each step
  rk_*    metres of rock taken from 1.2 million years ago on: sea, soil (rock turned to soil), rivers (and moving banks), ice, falls (slides and debris flows)
  up_*    net metres of ground added (or taken, below 0) from 200,000 years ago on: sea (waves, river mouths, drift, beach and lake sand, dunes), river (rivers and banks), hill (creep, slips, slides, settling, debris flows), ice (moraine, ice)
Kinds of ground, in this order, so that every spot has one:
  lake      water stands there            new       under the sea within the last 20,000 years
  raised    not new, under the sea within the last 135,000 years, so since the start of the last high sea level
  fill      never since then, at least 5 m of loose cover          thin      never since then, less than 5 m
"""
import ctypes as ct, json, os, sys, tempfile, time
from pathlib import Path
import numpy as np
from hill_ledger import Ledger, slope

ROCK = dict(coast13='sea', creep='soil', fluvial13='rivers', lateral='rivers', slides='falls', chutes='falls')
LIFT = dict(coast13='sea', mouths13='sea', drift='sea', dunes='sea', spread_pc='sea', fluvial13='river', lateral='river', creep='hill', slips='hill', slides='hill', repose='hill', chutes='hill', dump='ice')
RK, UP = ('sea', 'soil', 'rivers', 'ice', 'falls'), ('sea', 'river', 'hill', 'ice'); BAND = [2, 20, 60, 120, 200, 600]; KIND = ('lake', 'new', 'raised', 'fill', 'thin')


class Tracers(Ledger):
    def around(s, k, f, *a):
        F = s.isl.f
        if 'x_dry' not in F: return f(*a)
        b, d = F['bed'].copy(), F['sed'].copy(); r = f(*a); db = F['bed'] - b; rock = (d - b) - (F['sed'] - F['bed']); g = ROCK.get(k)   # rock = how far bed - sed came down
        if g: q = rock; n = 'x_rk_' + g; F[n] += np.where(s.H, 0, q) if k == 'fluvial13' else q; F['x_rk_ice'] += np.where(s.H, q, 0) if k == 'fluvial13' else 0.
        if s.isl.t >= -200001: g = LIFT[k]; F['x_up_' + g] += np.where(s.H, 0, db) if k == 'fluvial13' else db; F['x_up_ice'] += np.where(s.H, db, 0) if k == 'fluvial13' else 0.
        return r
    def creep(s, *a): return s.around('creep', s.lib.creep, *a) if s.on else s.lib.creep(*a)
    def route(s, *a):
        r = s.lib.route(*a)
        if s.on and s.fresh:
            s.fresh = False; F = s.isl.f; s.H = s.arr(a[5]).copy() > 5; oc = s.arr(a[8], ct.c_uint8) == 1
            if 'x_dry' in F: F['x_dry'] = np.where(oc, 0., F['x_dry'] + s.dt)
        return r
    def step(s, advance, dt):
        F, N = s.isl.f, s.isl.mesh.N; s.dt, s.on, s.fresh = dt, True, True
        if s.isl.t >= -1.2e6 - 1 and 'x_dry' not in F: F['x_dry'] = np.where(F['bed'] > s.sea(), 3e5, 0.); F.update({'x_rk_' + k: np.zeros(N) for k in RK}); F.update({'x_up_' + k: np.zeros(N) for k in UP})
        r = advance(dt); s.on = False; return r


def table(I, sea=0.):
    """Today's land by height band and slope. Shares in percent of the area of the class."""
    M, F, L = I.mesh, I.f, I.last; A, b, sd = M.area, F['bed'], F['sed']; a = slope(M.xy, M.tri, b); land = (L['ocean'] == 0) & (b > sea); lake = L['mode'] == 2; dry = F['x_dry']
    kind = np.select([lake, dry < 2e4, dry < 1.35e5, sd >= 5], [0, 1, 2, 3], 4); rk = np.array([F['x_rk_' + k] for k in RK]); up = np.array([F['x_up_' + k] for k in UP]); out = {}
    for lo, hi in zip(BAND, BAND[1:]):
        for n, g in (('under 8', a < 8), ('8 to 20', (a >= 8) & (a < 20)), ('over 20', a >= 20)):
            m = land & (b >= lo) & (b < hi) & g; w = A[m]; T = w.sum()
            if T < 1e5: continue
            q = lambda x, p=.5: (lambda o: float(x[m][o][np.searchsorted(np.cumsum(w[o]) / T, p)]))(np.argsort(x[m])); share = lambda c: round(float(100 * w[c[m]].sum() / T), 1)
            out[f'{lo} to {hi} m, {n}'] = dict(km2=round(float(T / 1e6), 2), kind={k: share(kind == i) for i, k in enumerate(KIND)}, loose_median_m=round(q(sd), 2), loose_over_5m=share(sd >= 5), loose_over_1m=share(sd >= 1), rock_taken_by_m={k: round(float(np.average(x[m], weights=w)), 1) for k, x in zip(RK, rk)},
                largest_rock_taker={k: share(rk.argmax(0) == i) for i, k in enumerate(RK)}, ground_added_by_m={k: round(float(np.average(x[m], weights=w)), 2) for k, x in zip(UP, up)}, height_median_m=round(q(b), 1), by_kind={k: dict(km2=round(float(A[m & (kind == i)].sum() / 1e6), 2), loose_median_m=round(float(np.median(sd[m & (kind == i)])), 2), largest_rock_taker={r: round(float(100 * A[m & (kind == i) & (rk.argmax(0) == j)].sum() / max(A[m & (kind == i)].sum(), 1)), 1) for j, r in enumerate(RK)}) for i, k in enumerate(KIND) if (m & (kind == i)).any()})
    return out


def main(build, seed, ref, target):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form
    ns = {}; src = (Path(build) / 'run.py').read_text(); i = src.index('PLAN='); exec(src[i:src.index('def main')], ns); t = time.time(); tmp = tempfile.mkdtemp(); lg = Tracers(form.lib); lg.sealevel = form.world.sealevel; form.lib = lg
    class Traced(form.Island):
        def advance(s, dt, ice=True): lg.isl = s; return lg.step(super().advance, dt)
        def shot(s): pass
    I = Traced(int(seed), Path(tmp) / seed, log=False); I.say = lambda *a: None; rep = dict(seed=int(seed), same_as_saved={})
    for n, plan in enumerate(ns['PLAN'], 1):
        I.run(plan); I.hydro(); q = Path(ref) / f'stage{n}.npz'
        if q.exists():
            with np.load(q) as z: rep['same_as_saved'][str(n)] = all(np.array_equal(z['f_' + k], x) for k, x in I.f.items() if not k.startswith('x_')) and np.array_equal(z['xy'], I.mesh.xy)
        print('stage', n, rep['same_as_saved'].get(str(n)), round(time.time() - t), 's', flush=True)
    rep.update(seconds=round(time.time() - t), today=table(I)); Path(target).write_text(json.dumps(rep, indent=1)); np.savez(Path(target).with_suffix('.npz'), xy=I.mesh.xy, tri=I.mesh.tri, area=I.mesh.area, mode=I.last['mode'], ocean=I.last['ocean'], **{k: I.f[k].astype('f4') for k in I.f if k.startswith('x_') or k in ('bed', 'sed')}); form.lib = lg.lib


if __name__ == '__main__':
    main(*sys.argv[1:])
