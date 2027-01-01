"""Does the length of the time step change the island? Form stage 1 (11 to 2.7 million years ago) from nothing with a chosen step and book every process.
Run:  python steps.py BUILD SEED OUT STEP [draw=N] [coast=N:still|N:moving|N:shared] [coastevery=N] [weatherevery=N] [weather=N] [soil=follow] [rate=F] [map=K] [lakes=real] [creep=N] [river=N] [rain=1] [sea=YEARS] [slides=N] [upliftevery=N] [sandevery=N] [waves=own|parent] [shore=N:still|own[:end][:keep][:river][:innerK][:local]] [bar=H[:open]] [count=1]      STEP in years, 25000 is the standard. Engine files are not changed.
draw shifts every random seed. coast splits only the wave attack into N parts, each with a fresh wave exposure map, at the sea level of the step (still) or of its own time (moving).
shared is still, and the river mouths also get the last map, as in coast_split.py. With still and moving they keep the map of the step.
coast=1:fresh makes a fresh exposure map in every step but does not split the attack. weather splits soil production and creep into N parts that take turns.
map=K makes the wave map of the split attack K times finer than the 240 m of stage 1.
lakes=real gives lake mobility only to ground where water stood at routing, as in real_lakes.py. See DRY_SLOPES.md.
rate=F multiplies the soil production rate of the model by F.
creep=N divides only the downhill movement of soil within a step into N times as many parts. Soil is still made once, at the start. See SLOPE_BUDGET.md.
river=N calls river erosion and transport N times with a step N times shorter, on the same flow routes. slides=N calls the landslide test N times with a step N times shorter and new random numbers. rain=1 makes the rain map new in every step instead of every fourth. sea=YEARS holds the sea level that a run with that step would use. See EARLY_STEPS.md.
soil=follow lets soil form while it is being carried off, at the rate at which the same place lost soil since the last step. With no loss, or very short steps, it is the formula of the model.
coastevery and weatherevery do the reverse: wave attack or soil production acts only in every Nth step, for N steps at once, while everything else keeps the short step. With coast=N the bunched wave attack is split into N parts. upliftevery and sandevery do the same to uplift and to the spreading of loose ground on shores and in lakes.
waves=own|parent is GPT task 21: every step has its own wave attack, at the sea level of its own date or of the end of the step pair it belongs to. With coastevery=2 both attacks of a pair run back to back in its second step. What is sea is drawn anew for each attack at its own level, and again at the level of the step for everything after it. Wave debris on ground that is dry at the level of the step goes to the nearest connected sea.
shore=N makes N turns of wave attack and laying down what it broke off, by the river mouth code. Without it all debris of a step is laid down after the whole attack. still keeps the sea level of the step, own gives every turn the sea level of its end, for the attack, for what counts as sea and for the debris. What counts as sea is drawn anew in every turn, because debris can fill shallow water. What rivers bring is laid down once, in the last turn, which is at the level of the step.
  end lays the debris of every turn down only after the last attack, still at the level of its own turn. keep draws the map of the sea only in the first turn, which is how the first version failed.
  river lays down an equal part of the river load in every turn. Where the old mouth has fallen dry or lost its way to the sea, the load follows the freshly drawn route to the first point of connected sea. Nothing settles on the way. Where the sea has risen, the load still enters at the old mouth.
  innerK divides every turn into K inner ones of attack and debris, each at the sea level of its own date. Exposure and river load stay with the N outer turns. local redraws the sea between outer turns only next to what was sea: points below the level with a sea neighbour become sea, points above it land.
bar=H, only with shore=N, attacks with GPT's finite sand bar rule and a swash band of H metres, see bar_rule.py. bar=0 is its control and must repeat the model's own attack exactly. open also lets ground below the sea join it at once, see bar_rule.py.
debris=F, only with bar=H, attacks with GPT's coast_debris and leaves the fraction F of every fallen cliff lying within the attack. debris=0 must repeat bar=H exactly.
count=1, only with shore=N, counts after every attack the ground below the sea next to it that was not connected when the attack began. band: less than 0.6 m below. deep: lower, and still shut off at the end. body: everything below the sea that hangs together with deep.
Per process, in km3 over the whole domain: rock removed, ground lowered (sum over places that went down in the call) and ground raised. Ends with land area, mean and highest land, and the sea level used. common_times holds the same and the running books every 500,000 years, heights above the sea of that date (movers: rock removed, lowered, raised).
"""
import ctypes as ct, json, os, sys, time
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ[k] = '1'
import numpy as np

MOVERS = 'fluvial13 dump lateral chutes slips creep slides repose coast13 mouths13 drift spread_pc'.split()


class Split:
    """Stands between the model and its library and changes only how wave attack and soil production are divided in time."""
    def __init__(s, lib, form, o): s.lib, s.form, s.isl = lib, form, None; n, s.sea = (o.get('coast', '1:still') + ':').split(':')[:2]; s.n = int(n); s.ce = int(o.get('coastevery', 1)); s.we = int(o.get('weatherevery', 1)); s.wn = int(o.get('weather', 1)); s.follow = o.get('soil') == 'follow'; s.had = None; s.fine = int(o.get('map', 1)); s.rate = float(o.get('rate', 1)); s.cn = int(o.get('creep', 1)); s.rn = int(o.get('river', 1)); s.ln = int(o.get('slides', 1)); s.se = int(o.get('sandevery', 1)); s.ws = o.get('waves'); w = o.get('shore'); s.turns = w and (int(w.split(':')[0]), 'own' in w, 'end' in w, 'keep' in w, 'river' in w, *(lambda a: (int(a[0][5:]) if a else 1, 'local' in w))([x for x in (w or '').split(':') if x.startswith('inner')])); s.net = s.flow = None; s.carried = []; s.out, s.wet = None, []; s.edge, s.attacks, s.moved = None, [], 0.
    def __getattr__(s, k): return getattr(s.lib, k)
    def exposure(s, sea):   # the same sums as in form.advance
        from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
        I, M, W, v, d = s.isl, s.isl.mesh, s.form.W, s.form.v, s.form.d; assert I.pitch > 45; m = 160 * s.fine; dep = np.ascontiguousarray(sea - M.grid(m, I.f['bed'])); wet = (dep > 0).astype('u1').copy(); ld = edt(wet > 0) * W / m; wet[(wet > 0) & (ld > 700) & (dep > 30)] = 2
        nd = 32; an = np.arange(nd) * 2 * np.pi / nd; ww = .12 + np.maximum(0, np.cos(an - (np.pi + np.deg2rad(22)))) ** 2; ww /= ww.sum(); E = [np.zeros((m, m)) for _ in range(4)]; s.lib.fetch(m, d(W / m), v(wet), nd, v(ww), v(an), d(9000.), v(dep), *(v(e) for e in E))
        i = edt(wet != 1, return_indices=True, return_distances=False); near = (ld > 0) | (edt(wet == 0) * W / m < 2.5 * W / m); return np.maximum(M.node(gf(np.where(near, E[0][i[0], i[1]], 0.), .7)), 0)
    def coast13(s, N, p, nb, L, A, oc, ex, rate, sea, dt, notch, bed, sed, load, wear):
        I, v, d = s.isl, s.form.v, s.form.d
        if s.turns: return s.shore(N, p, nb, L, A, oc, ex, rate, sea.value, dt.value, notch, bed, sed, load, wear)
        if s.ws: return s.paired(N, p, nb, L, A, oc, ex, rate, sea.value, dt.value, notch, bed, sed, load, wear)
        if s.ce > 1:
            if (I.step + 1) % s.ce: return 0.
            dt = d(dt.value * s.ce)
        if s.n == 1 and s.sea != 'fresh': return s.lib.coast13(N, p, nb, L, A, oc, ex, rate, sea, dt, notch, bed, sed, load, wear)
        tot = 0.; M = I.mesh; h = dt.value / s.n
        for k in range(1, s.n + 1):
            z = s.form.world.sealevel(I.t + k * h) if s.sea == 'moving' else sea.value
            if s.sea == 'moving': w, ln = np.empty(N), np.empty(N); rc, od = np.empty(N, 'i4'), np.empty(N, 'i4'); s.lib.route(N, v(M.p), v(M.nb), v(M.L), v(I.f['bed']), v(s.ice), v(M.rim), d(z), oc, v(w), v(rc), v(ln), v(od))
            e = np.ascontiguousarray(s.exposure(z)).copy(); tot += s.lib.coast13(N, p, nb, L, A, oc, v(e), rate, d(z), d(h), notch, bed, sed, load, wear)
        if s.sea == 'shared': np.ctypeslib.as_array(ct.cast(ex, ct.POINTER(ct.c_double)), (N,))[:] = e
        return tot
    def connected(s, z):   # the bare library: through Lakes it would overwrite the ground that lakes=real remembers from the routing of the step
        M, v, N = s.isl.mesh, s.form.v, s.isl.mesh.N; o, w, ln = np.empty(N, 'u1'), np.empty(N), np.empty(N); rc, od = np.empty(N, 'i4'), np.empty(N, 'i4'); getattr(s.lib, 'lib', s.lib).route(N, v(M.p), v(M.nb), v(M.L), v(s.isl.f['bed']), v(s.ice), v(M.rim), s.form.d(z), v(o), v(w), v(rc), v(ln), v(od)); s.way = rc; return o
    def carry(s, R, o, old):   # river load from mouths that are no longer connected sea, along the fresh route
        rc = s.way; q = s.flow.copy(); out = R.copy(); x = np.flatnonzero((R > 0) & (o == 0) & (old == 1)); at = x.copy(); n = 0
        while True:
            go = (o[at] == 0) & (rc[at] >= 0) & (rc[at] != at)
            if not go.any(): break
            at[go] = rc[at[go]]; np.maximum.at(q, at[go], s.flow[x[go]]); n += 1; assert n < len(R)
        ok = o[at] == 1; out[x[ok]] = 0.; np.add.at(out, at[ok], R[x[ok]]); s.carried.append([float(R[x[ok]].sum()), float(R[x[~ok]].sum()), n]); return out, rc.copy(), q
    def shore(s, N, p, nb, L, A, oc, ex, rate, sea, dt, notch, bed, sed, load, wear):
        I, v, d = s.isl, s.form.v, s.form.d; M, B = I.mesh, I.f['bed']; get = lambda x, c: np.ctypeslib.as_array(ct.cast(x, ct.POINTER(c)), (N,)); ocean, expo, ld = get(oc, ct.c_uint8), get(ex, ct.c_double), get(load, ct.c_double); tot = 0.; n, own, end, keep, river, inner, local = s.turns; outer, n = n, n * inner; s.out = np.zeros(8); old = ocean.copy(); R = ld.copy() if river else None; s.net = None; none = np.zeros(N); self_ = np.arange(N, dtype='i4'); wait = []
        if s.edge is None or s.edge[0] is not M: s.edge = M, np.repeat(np.arange(N), np.diff(M.p))
        i = s.edge[1]; o = None
        def lay(z, o, e, part, to=None, q=None): b = np.zeros(8); s.lib.mouths13(N, p, nb, v(M.xy), L, v(M.fw), A, v(o), v(M.rim), v(s.ice), v(self_ if to is None else to), v(none if q is None else q), v(e), v(part), d(I.par['coarse']), d(z), bed, sed, v(b)); s.out += b; return b
        for k in range(1, n + 1):
            z = s.form.world.sealevel(I.t + k * dt / n) if own and k < n else sea
            first = (k - 1) % inner == 0; full = k % inner == 0
            if o is None or not keep and (first or not local): o = s.connected(z)
            elif local: low = B <= z; near = np.zeros(N, bool); near[i[o[M.nb] == 1]] = True; o = (low & ((o == 1) | near)).astype('u1')
            if first: e = np.ascontiguousarray(s.exposure(z)).copy()
            part = np.zeros(N); j = (o[i] == 0) & (o[M.nb] == 1) & (B[i] > z - .6); reach = np.zeros(N); np.maximum.at(reach, i[j], e[M.nb[j]] / M.L[j])
            row = [float(I.t + k * dt / n), float(z), float(sea), dt / n, float(M.area[reach > 0].sum()), float((M.area * reach).sum()), float(M.area[o == 1].sum())]
            tot += s.attack(N, p, nb, L, A, v(o), v(e), rate, d(z), d(dt / n), notch, bed, sed, v(part), wear); b = np.zeros(8)
            wave = float(part.sum()); to = q = None
            if k == n: s.wave = part.copy()
            if river and full: mine, to, q = s.carry(R / outer, s.connected(z), old); part += mine; o = o if keep else s.connected(z); ld[:] = 0.
            if k == n: ld += part; s.net = river and (to, q)
            elif end: wait.append((z, part))
            else: b = lay(z, o, e, part, to, q)
            s.wet.append(row + [wave, float(b[0]), float(b[4])])
        for z, part in wait: o = s.connected(z); b = lay(z, o, np.ascontiguousarray(s.exposure(z)).copy(), part); s.wet[-1][8] += float(b[0]); s.wet[-1][9] += float(b[4])
        if wait: o = s.connected(sea); e = np.ascontiguousarray(s.exposure(sea)).copy()
        ocean[:] = o; expo[:] = e; return tot
    band = None; bars = None; left = None; falls = None; opened = False; counts = None
    def attack(s, *a):
        if s.counts is not None:
            N, M = a[0], s.isl.mesh; get = lambda x, c=ct.c_double: np.ctypeslib.as_array(ct.cast(x, ct.POINTER(c)), (N,)); o, b, z = get(a[5], ct.c_uint8), get(a[11]), a[8].value; was, h = o == 1, z - b; h = h.copy(); q = s.strike(*a); now = o == 1; i, j = s.edge[1], M.nb; by = np.zeros(N, bool); by[i[now[j]]] = True; first = np.zeros(N, bool); first[i[was[j]]] = True
            band, deep = (h > 0) & (h < .6) & ~was & by, (h >= .6) & ~was & ~now & by; body = np.zeros(N, bool)
            if deep.any(): from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; u = (h > 0) & ~was & ~now; e = u[i] & u[j]; lab = connected_components(coo_matrix((np.ones(e.sum(), 'i1'), (i[e], j[e])), (N, N)), directed=False)[1]; w = np.zeros(N, bool); w[lab[deep]] = True; body = u & w[lab]
            A = M.area; s.counts.append([float(s.isl.t), float(z), float(a[9].value), int(band.sum()), float(A[band].sum()), int((band & now).sum()), int((band & first).sum()), int(deep.sum()), float(A[deep].sum()), int((deep & first).sum()), float(A[body].sum())]); return q
        return s.strike(*a)
    def strike(s, *a):
        if s.band is None: return s.lib.coast13(*a)
        if s.left is not None: import bar_rule; g = np.zeros(18); f = s.__dict__.get('dl') or s.__dict__.setdefault('dl', bar_rule.load('DEBRIS_LIB')); q = f(*a, s.form.d(s.band), s.form.d(s.left), s.form.v(g)); s.falls = g if s.falls is None else s.falls + g; return q
        import bar_rule; g = np.zeros(10); k = 'BAR_OPEN_LIB' if s.opened else 'BAR_LIB'; f = s.__dict__.get(k) or s.__dict__.setdefault(k, bar_rule.load(k)); q = f(*a, s.form.d(s.band), s.form.v(g)); s.bars = g if s.bars is None else s.bars + g; return q
    def mouths13(s, *a):
        if s.turns and s.turns[4] and s.net: a = (*a[:10], s.form.v(s.net[0]), s.form.v(s.net[1]), *a[12:])
        r = s.lib.mouths13(*a)
        if s.out is not None: np.ctypeslib.as_array(ct.cast(a[-1], ct.POINTER(ct.c_double)), (8,))[:] += s.out; s.out = None
        return r
    # connected() calls the bare library: through Lakes it would overwrite the ground that lakes=real remembers from the routing of the step
    def paired(s, N, p, nb, L, A, oc, ex, rate, sea, dt, notch, bed, sed, load, wear, parts=4):
        I, v, d = s.isl, s.form.v, s.form.d; M, odd = I.mesh, I.step % 2; get = lambda q, c: np.ctypeslib.as_array(ct.cast(q, ct.POINTER(c)), (N,)); ocean, expo, ld, b = get(oc, ct.c_uint8), get(ex, ct.c_double), get(load, ct.c_double), I.f['bed']; tot = 0.
        end = I.t + (1 if odd else 2) * dt; ends = [I.t + dt] if s.ce == 1 else [I.t, I.t + dt] if odd else []
        def connected(z): o, w, ln = np.empty(N, 'u1'), np.empty(N), np.empty(N); rc, od = np.empty(N, 'i4'), np.empty(N, 'i4'); getattr(s.lib, 'lib', s.lib).route(N, v(M.p), v(M.nb), v(M.L), v(b), v(s.ice), v(M.rim), d(z), v(o), v(w), v(rc), v(ln), v(od)); return o
        if s.edge is None or s.edge[0] is not M: s.edge = M, np.repeat(np.arange(N), np.diff(M.p))
        i = s.edge[1]
        for t in ends:
            z = s.form.world.sealevel(t if s.ws == 'own' else end); o = connected(z); row = np.zeros(4)
            for _ in range(parts):
                e = np.ascontiguousarray(s.exposure(z)).copy(); k = (o[i] == 0) & (o[M.nb] == 1) & (b[i] > z - .6); reach = np.zeros(N); np.maximum.at(reach, i[k], e[M.nb[k]] / M.L[k]); row[1:] += M.area[reach > 0].sum() * dt / parts, (M.area * reach).sum() * dt / parts, M.area[(o == 1) & (b < z)].sum() * dt / parts
                row[0] += s.lib.coast13(N, p, nb, L, A, v(o), v(e), rate, d(z), d(dt / parts), notch, bed, sed, load, wear)
            s.attacks.append([float(t), float(z), float(dt), float(sea), *map(float, row)]); tot += row[0]
        o = connected(sea); far = np.flatnonzero((ld > 0) & (o == 0) & (ocean == 0) & (b > sea - .6)) if ends else []
        if len(far): from scipy.spatial import cKDTree; wet = np.flatnonzero((o == 1) & (b < sea)); j = wet[cKDTree(M.xy[wet]).query(M.xy[far])[1]]; s.moved += ld[far].sum(); np.add.at(ld, j, ld[far]); ld[far] = 0.
        ocean[:] = o; expo[:] = s.exposure(sea); return tot
    def creep(s, N, p, nb, L, fw, A, skip, prod, *a):
        if s.wn > 1:
            Dc, Sc, dt, sub, *rest = a
            for _ in range(s.wn): s.lib.creep(N, p, nb, L, fw, A, skip, prod, Dc, Sc, s.form.d(dt.value / s.wn), -(-sub // s.wn), *rest)
            return
        if s.we > 1: q = np.ctypeslib.as_array(ct.cast(prod, ct.POINTER(ct.c_double)), (N,)).copy() * (s.we if (s.isl.step + 1) % s.we == 0 else 0); prod = s.form.v(q)
        if s.rate != 1: scaled = np.ctypeslib.as_array(ct.cast(prod, ct.POINTER(ct.c_double)), (N,)) * s.rate; prod = s.form.v(scaled)
        if s.follow: prod = s.form.v(s.following(N, skip, prod, a[2].value))
        if s.cn > 1: a = (*a[:3], a[3] * s.cn, *a[4:])
        return s.lib.creep(N, p, nb, L, fw, A, skip, prod, *a)
    def following(s, N, skip, prod, dt, h0=.45, parts=32):
        get = lambda q, c: np.ctypeslib.as_array(ct.cast(q, ct.POINTER(c)), (N,)); P = get(prod, ct.c_double).copy(); on = (get(skip, ct.c_uint8) == 0) & (P > 0); s0 = s.isl.f['sed'].copy(); k = np.zeros(N)
        if s.had is not None and len(s.had) == N: m = on & (s.had > 1e-6); k[m] = -np.log(np.maximum(1 - np.maximum(1 - s0[m] / s.had[m], 0), 1e-9)) / s.span
        i = np.flatnonzero(on & (s0 < 5) & (k > 0)); z = s0[i].copy(); made = np.zeros(len(i)); h = dt / parts; keep = np.exp(-k[i] * h)   # dz/dt = P exp(-z/h0) - k z
        for _ in range(parts): g = h0 * np.log1p(P[i] * h * np.exp(-z / h0) / h0); made += g; z = (z + g) * keep
        plain = h0 * np.log1p(P * dt * np.exp(-s0 / h0) / h0); G = plain.copy(); G[i] = np.maximum(made, plain[i]); P[i] = h0 * np.expm1(G[i] / h0) * np.exp(s0[i] / h0) / dt   # the rate for which creep makes exactly this much
        s.had = np.where(on, s0 + G, 0.); s.span = dt; return P
    def fluvial13(s, N, *a):
        if s.turns and s.turns[4]: s.flow = np.ctypeslib.as_array(ct.cast(a[7], ct.POINTER(ct.c_double)), (N,)).copy()
        if s.rn == 1: return s.lib.fluvial13(N, *a)
        a = list(a); get = lambda q, n: np.ctypeslib.as_array(ct.cast(q, ct.POINTER(ct.c_double)), (n,)); v, d = s.form.v, s.form.d; load, bk, gl, dt = get(a[19], N), get(a[20], 8), get(a[14], N) / s.rn, a[13].value; L, B, r = np.zeros(N), np.zeros(8), 0.
        for _ in range(s.rn): l, b = np.zeros(N), np.zeros(8); a[13], a[14], a[19], a[20] = d(dt / s.rn), v(gl), v(l), v(b); r = s.lib.fluvial13(N, *a); L += l; B += b
        load += L; bk += B; return r
    def spread_pc(s, *a):
        if s.se == 1: return s.lib.spread_pc(*a)
        if (s.isl.step + 1) % s.se: np.ctypeslib.as_array(ct.cast(a[13], ct.POINTER(ct.c_double)), (8,))[4] = 1.; return 0
        a = list(a); a[8] = s.form.d(a[8].value * s.se); return s.lib.spread_pc(*a)
    def slides(s, *a):
        if s.ln == 1: return s.lib.slides(*a)
        a = list(a); dt, seed = a[11].value, a[14].value; assert dt == s.isl_dt
        for k in range(s.ln): a[11], a[14] = s.form.d(dt / s.ln), ct.c_uint64(seed + k * 10 ** 15); r = s.lib.slides(*a)
        return r
    def route(s, *a): s.ice = np.ctypeslib.as_array(ct.cast(a[5], ct.POINTER(ct.c_double)), (a[0],)).copy(); return s.lib.route(*a)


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
    out = Path(out); out.mkdir(parents=True); o = dict(x.split('=') for x in opt); lib = form.lib
    if o.get('lakes') == 'real': from dry_lakes import Lakes; lib = Lakes(lib, True)
    sp = Split(lib, form, o); w_ = o.get('bar', '').split(':'); sp.band = float(w_[0]) if w_[0] else None; sp.opened = 'open' in w_; sp.left = float(o['debris']) if 'debris' in o else None; assert sp.left is None or sp.band is not None, 'debris needs bar=H'; sp.counts = [] if 'count' in o else None; assert sp.band is None or sp.turns, 'bar needs shore=N'; bk = form.lib = Books(sp, int(o.get('draw', 0))); I = form.Island(int(seed), out); bk.isl = sp.isl = I; I.shot = lambda: None; I.snap = {}; t = time.time(); err = []; go = I.advance; trace = []; common = []; world_sea = form.world.sealevel
    def advance(dt):
        sp.isl_dt = dt; r = go(dt); err.append(abs(r[6])); b, A = I.f['bed'], I.mesh.area; L = b > 0
        if len(err) % max(1, round(500000 / float(step))) == 0: trace.append([float(I.t), round(float(A[L].sum() / 1e6), 2), round(float((b * A)[L].sum() / A[L].sum()), 1), round(float(b.max()), 1)]); S = world_sea(float(I.t)); wet = b > S; lk = I.last['mode'] == 2; L = wet & ~lk; T = A[L].sum(); common.append(dict(year=float(I.t), sea=round(S, 1), land_km2=float(T / 1e6), mean_height=float(((b - S) * A)[L].sum() / max(T, 1)), rock_above_sea_km3=float((np.maximum(b - I.f['sed'] - S, 0) * A)[L].sum() / 1e9), loose_mean=float((I.f['sed'] * A)[L].sum() / max(T, 1)), movers={k: [round(x, 4) for x in v] for k, v in bk.sum.items()}, worst_mass_error=max(err)))
        return r
    I.advance = advance
    if 'upliftevery' in o: n_, rate = int(o['upliftevery']), I.geo.rate; I.geo.rate = lambda g, a, b: np.zeros(len(g['z0'])) if (I.step + 1) % n_ else rate(g, b - n_ * (b - a), b) * n_
    if 'rain' in o: old = go; go = lambda dt: (setattr(I, 'rainN', None), old(dt))[1]
    if 'sea' in o: real, g = form.world.sealevel, float(o['sea']); form.world.sealevel = lambda t: real(min(-1.1e7 + g * np.ceil((t + 1.1e7) / g - 1e-6), -2.7e6))
    I.run([(120., -2.7e6, float(step), -1.1e7)]); b, A, f = I.f['bed'], I.mesh.area, I.f; L = b > 0
    rep = dict(seed=int(seed), step=float(step), options=opt, steps=len(err), nodes=len(b), seconds=round(time.time() - t, 1), worst_mass_error=max(err), land_km2=float(A[L].sum() / 1e6), mean_height=float((b * A)[L].sum() / A[L].sum()), highest=float(b.max()),
        land_above_200m_km2=float(A[b > 200].sum() / 1e6), loose_km3=float((f['sed'] * A).sum() / 1e9), loose_on_land_km3=float((f['sed'] * A)[L].sum() / 1e9), exported_km3=float(np.array(I.led)[:, 4].sum() / 1e9), loose_below_sea_km3=float((f['sed'] * A)[b <= world_sea(float(I.t))].sum() / 1e9), uplift_km3=float((f['cum'] * A).sum() / 1e9), movers={k: dict(zip(('rock_removed', 'lowered', 'raised'), (round(x, 3) for x in v))) for k, v in bk.sum.items()}, trace_year_land_mean_max=trace, common_times=common)
    if sp.ws: q = np.array(sp.attacks); (out / 'attacks.json').write_text(json.dumps(sp.attacks)); rep['attacks'] = dict(count=len(q), years=q[:, 2].sum(), cut_km3=q[:, 4].sum() / 1e9, front_km2_myr=q[:, 5].sum() / 1e12, reach_km2=q[:, 6].sum() / 1e6, sea_km2_myr=q[:, 7].sum() / 1e12, debris_moved_to_sea_km3=sp.moved / 1e9)
    if sp.turns: q = np.array(sp.wet); (out / 'turns.json').write_text(json.dumps(sp.wet)); rep['turns'] = dict(turns=sp.turns[0], inner=sp.turns[5], local=sp.turns[6], sea='own' if sp.turns[1] else 'still', laid='end' if sp.turns[2] else 'each', sea_map='first' if sp.turns[3] else 'every turn', river='every turn' if sp.turns[4] else 'last turn', river_carried_on_km3=sum(x[0] for x in sp.carried) / 1e9, river_without_way_km3=sum(x[1] for x in sp.carried) / 1e9, longest_way_points=max([x[2] for x in sp.carried] or [0]), attacks=len(q), years=q[:, 3].sum(), mean_sea_m=(q[:, 1] * q[:, 3]).sum() / q[:, 3].sum(), front_km2_myr=(q[:, 4] * q[:, 3]).sum() / 1e12, reach_km2=(q[:, 5] * q[:, 3]).sum() / 1e6, mean_sea_km2=(q[:, 6] * q[:, 3]).sum() / q[:, 3].sum() / 1e6, cut_km3=q[:, 7].sum() / 1e9, exported_in_turns_km3=q[:, 8].sum() / 1e9, left_in_place_km3=q[:, 9].sum() / 1e9)
    if sp.counts is not None: (out / 'counts.json').write_text(json.dumps(sp.counts))
    if sp.falls is not None: rep['falls'] = dict(zip('bars bar_area_m2 bar_volume_m3 cleared partly removed_m3 waiting_m2_years thin old_wait_m2_years at_sea_level collapses fallen_m3 kept_m3 new_piles removed_from_piles_m3 piles_partly piles_waiting_m2_years rock_to_debris_m3'.split(), (float(x) for x in sp.falls)))
    if sp.bars is not None: rep['bars'] = dict(zip('attempts area_m2 loose_m3 cleared not_cleared removed_m3 years_m2 under_1_cm old_years_m2 level_with_sea'.split(), map(float, sp.bars)))
    (out / 'run.json').write_text(json.dumps(rep, indent=1)); I.save('stage1'); (out / 'stage1-hist.npz').unlink(missing_ok=True)
    print(seed, step, *opt, 'land %.1f km2 mean %.0f m max %.0f m | rivers lower %.1f raise %.1f' % (rep['land_km2'], rep['mean_height'], rep['highest'], rep['movers']['fluvial13']['lowered'], rep['movers']['fluvial13']['raised']), 'err %.0e' % rep['worst_mass_error'], '%.0f s' % rep['seconds'])


if __name__ == '__main__':
    main(*sys.argv[1:])
