"""What lowers hillsides, process by process? Replays a history from its start with the same build, books every process call, and checks each saved stage bit for bit. The model is not changed.
Run:  python hill_ledger.py BUILD SEED REFERENCE OUT.json      REFERENCE holds stage1, stage3 and stage6.npz of the finished history. Working files go into a temporary folder.
bed is the height of the ground, sed the loose cover inside it, rock = bed - sed. For every process call the change of each is taken as after minus before, times the area of the node. Changes between two calls are booked as 'between',
uplift as 'uplift', so the terms add up to the whole change of a step. 'creep' turns rock into soil (rock falls, bed stays) and moves soil downhill (bed changes). 'fluvial13' also cuts under ice; the ice split shows that part.
Slope: steepness of the ground at the node, from the area weighted mean of the gradients of its triangles. Classes in degrees: 0, 5, 15, 35, 50. Taken three ways:
  step    slope at the start of each step, after uplift. Land only, split by drainage area (under or from 0.1 km2) and by ice (over 5 m).
  start   slope at the start of the stage, land then.      end   slope at the end of the stage, land then. The same nodes and the same changes, sorted by what they were and by what is left.
Creep flux: in every TENTH step the explicit scheme of the engine is repeated here, which also checks that it is read correctly. q is the vector sum of the face fluxes, m2 a year.
"""
import ctypes as ct, json, os, sys, tempfile, time
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ[k] = '1'
import numpy as np
import numba as nb_

MOVERS = 'fluvial13 dump lateral chutes slips creep slides repose coast13 mouths13 drift dunes spread_pc'.split()
TERMS = ['uplift'] + MOVERS + ['between']; EDGE = np.array([5., 15., 35., 50.]); C = 5; WHAT = ('down', 'up', 'rock'); TENTH = 10


def slope(xy, tri, z):
    """Degrees at every node. Height is linear on each triangle; the node takes the mean gradient vector of its triangles, weighted by their area."""
    a, b, c = xy[tri[:, 0]], xy[tri[:, 1]], xy[tri[:, 2]]; u, w = b - a, c - a; det = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]; p, q = z[tri[:, 1]] - z[tri[:, 0]], z[tri[:, 2]] - z[tri[:, 0]]
    gx, gy = (p * w[:, 1] - q * u[:, 1]) / det, (q * u[:, 0] - p * w[:, 0]) / det; W = np.abs(det); n = len(z); t = tri.ravel(); r = lambda g: np.bincount(t, np.repeat(g * W, 3), n)
    s = np.maximum(np.bincount(t, np.repeat(W, 3), n), 1e-30); return np.rad2deg(np.arctan(np.hypot(r(gx) / s, r(gy) / s)))


@nb_.njit(cache=True)
def creep_again(p, nb, L, fw, A, xy, skip, prod, Dc, Sc, dt, sub, bed, sed):
    """Same order of work as creep() in land.cpp. Returns bed, sed and, per node, the time mean flux vector and the flux the soil on hand did not allow."""
    N = len(bed); bed, sed = bed.copy(), sed.copy(); h = dt / sub; qx, qy, px, py = np.zeros(N), np.zeros(N), np.zeros(N), np.zeros(N); dh = np.zeros(N)
    for i in range(N):
        if not skip[i]: sed[i] += .45 * np.log1p(prod[i] * dt * np.exp(-sed[i] / .45) / .45)
    for _ in range(sub):
        out = np.zeros(N)
        for i in range(N):
            if skip[i]: continue
            for k in range(p[i], p[i + 1]):
                g = (bed[i] - bed[nb[k]]) / L[k]
                if g > 0: r = min(g / Sc, .97); out[i] += Dc[i] * g / (1 - r * r) * fw[k] * h
        for i in range(N):
            s = 0.
            for k in range(p[i], p[i + 1]):
                j = nb[k]; u = i if bed[i] > bed[j] else j
                if skip[u]: continue
                g = abs(bed[i] - bed[j]) / L[k]; r = min(g / Sc, .97); full = Dc[u] * g / (1 - r * r) * fw[k] * h; have = sed[u] * A[u] * .5; f = full * have / out[u] if out[u] > have else full; sg = 1. if u == i else -1.; s -= sg * f
                x, y = (xy[j, 0] - xy[i, 0]) * .5 / A[i] * sg, (xy[j, 1] - xy[i, 1]) * .5 / A[i] * sg; qx[i] += f * x; qy[i] += f * y; px[i] += full * x; py[i] += full * y
            dh[i] = s / A[i]
        for i in range(N): bed[i] += dh[i]; sed[i] = max(0., sed[i] + dh[i])
    return bed, sed, np.hypot(qx, qy) / dt, np.hypot(px, py) / dt


class Ledger:
    """Stands between the model and its library. Passes every call on unchanged and keeps the books."""
    def __init__(s, lib): s.lib, s.isl, s.on, s.stages, s.flux, s.worst, s.match = lib, None, False, [], [], 0., 0.
    def arr(s, q, c=ct.c_double): return np.ctypeslib.as_array(ct.cast(q, ct.POINTER(c)), (s.isl.mesh.N,))
    def open(s):
        M, f = s.isl.mesh, s.isl.f; s.c0 = slope(M.xy, M.tri, f['bed']); s.land0 = f['bed'] > s.sea(); s.net = {k: np.zeros((2, M.N)) for k in TERMS}; s.by = {k: np.zeros((3, C * 4 + 1)) for k in TERMS}; s.at = np.zeros(C * 4 + 1); s.t0, s.bed0, s.sed0, s.steps = s.isl.t, f['bed'].copy(), f['sed'].copy(), 0
    def sea(s): return s.sealevel(s.isl.t)
    def book(s, k, b0, d0):
        f, A = s.isl.f, s.isl.mesh.area; db = (f['bed'] - b0) * A; dr = db - (f['sed'] - d0) * A; s.net[k][0] += db; s.net[k][1] += dr
        if s.bin is not None:
            for j, x in enumerate((np.minimum(db, 0), np.maximum(db, 0), dr)): s.by[k][j] += np.bincount(s.bin, x, C * 4 + 1)
        s.last = f['bed'].copy(), f['sed'].copy()
    def route(s, *a):
        r = s.lib.route(*a)
        if s.on and s.bin is None:   # the first routing of a step: uplift is in, nothing has moved yet
            I, M = s.isl, s.isl.mesh; oc, rec, od, H = s.arr(a[8], ct.c_uint8), s.arr(a[10], ct.c_int32), a[12], s.arr(a[5]); ua = np.empty(M.N); w = np.ascontiguousarray(M.area * (oc == 0)); v = lambda q: q.ctypes.data_as(ct.c_void_p); s.lib.accum(M.N, a[10], od, v(w), v(ua))
            s.bin = np.where(oc == 0, np.searchsorted(EDGE, slope(M.xy, M.tri, I.f['bed']), side='right') * 4 + 2 * (ua >= 1e5) + (H > 5), C * 4); s.at += np.bincount(s.bin, M.area * s.dt, C * 4 + 1); s.land = oc == 0; s.H = H > 5; s.ua = ua; s.book('uplift', *s.before)
        return r
    def creep(s, N, p, nb, L, fw, A, skip, prod, Dc, Sc, dt, sub, bed, sed):
        I, M = s.isl, s.isl.mesh; go = s.on and I.step % TENTH == 0
        if go:
            b, d = I.f['bed'].copy(), I.f['sed'].copy(); K = s.arr(Dc).copy(); S = slope(M.xy, M.tri, b); cl = np.searchsorted(EDGE, S, side='right'); S = np.tan(np.deg2rad(S)); S = S / (1 - np.minimum(S / Sc.value, .97) ** 2)
            x = creep_again(M.p, M.nb, M.L, M.fw, M.area, M.xy, s.arr(skip, ct.c_uint8).copy(), s.arr(prod).copy(), K, Sc.value, dt.value, int(sub), b, d)
        if s.on: s.around('creep', s.lib.creep, N, p, nb, L, fw, A, skip, prod, Dc, Sc, dt, sub, bed, sed)   # creep has its own method here, so it must book itself
        else: s.lib.creep(N, p, nb, L, fw, A, skip, prod, Dc, Sc, dt, sub, bed, sed)
        if go:
            s.match = max(s.match, float(np.abs(x[0] - I.f['bed']).max()), float(np.abs(x[1] - I.f['sed']).max())); hill = s.land & ~s.H & (s.ua < 1e5)
            for c in range(C):
                m = hill & (cl == c)
                if m.sum() > 50: s.flux.append([len(s.stages) + 1, I.t, c, float(M.area[m].sum() * dt.value), *(float(np.average(q[m], weights=M.area[m])) for q in (K, x[2], x[3], d, S, S * K))])
    def __getattr__(s, k):
        f = getattr(s.lib, k)
        if k not in MOVERS: return f
        def call(*a):
            if not s.on: return f(*a)
            return s.around(k, f, *a)
        return call
    def around(s, k, f, *a):
        s.book('between', *s.last); r = f(*a); s.book(k, *s.last); return r
    def step(s, advance, dt):
        f, A = s.isl.f, s.isl.mesh.area; s.dt, s.bin, s.on, s.steps = dt, None, True, s.steps + 1; s.before = s.last = f['bed'].copy(), f['sed'].copy(); t = s.total(); r = advance(dt); s.book('between', *s.last); s.on = False; s.worst = max(s.worst, float(np.abs(s.total() - t - ((f['bed'] - s.before[0]) * A).sum()))); return r
    def total(s): return sum(x[0].sum() for x in s.net.values())
    def close(s):
        I, M = s.isl, s.isl.mesh; A = M.area; yr = I.t - s.t0; c1 = slope(M.xy, M.tri, I.f['bed']); land1 = I.f['bed'] > s.sea(); r = dict(from_year=s.t0, to_year=I.t, steps=s.steps, pitch=I.pitch, nodes=int(M.N), area_years_m2=s.at.tolist(), step={k: dict(zip(WHAT, x.tolist())) for k, x in s.by.items()})
        for n, c, L in (('start', s.c0, s.land0), ('end', c1, land1)):
            g = np.where(L, np.searchsorted(EDGE, c, side='right'), C); r[n] = dict(km2=(np.bincount(g, A, C + 1) / 1e6).tolist(), net_bed_m3={k: np.bincount(g, x[0], C + 1).tolist() for k, x in s.net.items()}, net_rock_m3={k: np.bincount(g, x[1], C + 1).tolist() for k, x in s.net.items()})
        a, b = (np.where(L, np.searchsorted(EDGE, c, side='right'), C) for c, L in ((s.c0, s.land0), (c1, land1))); r['km2_from_start_class_to_end_class'] = (np.bincount(a * (C + 1) + b, A, (C + 1) ** 2).reshape(C + 1, C + 1) / 1e6).round(4).tolist()
        whole = ((I.f['bed'] - s.bed0) * A); r['closure_m'] = float(np.abs(sum(x[0] for x in s.net.values()) - whole).max() / A.min()); r['closure_m3'] = float(abs(s.total() - whole.sum())); s.stages.append(r)


def main(build, seed, ref, target):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form
    ns = {}; src = (Path(build) / 'run.py').read_text(); i = src.index('PLAN='); exec(src[i:src.index('def main')], ns); t = time.time(); tmp = tempfile.mkdtemp(); lg = Ledger(form.lib); lg.sealevel = form.world.sealevel; form.lib = lg
    class Booked(form.Island):
        def advance(s, dt, ice=True):
            if lg.isl is not s or getattr(lg, 'mesh', None) is not s.mesh: lg.isl, lg.mesh = s, s.mesh; lg.open()
            return lg.step(super().advance, dt)
        def shot(s): pass
    I = Booked(int(seed), Path(tmp) / seed, log=False); I.say = lambda *a: None; rep = dict(seed=int(seed), classes_deg=[0, *EDGE.tolist(), 90], step_bins='class * 4 + 2 * (drainage >= 0.1 km2) + (ice > 5 m), last: under the sea', stages=lg.stages)
    for n, plan in enumerate(ns['PLAN'], 1):
        if lg.isl is not None: lg.mesh = None   # open new books at every stage, also where the mesh stays
        I.run(plan); lg.close(); I.hydro(); s = lg.stages[-1]; q = Path(ref) / f'stage{n}.npz'; same = None
        if q.exists():
            with np.load(q) as z: same = all(np.array_equal(z['f_' + k], x) for k, x in I.f.items()) and np.array_equal(z['xy'], I.mesh.xy)
        s['same_as_saved'] = same; rep.update(worst_step_closure_m3=lg.worst, creep_repeat_difference_m=lg.match, seconds=round(time.time() - t), flux_columns='stage, year, class, weight (m2 years), Dc m2/yr, q actual m2/yr, q without supply limit m2/yr, soil before m, S/(1-(S/Sc)^2), Dc times that'.split(', '), flux=lg.flux); print('stage', n, 'same as saved:', same, 'closure m', s['closure_m'], 'm3', s['closure_m3'], 'creep repeat', lg.match, round(time.time() - t), 's', flush=True)
        Path(target).write_text(json.dumps(rep))
    form.lib = lg.lib


if __name__ == '__main__':
    main(*sys.argv[1:])
