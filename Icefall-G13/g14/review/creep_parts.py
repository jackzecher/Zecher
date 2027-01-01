"""Does the limit of the soil on hand depend on how finely the creep step is divided? Takes saved stages, runs two normal steps, and in the second repeats the creep with 4, 16 and 64 times as many parts on the same ground. Nothing is kept.
Run:  python creep_parts.py BUILD OUT.json FOLDER STAGE=YEARS [STAGE=YEARS ...]      for example 1=10000 3=1750 6=400
In every part a place can send off at most half of the soil it holds. More parts let more soil go, so the flux can only be judged if it stops changing. Ice-free slopes under 0.1 km2 of drainage.
"""
import json, os, sys, tempfile
from pathlib import Path
import numpy as np
from hill_ledger import EDGE, Ledger, creep_again, slope


def main(build, out, folder, *runs):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form
    rep = json.loads(Path(out).read_text()) if Path(out).exists() else {}; tmp = tempfile.mkdtemp(); lib = form.lib
    class Parts(Ledger):
        def creep(s, N, p, nb, L, fw, A, skip, prod, Dc, Sc, dt, sub, bed, sed):
            I, M = s.isl, s.isl.mesh; S = slope(M.xy, M.tri, I.f['bed']); cl = np.searchsorted(EDGE, S, side='right'); hill = s.land & ~s.H & (s.ua < 1e5); T = np.tan(np.deg2rad(S)); T = T / (1 - np.minimum(T / Sc.value, .97) ** 2); K = s.arr(Dc).copy(); s.rows = []
            for m in (1, 4, 16, 64):
                x = creep_again(M.p, M.nb, M.L, M.fw, M.area, M.xy, s.arr(skip, __import__('ctypes').c_uint8).copy(), s.arr(prod).copy(), K, Sc.value, dt.value, int(sub) * m, I.f['bed'].copy(), I.f['sed'].copy())
                for c, n in enumerate(('0-5', '5-15', '15-35', '35-50', '50+')):
                    g = hill & (cl == c)
                    if g.sum() > 50: a = lambda q: float(np.average(q[g], weights=M.area[g]) * 1e3); s.rows.append(dict(parts=int(sub) * m, cls=n, q_m2_per_ka=round(a(x[2]), 3), q_if_soil_never_short=round(a(x[3]), 3), D_that_gives_q=round(a(x[2]) / (a(T) / 1e3), 2), Dc_m2_per_ka=round(a(K), 2)))
            return s.lib.creep(N, p, nb, L, fw, A, skip, prod, Dc, Sc, dt, sub, bed, sed)
    for a in runs:
        n, dt = a.split('='); g = Parts(lib); g.sealevel = form.world.sealevel; form.lib = g; I = form.Island.load(Path(folder) / f'stage{n}.npz', Path(tmp) / n); I.log = None; I.shot = lambda: None; g.isl = I; I.t -= 2 * float(dt) if n == '6' else 0; g.open()
        for _ in range(2): g.step(I.advance, float(dt))
        rep[f'{I.seed}-stage{n}-{dt}yr'] = g.rows; print(I.seed, 'stage', n, 'step', dt)
        for r in g.rows: print('  ', *r.values())
        Path(out).write_text(json.dumps(rep, indent=1))
    form.lib = lib


if __name__ == '__main__':
    main(*sys.argv[1:])
