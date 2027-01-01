"""Small cases with known answers for the slope measure, the creep of the engine and the repeat of it in hill_ledger.py.   Run:  python test_hill_ledger.py BUILD"""
import ctypes as ct, sys
from pathlib import Path
import numpy as np
from hill_ledger import Ledger, MOVERS, creep_again, slope

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'engine')); from form import lib
v = lambda a: a.ctypes.data_as(ct.c_void_p); d = ct.c_double


def strip(x, width=10.):
    """A row of cells with centres x. Each face lies half way between two centres, so cells differ in area."""
    n = len(x); p = [0]; nb, L = [], []; e = np.r_[x[0] - (x[1] - x[0]) / 2, (x[1:] + x[:-1]) / 2, x[-1] + (x[-1] - x[-2]) / 2]
    for i in range(n):
        for j in (i - 1, i + 1):
            if 0 <= j < n: nb.append(j); L.append(abs(x[i] - x[j]))
        p.append(len(nb))
    return np.array(p, 'i4'), np.array(nb, 'i4'), np.array(L), np.full(len(nb), width), np.diff(e) * width, np.c_[x, np.zeros(n)]


def creep(m, bed, sed, dt, sub, D=.02, Sc=.95, prod=0., skip=None):
    p, nb, L, fw, A, xy = m; N = len(bed); b, s = bed.copy(), sed.copy(); k = np.zeros(N, 'u1') if skip is None else skip; P, K = np.full(N, float(prod)), np.full(N, D)
    lib.creep(N, v(p), v(nb), v(L), v(fw), v(A), v(k), v(P), v(K), d(Sc), d(dt), sub, v(b), v(s)); r = creep_again(p, nb, L, fw, A, xy, k, P, K, Sc, dt, sub, bed, sed)
    assert np.abs(r[0] - b).max() < 1e-11 and np.abs(r[1] - s).max() < 1e-11, 'the repeat differs from the engine'; return b, s, r[2], r[3]


x = np.arange(21) * 20.; m = strip(x); A = m[4]
# 1. Direction and size. An even slope of 0.3, thick soil: the same flux everywhere, so only the ends change. Flux = D S / (1 - (S/Sc)^2), m2 a year.
S, D, dt = .3, .02, 50.; q = D * S / (1 - (S / .95) ** 2); z = 500 - S * x; b, s, qa, qp = creep(m, z, np.full(21, 50.), dt, 1)
assert np.allclose((b - z)[1:-1], 0, atol=1e-12) and np.isclose((b - z)[0] * A[0], -q * 10 * dt) and np.isclose((b - z)[-1] * A[-1], q * 10 * dt) and np.allclose(qa[1:-1], q) and np.allclose(qa, qp); print('direction and size ok, flux %.6f m2/yr' % q)
# 2. Datum. The same slope 1,000 m higher, and turned around.
assert np.allclose(creep(m, z + 1000, np.full(21, 50.), dt, 1)[0] - 1000, b, atol=1e-10) and np.allclose(creep(m, z[::-1].copy(), np.full(21, 50.), dt, 1)[0][::-1], b, atol=1e-10); print('datum and mirror ok')
# 3. Area weighting. Cells of 10 to 40 m: volume is kept, mean height is not.
rng = np.random.default_rng(1); xx = np.cumsum(rng.uniform(10, 40, 40)); mm = strip(xx); zz = rng.uniform(0, 15, 40); bb, ss, *_ = creep(mm, zz, np.full(40, 3.), 200., 4); e = ((bb - zz) * mm[4]).sum(); assert abs(e) < 1e-9 and np.abs(bb - zz).max() > .01 and abs((bb - zz).sum()) > 1e-3; print('area weighted volume kept, %.1e m3' % e)
# 4. Shape in balance. Slow lowering E at the foot, gentle slopes, soil never short. Every face carries all ground made above it: z falls by E dx^2 k / D from cell k to k + 1. Started from flat ground.
E, n, dx = 2e-5, 11, 10.; mb = strip(np.arange(n) * dx); big = np.full(n, 1e3); z = np.zeros(n); want = np.array([E * dx ** 2 / D * sum(range(i + 1, n)) for i in range(n)])
for _ in range(5000):   # 2.5 million years, ten times the response time of this slope. The engine has no uplift in creep, so it is added here; the foot is held
    z, _, _, _ = creep(mb, z + E * 500., big, 500., 1, Sc=1e6); z[-1] = 0.
assert np.allclose(z, want, atol=1e-3 * want[0] + 1.1 * E * 500), np.abs(z - want).max(); print('balance shape ok, largest gap %.4f m of %.2f m' % (np.abs(z - want).max(), want[0]))
# 5. Time. Soil that forms on flat ground without loss does not depend on how the time is cut, and follows h0 ln(1 + P t / h0).
f = np.zeros(21); one = creep(m, f, f, 5e4, 1, prod=6.6e-4)[1]; t = f.copy()
for _ in range(50): t = creep(m, f, t, 1e3, 1, prod=6.6e-4)[1]
assert np.allclose(one, t) and np.allclose(one, .45 * np.log1p(6.6e-4 * 5e4 / .45)); print('soil does not depend on the time cut, %.3f m in 50,000 years' % one[0])
# 6. Supply. Bare rock that makes no soil sends nothing down.
z = 500 - .6 * x; b, s, qa, qp = creep(m, z, np.zeros(21), 100., 2); assert np.array_equal(b, z) and qa.max() == 0 and qp.min() > 0; print('no soil, no flux')
# 7. Slope measure. A tilted plane on an uneven mesh gives its own angle at every node, whatever the datum.
from scipy.spatial import Delaunay
xy = rng.uniform(0, 1000, (400, 2)); tr = Delaunay(xy).simplices; z = np.tan(np.deg2rad(23.)) * (xy[:, 0] * .6 + xy[:, 1] * .8); assert np.allclose(slope(xy, tr, z), 23.) and np.allclose(slope(xy, tr, z + 5e3), 23.) and np.allclose(slope(xy, tr[:, ::-1], -z), 23.); print('slope ok')
# 8. Books. Every process must land under its own name, creep too, which has a method of its own. Each fake call lowers node 3 by 2 m, 1 m of it soil.
import types
class Fake:
    def __getattr__(s, k):
        def f(*a): I.f['bed'][3] -= 2; I.f['sed'][3] -= 1
        return f
M = types.SimpleNamespace(N=5, area=np.array([1., 2, 3, 4, 5]), xy=rng.uniform(0, 9, (5, 2)), tri=np.array([[0, 1, 2], [2, 3, 4]])); I = types.SimpleNamespace(mesh=M, f=dict(bed=np.full(5, 90.), sed=np.full(5, 40.)), t=0., step=1)
g = Ledger(Fake()); g.sealevel = lambda t: 0.; g.isl = I; g.open(); g.on, g.bin, g.last = True, None, (I.f['bed'].copy(), I.f['sed'].copy())
for k in MOVERS: getattr(g, k)(*range(14))
I.f['bed'][1] += 1; g.book('between', *g.last)
for k in MOVERS: assert np.array_equal(g.net[k][0], [0, 0, 0, -8, 0]) and np.array_equal(g.net[k][1], [0, 0, 0, -4, 0]), k
assert np.array_equal(g.net['between'][0], [0, 2, 0, 0, 0]); print('every process is booked under its own name, by area')
