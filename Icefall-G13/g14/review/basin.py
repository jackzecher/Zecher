"""Closed basins in the ground of saved states, measured with the model's own routing on its own mesh (ice left out).
Run:  python basin.py BUILD OUT.json NAME=STATE.npz [NAME=STATE.npz ...]      STATE: a saved stage file, or STAGE4.npz+end.npz for the end of a run of hole.py
A basin is a connected patch of ground below its lowest rim, outside the sea. Depth is from rim to lowest ground, length and width are the extents along and across the main axis of the patch.
Kept: deeper than 20 m and more than 1 million m3, as in Haeberli and others 2016 (over 1 million m3). `hole` is the basin with the greatest depth within 2.5 km of (21.5, 17.3) km.
"""
import json, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from hole import engine


def measure(form, path):
    path, _, end = path.partition('+'); I = form.Island.load(path, '/tmp'); H = None
    if end:
        with np.load(end) as z: assert np.array_equal(z['xy'], I.mesh.xy); I.f['bed'], I.f['sed'], H, I.t = z['bed'].copy(), z['sed'].copy(), z['ice'].copy(), -22000.
    M, f, N = I.mesh, I.f, I.mesh.N; v, d = form.v, form.d; sea = form.world.sealevel(I.t); oc = np.empty(N, 'u1'); w, ln = np.empty(N), np.empty(N); rec, od = np.empty(N, 'i4'), np.empty(N, 'i4')
    form.lib.route(N, v(M.p), v(M.nb), v(M.L), v(f['bed']), v(np.zeros(N)), v(M.rim), d(sea), v(oc), v(w), v(rec), v(ln), v(od)); dep = np.where(oc == 0, w - f['bed'], 0); wet = dep > .01
    a = np.repeat(np.arange(N), np.diff(M.p)); b = np.asarray(M.nb); k = wet[a] & wet[b] & (np.abs(w[a] - w[b]) < 1e-6); lab = connected_components(coo_matrix((np.ones(k.sum(), 'i1'), (a[k], b[k])), (N, N)), directed=False)[1]
    if H is None:
      with np.load(path) as z: H = np.maximum(M.node(z['H']), 0) if 'H' in z and z['H'].size > 1 else np.zeros(N)
    A = M.area; i = np.nonzero(wet)[0]; vol = np.bincount(lab[i], dep[i] * A[i], N) / 1e6; o = np.argsort(lab[i], kind='stable'); i = i[o]; cut = np.flatnonzero(np.diff(lab[i])) + 1; out = []
    for q in np.split(i, cut):
        h = dep[q].max()
        if h < 20 or vol[lab[q[0]]] < 1 or len(q) < 4: continue
        x = M.xy[q]; c = x - x.mean(0); e = np.linalg.eigh(np.cov(c.T))[1]; t = sorted(np.ptp(c @ e, axis=0)); j = q[np.argmax(dep[q])]
        out.append(dict(x_km=round(float(M.xy[j, 0]) / 1e3, 2), y_km=round(float(M.xy[j, 1]) / 1e3, 2), depth=round(float(h), 1), mean_depth=round(float(vol[lab[q[0]]] * 1e6 / A[q].sum()), 1), length=round(float(t[1])), width=round(float(t[0])), km2=round(float(A[q].sum() / 1e6), 3), Mm3=round(float(vol[lab[q[0]]]), 1), rim=round(float(w[j]), 1), rock_depth=round(float((w - f['bed'] + f['sed'])[q].max()), 1),
            depth_to_length=round(float(h / t[1]), 3), ice_surface_at_lowest=round(float((f['bed'] + H)[j]), 1), ice_at_lowest=round(float(H[j]), 1), sealed_share=round(float(A[q][(H[q] > 5) & ((f['bed'] + .917 * H)[q] < w[q] - .1)].sum() / A[q].sum()), 2)))
    out.sort(key=lambda b: -b['depth']); near = [b for b in out if np.hypot(b['x_km'] - 21.5, b['y_km'] - 17.3) < 2.5]
    return dict(year=float(I.t), sea=float(sea), basins=len(out), steeper_than_one_in_five=sum(b['depth_to_length'] > .2 for b in out), hole=near[0] if near else None, deepest=out[:6], all_depth_length=[(b['depth'], b['length']) for b in out])


def main(build, target, *runs):
    form = engine(build); rep = {}
    for r in runs:
        n, p = r.split('='); m = rep[n] = measure(form, p); h = m['hole']
        print('%-16s %7.0f | %3d basins, %2d deeper than length/5 | hole %s' % (n, m['year'], m['basins'], m['steeper_than_one_in_five'], h and {k: h[k] for k in 'x_km y_km depth length width Mm3 rim ice_surface_at_lowest depth_to_length sealed_share'.split()}))
        print('      others', [(b['x_km'], b['y_km'], b['depth'], b['length'], b['depth_to_length'], b['ice_surface_at_lowest'], b['rim']) for b in m['deepest'][:4] if b is not h])
    open(target, 'w').write(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
