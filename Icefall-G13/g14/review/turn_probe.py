"""How short must a turn of waves and debris be? Repeats single steps from the same state with 1 to 512 turns. The island itself runs on with the turns given in OPTIONS and is not changed by the probe.
Run:  python turn_probe.py BUILD SEED OUT STEPS TURNS [options of steps.py, with shore=N:own:river]      STEPS and TURNS as 73,150 and 1,8,64. TURNS may also name outer x inner turns as in steps.py: 8x16, or 8x16l with the sea redrawn only locally in between. A name ending in bH attacks with GPT's sand bar rule and a band of H metres, as steps.py bar=H, bHo as bar=H:open, and bHrF as bar=H debris=F. The last entry with the same ending is the reference.   Writes probe.json into OUT
life: a loose point just above the sea falls after 1 / (0.25 * exposure / spacing) years of attack in coast13, however thin the layer is. Given as quantiles over the points that lost rock in the finest run, weighted by that rock, at the exposure before the step.
change: mean absolute difference of the ground against the finest run, over points that changed in either, and the largest one.
"""
import ctypes as ct, json, sys, time
from pathlib import Path
import numpy as np
import steps

WHEN, MANY, ROWS = [], [], []
band = lambda x: x.split('b')[1] if 'b' in x else None
height = lambda x: float(band(x).split('r')[0].rstrip('o')); share = lambda x: float(band(x).split('r')[1]) if 'r' in (band(x) or '') else None
parts = lambda x: (lambda x: (int(x.rstrip('l').split('x')[0]), int((x.rstrip('l').split('x') + ['1'])[1]), x.endswith('l')))(x.split('b')[0])


def probed(shore):
    def call(s, N, p, nb, L, A, oc, ex, rate, sea, dt, notch, bed, sed, load, wear):
        if s.isl.step + 1 in WHEN:
            I, v, d = s.isl, s.form.v, s.form.d; M = I.mesh; get = lambda x, c=ct.c_double: np.ctypeslib.as_array(ct.cast(x, ct.POINTER(c)), (N,)); F = [get(oc, ct.c_uint8), get(ex), get(notch), get(bed), get(sed), get(load), get(wear)]; keep = [x.copy() for x in F]; old = s.turns, list(s.wet), list(s.carried); b0, s0 = F[3].copy(), F[4].copy(); res = []
            o = s.connected(sea); e = np.ascontiguousarray(s.exposure(sea)).copy(); i = s.edge[1] if s.edge and s.edge[0] is M else np.repeat(np.arange(N), np.diff(M.p)); j = (o[i] == 0) & (o[M.nb] == 1); reach = np.zeros(N); np.maximum.at(reach, i[j], e[M.nb[j]] / M.L[j])
            for n in MANY:
                t = time.time(); c = parts(n); s.turns = (c[0], *old[0][1:5], *c[1:]); s.band = None if band(n) is None else height(n); s.left = share(n); s.falls = None; s.opened = (band(n) or '').endswith('o'); s.bars = None; shore(s, N, p, nb, L, A, oc, ex, rate, sea, dt, notch, bed, sed, load, wear); k = np.zeros(8); q = s.net or (np.arange(N, dtype='i4'), np.zeros(N)); rock = ((b0 - s0) - (F[3] - F[4])) * M.area
                s.lib.mouths13(N, p, nb, v(M.xy), L, v(M.fw), A, oc, v(M.rim), v(s.ice), v(q[0]), v(q[1]), ex, load, d(I.par['coarse']), d(sea), bed, sed, v(k)); k += s.out; res.append((n, rock, F[3].copy(), float(k[0] / 1e9), float(k[4] / 1e9), time.time() - t, (s.bars if s.falls is None else s.falls).tolist() if s.bars is not None or s.falls is not None else None))
                for x, y in zip(F, keep): x[:] = y
                s.out = None; s.net = None
            s.turns, s.wet, s.carried = old; s.band = s.bars = s.left = s.falls = None; s.opened = False; f = res[-1]; w = np.maximum(f[1], 0) * (reach > 0); life = {}
            if w.sum() > 0: r = np.argsort(reach); c = np.cumsum(w[r]) / w.sum(); life = {str(h): float(4 / reach[r][np.searchsorted(c, 1 - h)]) for h in (.1, .25, .5, .75, .9)}
            R = dict(step=int(I.step + 1), year=float(I.t + dt), sea=float(sea), dt=float(dt), rock_on_points_attacked_from_the_start=float(w.sum() / max(np.maximum(f[1], 0).sum(), 1)), life_years=life, runs=[])
            for n, rock, b, left, stuck, sec, bars in res: f = [x for x in res if band(x[0]) == band(n)][-1]; a = np.abs(b - f[2]); m = (np.abs(b - b0) > 1e-9) | (np.abs(f[2] - b0) > 1e-9); R['runs'].append(dict(turns=n, bars=bars, turn_years=dt / parts(n)[0] / parts(n)[1], rock_km3=float(rock.sum() / 1e9), left_model_km3=left, stuck_km3=stuck, dry_km2=float(M.area[b > sea].sum() / 1e6), mean_change_m=float((a * M.area)[m].sum() / max(M.area[m].sum(), 1)), largest_change_m=float(a.max()), seconds=round(sec, 2)))
            ROWS.append(R); print(R['step'], R['year'], 'life', {k: round(x) for k, x in life.items()}, ' '.join('%s:%.3f' % (x['turns'], x['rock_km3']) for x in R['runs']), flush=True)
        return shore(s, N, p, nb, L, A, oc, ex, rate, sea, dt, notch, bed, sed, load, wear)
    return call


def main(build, seed, out, when, many, *opt):
    WHEN.extend(int(x) for x in when.split(',')); MANY.extend(many.split(',')); steps.Split.shore = probed(steps.Split.shore); steps.main(build, seed, out, '25000', *opt); (Path(out) / 'probe.json').write_text(json.dumps(dict(seed=int(seed), options=opt, rows=ROWS), indent=1))


if __name__ == '__main__': main(*sys.argv[1:])
