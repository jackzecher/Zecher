"""Load that finds no way to the sea and is set down where it is: who brought it, how high does it pile up, and what is left at the end of the step? Forms stage 1 with steps.py. The island is not changed by looking.
Run:  python mouth_piles.py BUILD SEED OUT STEP [options of steps.py]      writes piles.json into OUT
Or:   python mouth_piles.py BUILD SEED OUT full [half]      runs the whole history of run.py in BUILD with the same looks and saves stages 1, 3 and 6. piles.json then has one part per stage.
      In a build with shore_turns.py the volumes cover every turn, but points, heights and thickness only the last turn of a step.
The river mouth code can only send on what lies under water at half a metre above the sea of the step and is connected to the open sea. Load on any other point stays on that point (its book 4).
waves: what the attack added to the load. river: everything else, so also what came with slides and ice. tide: sea level plus 0.5 m. Thickness is load over the area of the point.
"""
import ctypes as ct, json, sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import steps


class Piles(steps.Books):
    last = None
    def __init__(s, lib, draw): super().__init__(lib, draw); s.__dict__.update(brought=None, rows=[], tot=np.zeros(8), now=None, opening=None, worst=0., first=True); Piles.last = s
    def __getattr__(s, k):
        f = super().__getattr__(k); view = lambda q, n, c=ct.c_double: np.ctypeslib.as_array(ct.cast(q, ct.POINTER(c)), (n,))
        if k == 'route':
            def call(*a):
                r = f(*a)
                if s.first: s.opening = view(a[8], a[0], ct.c_uint8).copy(); s.first = False   # later calls in a step come from shore_turns.py
                return r
        elif k == 'coast13':
            def call(*a):
                q = view(a[13], a[0]); b = q.copy(); r = f(*a); s.brought = np.maximum(q - b, 0.) + (0. if s.brought is None else s.brought); return r   # several attacks can come before the load is laid down
        elif k == 'mouths13':
            def call(*a):
                n, M = a[0], s.isl.mesh; A, ocean, rim, H = M.area, view(a[7], n, ct.c_uint8), view(a[8], n, ct.c_uint8), view(a[9], n); load, sea, bed = view(a[13], n).copy(), a[15].value, view(a[16], n); tide = sea + .5
                h = tide - bed; wet = (h > 0) & ~(H >= 1.12 * h); i = np.repeat(np.arange(n), np.diff(M.p)); j = np.asarray(M.nb); e = wet[i] & wet[j]; lab = connected_components(coo_matrix((np.ones(e.sum(), 'i1'), (i[e], j[e])), (n, n)), directed=False)[1]; open_ = np.zeros(n, bool); open_[lab[wet & (rim != 0) & (ocean != 0)]] = True; stuck = (load > 0) & ~(wet & open_[lab])
                sp = s.lib; wave = sp.wave.copy() if getattr(sp, 'turns', None) else s.brought; s.brought = None; river = load - wave; before = bed.copy(); r = f(*a); book = view(a[18], 8); s.worst = max(s.worst, abs(load[stuck].sum() - book[4]) / max(load.sum(), 1.))
                x = np.flatnonzero(stuck); s.now = x, river[x], wave[x], before[x], bed[x].copy(), tide
                s.tot += [load.sum(), river.sum(), wave.sum(), load[x].sum(), river[x].sum(), wave[x].sum(), river[x][s.opening[x] == 1].sum(), wave[x][s.opening[x] == 1].sum()]; return r
        else: return f
        return call
    def finish(s):
        s.first = True
        if s.now is None or not len(s.now[0]): s.now = None; return
        I, (x, rv, wv, b0, b1, tide) = s.isl, s.now; A = I.mesh.area[x]; T = b1 - b0; up = b1 > tide; end = I.f['bed'][x]
        for q in np.argsort(-T)[:3]: s.rows.append(dict(year=float(I.t), vertex=int(x[q]), xy=[round(float(c)) for c in I.mesh.xy[x[q]]], opening_sea=bool(s.opening[x[q]] == 1), tide=round(tide, 3), before=round(float(b0[q]), 3), after=round(float(b1[q]), 3), end_of_step=round(float(end[q]), 3), thickness=float(T[q]), river_km3=float(rv[q] / 1e9), wave_km3=float(wv[q] / 1e9), wave_share=float(wv[q] / (rv[q] + wv[q]))))
        s.__dict__.setdefault('count', []).append((len(x), int(up.sum()), int((T > 10).sum()), int((T > 100).sum()), float((T * A)[T > 10].sum() / 1e9), float((rv)[T > 10].sum() / 1e9), float(T.max()), float((end - b0)[T > 10].max() if (T > 10).any() else 0.), float((np.clip(end - b0, 0, None) * A)[T > 10].sum() / 1e9))); s.now = None


def report(P):
    c = np.array(getattr(P, 'count', [[0] * 9])); big = sorted(P.rows, key=lambda r: -r['thickness']); t = P.tot / 1e9
    return dict(load_km3=t[0], river_km3=t[1], wave_km3=t[2], stuck_km3=t[3], stuck_river_km3=t[4], stuck_wave_km3=t[5], stuck_river_on_opening_sea_km3=t[6], stuck_wave_on_opening_sea_km3=t[7], steps_with_any=len(c), points=int(c[:, 0].sum()), above_tide=int(c[:, 1].sum()), over_10_m=int(c[:, 2].sum()), over_100_m=int(c[:, 3].sum()), over_10_m_km3=float(c[:, 4].sum()), over_10_m_river_km3=float(c[:, 5].sum()), thickest_m=float(c[:, 6].max()), most_left_at_end_of_step_m=float(c[:, 7].max()), left_at_end_of_step_km3=float(c[:, 8].sum()), worst_difference_to_book=P.worst, largest=big[:30])


def watch(form):
    go = form.Island.advance
    def advance(I, dt, *a): Piles.last.isl = I; r = go(I, dt, *a); Piles.last.finish(); return r
    form.Island.advance = advance


def full(build, seed, out, half=None):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form, time; src = (Path(build) / 'run.py').read_text(); ns = {}; i = src.index('PLAN='); exec(src[i:src.index('def main')], ns); plan = [[(p, e, dt / (2 if half else 1), *a) for p, e, dt, *a in st] for st in ns['PLAN']]
    out = Path(out); assert not (out / 'stage1.npz').exists(), 'use a new folder'; lib = form.lib; form.lib = form.Timed(lib); t = time.time(); cpu = time.process_time(); I = form.Island(int(seed), out); watch(form); rep = dict(seed=int(seed), build=Path(build).name, half=bool(half), stages=[]); info = dict(seed=int(seed), physical_plan=plan, stages=[])
    timed = form.lib
    for n, st in enumerate(plan, 1):
        P = form.lib = Piles(timed, 0); I.run(st); rep['stages'].append(dict(stage=n, **report(P))); info['stages'].append(dict(stage=n, nodes=I.mesh.N, wall_s=time.time() - t, cpu_s=time.process_time() - cpu))
        if n in (1, 3, 6): I.save(f'stage{n}'); (out / f'stage{n}-hist.npz').unlink(missing_ok=True)
        else: I.hydro()
        (out / 'timing.json').write_text(json.dumps(info, indent=1)); (out / 'piles.json').write_text(json.dumps(rep, indent=1)); print(json.dumps({k: v for k, v in rep['stages'][-1].items() if k != 'largest'}), flush=True)


def main(build, seed, out, step, *opt):
    if step == 'full': return full(build, seed, out, *opt)
    steps.Books = Piles; sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form; watch(form); steps.main(build, seed, out, step, *opt); rep = dict(seed=int(seed), step=float(step), options=opt, **report(Piles.last))
    (Path(out) / 'piles.json').write_text(json.dumps(rep, indent=1)); print({k: v for k, v in rep.items() if k != 'largest'}); [print(r) for r in rep['largest'][:4]]


if __name__ == '__main__': main(*sys.argv[1:])
