"""Does the lake rule also catch dry slopes? In form.advance inland ground counts as lake where the water level minus the bed exceeds 0.08 m. The water level comes from the routing at the start of the step, where on dry ground it equals the old bed.
So dry ground that other processes lowered by more than 8 cm during the step gets lake mobility, up to 6 m2 a year, and spread_pc moves its loose cover.
Here every inland point with lake mobility is sorted at the spread_pc call: pond (water stood there at routing), ice, or dry (neither). Then the same step is run again with the mobility of the dry points set to zero in that one call.
Run:  python dry_lakes.py BUILD OUT.json STEP_YEARS NAME=FOLDER [NAME=FOLDER ...]      each folder holds stage6.npz. FOLDER/stage5.npz replays the end of that stage instead. Engine files are not changed.
"""
import ctypes as ct, json, os, sys, tempfile
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ[k] = '1'
import numpy as np


def view(q, N, c=ct.c_double): return np.ctypeslib.as_array(ct.cast(q, ct.POINTER(c)), (N,))


class Lakes:
    """Passes every call on. At spread_pc it sorts the lake points, and with real=True it clears the dry ones first."""
    def __init__(s, lib, real=False): s.lib, s.real, s.isl, s.note, s.bed0 = lib, real, None, [], None
    def __getattr__(s, k): return getattr(s.lib, k)
    def route(s, N, p, nb, L, bed, H, rim, sea, ocean, w, *a):
        s.bed0 = view(bed, N).copy(); s.H = view(H, N).copy(); r = s.lib.route(N, p, nb, L, bed, H, rim, sea, ocean, w, *a); s.w, s.ocean = view(w, N).copy(), view(ocean, N, ct.c_uint8).copy(); return r
    def sort(s, N, mob, bed):
        lake = (s.ocean == 0) & (mob > 0) & (np.abs(mob - 6 * np.clip((s.w - bed) / 3, 0, 1)) < 1e-9); pond = lake & (s.w - s.bed0 - s.H > .05); ice = lake & ~pond & (s.H > 5); return lake, pond, ice, lake & ~pond & ~ice
    def spread_pc(s, N, p, nb, L, fw, A, mob, pot, dt, it, bed, sed, *a):
        m = view(mob, N); b, z = view(bed, N), view(sed, N); ar = view(A, N); lake, pond, ice, dry = s.sort(N, m, b); act = lambda x: x & (m > .03) & (m * dt.value > .05 * ar) & (z > 1e-4)
        e = dict(km2={n: float(ar[act(x)].sum() / 1e6) for n, x in (('pond', pond), ('ice', ice), ('dry', dry))}); q = z.copy(); bare = (q < .05)
        if s.real: c = m.copy(); c[dry] = 0; mob = c.ctypes.data_as(ct.c_void_p); s.keep = c
        r = s.lib.spread_pc(N, p, nb, L, fw, A, mob, pot, dt, it, bed, sed, *a); g = (z - q) * ar; on = s.ocean == 0
        e.update(moved_m3=float(-g[(g < 0) & on].sum()), from_dry_m3=float(-g[(g < 0) & dry].sum()), newly_bare_km2=float(ar[on & ~bare & (z < .05)].sum() / 1e6), newly_bare_dry_km2=float(ar[dry & ~bare & (z < .05)].sum() / 1e6)); s.note.append(e); return r


def main(build, target, dt, *runs):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form
    lib, rep, dt = form.lib, {}, float(dt); tmp = tempfile.mkdtemp()
    for a in runs:
        n, d = a.split('='); rep[n] = {}
        for name, real in (('engine', False), ('dry points off', True)):
            x = form.lib = Lakes(lib, real); I = form.Island.load(Path(d) if d.endswith('.npz') else Path(d) / 'stage6.npz', Path(tmp) / f'{n}{real}'); x.isl = I; I.shot = lambda: None; M, A = I.mesh, I.mesh.area; row = np.repeat(np.arange(M.N), np.diff(M.p)); land = I.f['bed'] > 0
            near = np.zeros(M.N, bool); near[row[~land[M.nb]]] = True
            def look(): b = I.f['sed'] < .05; c = np.ones(M.N, bool); c[row[b[M.nb]]] = False; return dict(bare_pct=round(float(100 * A[b & land].sum() / A[land].sum()), 2), lone=int((b & c & land & ~near).sum()))
            k = 1 if dt > 250 else 2; I.t -= k * dt; I.step -= k; was = look()
            for _ in range(k): r = I.advance(dt)
            e = x.note[-1]; rep[n][name] = dict(before=was, after=look(), mass_error=float(r[6]), **e); q = e['km2']
            print('%-12s %-15s bare %.1f -> %.1f%%  lone %d -> %d | active lake ground km2: pond %.2f ice %.2f dry %.2f | moved on land %.0f m3, %.0f from dry | newly bare %.2f km2, %.2f dry | err %.0e' % (n, name, was['bare_pct'], rep[n][name]['after']['bare_pct'], was['lone'], rep[n][name]['after']['lone'], q['pond'], q['ice'], q['dry'], e['moved_m3'], e['from_dry_m3'], e['newly_bare_km2'], e['newly_bare_dry_km2'], r[6]), flush=True)
        Path(target).write_text(json.dumps(rep, indent=1))
    form.lib = lib


if __name__ == '__main__':
    main(*sys.argv[1:])
