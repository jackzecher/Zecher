"""Small cases for low_ground.py.   Run:  python test_low_ground.py"""
import ctypes as ct, types
import numpy as np
from scipy.spatial import Delaunay
from hill_ledger import MOVERS
from low_ground import KIND, LIFT, RK, ROCK, UP, Tracers, table

N = 6; A = np.arange(1., N + 1)
def world(t): 
    M = types.SimpleNamespace(N=N, area=A); I = types.SimpleNamespace(mesh=M, t=t, step=1, f=dict(bed=np.full(N, 90.), sed=np.full(N, 9.))); I.f['x_dry'] = np.full(N, 7.); I.f.update({'x_rk_' + k: np.zeros(N) for k in RK}); I.f.update({'x_up_' + k: np.zeros(N) for k in UP}); return I
class Fake:   # every call lowers node 1 by 3 m, 2 m of it soil, and lays 1 m of soil on node 2
    def __init__(s, I): s.I = I
    def __getattr__(s, k):
        def f(*a): F = s.I.f; F['bed'][1] -= 3; F['sed'][1] -= 2; F['bed'][2] += 1; F['sed'][2] += 1
        return f
assert set(LIFT) == set(MOVERS) and set(ROCK) <= set(MOVERS)
for iced in (False, True):
    I = world(-1e5); g = Tracers(Fake(I)); g.isl, g.on, g.H = I, True, np.full(N, iced)
    for k in MOVERS: getattr(g, k)(*range(14))
    want = {r: sum(v == r for v in ROCK.values()) for r in RK}; lift = {u: sum(v == u for v in LIFT.values()) for u in UP}
    if iced: want['rivers'] -= 1; want['ice'] += 1; lift['river'] -= 1; lift['ice'] += 1   # under ice the river call also cuts as ice
    for r in RK: assert np.array_equal(I.f['x_rk_' + r], [0, want[r], 0, 0, 0, 0]), (r, I.f['x_rk_' + r])
    for u in UP: assert np.array_equal(I.f['x_up_' + u], [0, -3 * lift[u], lift[u], 0, 0, 0]), u
I = world(-9e5); g = Tracers(Fake(I)); g.isl, g.on, g.H = I, True, np.zeros(N, bool); g.coast13(*range(14)); assert I.f['x_rk_sea'][1] == 1 and not I.f['x_up_sea'].any(); print('rock and ground go to the right taker, with and without ice, and added ground counts only from 200,000 years on')
# Clock: wet spots go to 0, dry ones gain the step, once per step.
class R:
    def route(s, *a): pass
I = world(-1e5); g = Tracers(R()); g.isl, g.on, g.fresh, g.dt = I, True, True, 400.; H = np.zeros(N); oc = np.array([1, 0, 0, 1, 0, 0], 'u1'); p = lambda q: q.ctypes.data_as(ct.c_void_p); a = [N, 0, 0, 0, 0, p(H), 0, 0, p(oc), 0, 0, 0, 0]
g.route(*a); g.route(*a); assert np.array_equal(I.f['x_dry'], [0, 407, 407, 0, 407, 407]); print('clock ok')
# Table: a ramp of 4 degrees, kinds in strips, shares by area.
y, x = np.mgrid[0:41, 0:41] * 20.; xy = np.c_[x.ravel(), y.ravel()].astype(float); tri = Delaunay(xy).simplices; n = len(xy); z = 3 + np.tan(np.deg2rad(4)) * xy[:, 1]; q = np.zeros(n)
e1, e2 = xy[tri[:, 1]] - xy[tri[:, 0]], xy[tri[:, 2]] - xy[tri[:, 0]]; ar = np.bincount(tri.ravel(), np.repeat(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 6, 3), n)
band = (xy[:, 0] // 160).astype(int); dry = np.select([band == 0, band == 1, band == 2], [1e3, 1e3, 1.2e5], 3e5); sed = np.where(band == 3, 6., 1.); mode = np.where(band == 0, 2, 0)
F = dict(bed=z, sed=sed, x_dry=dry, **{'x_rk_' + k: q + (k == 'soil') for k in RK}, **{'x_up_' + k: q for k in UP}); I = types.SimpleNamespace(mesh=types.SimpleNamespace(N=n, area=ar, xy=xy, tri=tri), f=F, last=dict(ocean=q, mode=mode)); t = table(I)
for k, r in t.items():
    assert k.endswith('under 8') and abs(sum(r['kind'].values()) - 100) < .3 and r['largest_rock_taker']['soil'] == 100; lo, hi = float(k.split()[0]), float(k.split()[2])
    m = (z >= lo) & (z < hi); w = [100 * ar[m & c].sum() / ar[m].sum() for c in (band == 0, band == 1, band == 2, band == 3, band > 3)]; assert all(abs(r['kind'][a] - b) < .06 for a, b in zip(KIND, w)), (k, r['kind'], w); assert abs(r['km2'] - ar[m].sum() / 1e6) < .006
print('table ok,', len(t), 'bands')
