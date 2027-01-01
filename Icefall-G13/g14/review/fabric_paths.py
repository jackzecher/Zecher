"""How much damaged rock is there, and does it join up? Input fields only, before any erosion. Read only.

Each build's own geology code makes its fracture field (stored damage, 0 to 1.5) on the same 1,280 x 1,280 grid of 30 m cells. All numbers cover the same disc of
11.8 km radius that the first mesh resolves finely. For each damage threshold:
  area       share of the disc above it, on the 30 m grid and on the nodes of the shared first mesh, weighted by node area
  axis       total length of fracture axes whose own damage exceeds it (fractures that overlap each count)
  paths      8-connected patches of cells above it. Path length is the longest shortest route within a patch, found by repeated sweeps, so it is a close lower bound
  mean path  path length averaged over damaged cells: the path that a randomly chosen damaged cell belongs to
Run:  python fabric_paths.py OUTPUT.json SEED NAME=BUILD [NAME=BUILD ...]        the first build needs its compiled engine, for the mesh
"""
import importlib.util, json, sys, tempfile
from pathlib import Path
import numpy as np
from scipy.ndimage import find_objects, label
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

CUTS, RADIUS = (.25, .5, 1.), 11800.


def load(build, seed):
    text = (Path(build) / 'engine/world.py').read_text(); end = '        s.corr=1.5*C_\n'; assert text.count(end) == 1
    m = text.split('for x0,y0,L,t,b in zip(cx')[1].split(')')[0]; used = int(m[2:m.index(']')]) if m.startswith('[:') else ''
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / 'w.py'; f.write_text(text.replace(end, end + f'        s.raw=dict(x=cx[:{used}],y=cy[:{used}],L=ln[:{used}],t=th[:{used}],b=bend[:{used}])\n'))
        spec = importlib.util.spec_from_file_location('w_' + str(abs(hash(str(build)))), f); w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w); return w, w.Geology(seed)


def path_length(cells):
    """Longest shortest route in one 8-connected patch, in cells. Three sweeps from the farthest cell found so far."""
    k = -np.ones(cells.shape, int); k[cells] = np.arange(cells.sum()); n = cells.sum(); i, j, d = [], [], []
    for a, b, c in ((0, 1, 1.), (1, 0, 1.), (1, 1, 2 ** .5), (1, -1, 2 ** .5)):
        p, q = (k[:k.shape[0] - a, :k.shape[1] - b], k[a:, b:]) if b >= 0 else (k[:k.shape[0] - a, -b:], k[a:, :b]); ok = (p >= 0) & (q >= 0); i.append(p[ok]); j.append(q[ok]); d.append(np.full(ok.sum(), c))
    g = coo_matrix((np.concatenate(d), (np.concatenate(i), np.concatenate(j))), (n, n)).tocsr(); s, best = 0, 0.
    for _ in range(4):
        r = dijkstra(g, directed=False, indices=s); s = int(r.argmax()); best = max(best, float(r[s]))
    return best


def selftest():
    a = np.zeros((40, 40), bool); a[5, 3:33] = True; assert abs(path_length(a) - 29) < 1e-9
    a[5:25, 32] = True; assert abs(path_length(a) - (28 + 2 ** .5 + 18)) < 1e-9
    return 'straight and bent line pass'


def main(target, seed, *jobs):
    rep = dict(seed=int(seed), selftest=selftest(), builds={})
    for job in jobs:
        name, build = job.split('=', 1); w, g = load(build, int(seed)); n = g.corr.shape[0]; dx = w.W / n; y, x = (np.indices((n, n)) + .5) * dx; disc = np.hypot(x - w.C, y - w.C) < RADIUS; F = g.raw; out = {}
        ins = np.hypot(F['x'] - w.C, F['y'] - w.C) < RADIUS; L = F['L'][ins]
        area = np.pi * (RADIUS / 1e3) ** 2; out['per_km2'] = dict(fractures=round(float(len(L) / area), 2), length_km=round(float(L.sum() / 1e3 / area), 2), longer_than_2_km=round(float((L > 2000).sum() / area), 3), whole_grid_fractures=round(len(F['L']) / (w.W / 1e3) ** 2, 2), whole_grid_length_km=round(float(F['L'].sum() / 1e3 / (w.W / 1e3) ** 2), 2))
        out['fractures'] = dict(used=len(F['L']), centred_in_disc=int(ins.sum()), total_length_km=round(float(L.sum() / 1e3), 1), length_m_50_95_100=[round(float(v)) for v in np.percentile(L, [50, 95, 100])], longer_than_2_km=int((L > 2000).sum()))
        out['mean_damage_in_disc'] = round(float(g.corr[disc].mean()), 4)
        p = np.linspace(-.5, .5, 401)[None]; W_ = .01 * F['L']; own = 1.5 * np.minimum(1, W_ / np.maximum(W_, 24) * 1.15)[:, None] * np.clip(1 - (2 * p) ** 2, 0, 1) ** .7
        ax = F['x'][:, None] + np.cos(F['t'])[:, None] * p * F['L'][:, None]; ay = F['y'][:, None] + np.sin(F['t'])[:, None] * p * F['L'][:, None]; near = np.hypot(ax - w.C, ay - w.C) < RADIUS
        for c in CUTS:
            hit = (g.corr > c) & disc; lab, m = label(hit, np.ones((3, 3))); size = np.bincount(lab.ravel(), minlength=m + 1)[1:]; length = np.zeros(m)
            for q, box in enumerate(find_objects(lab)): length[q] = path_length(lab[box] == q + 1) if size[q] > 1 else 0
            big = int(size.argmax()) if m else 0
            out[f'above_{c:g}'] = dict(area_pct=round(100 * float(hit.sum() / disc.sum()), 2), axis_km=round(float(((own > c) & near).mean(1) @ F['L'] / 1e3), 1), patches=int(m), longest_path_km=round(float(length.max(initial=0) * dx / 1e3), 2),
                                       mean_path_km=round(float((length * size).sum() / max(1, size.sum()) * dx / 1e3), 2), largest_patch_share_of_damage_pct=round(100 * float(size[big] / max(1, size.sum())), 1))
        rep['builds'][name] = out; rep.setdefault('grids', {})[name] = g
    grids = rep.pop('grids'); sys.path.insert(0, str(Path(jobs[0].split('=', 1)[1]).resolve() / 'engine')); import form
    with tempfile.TemporaryDirectory() as t:                                # the first mesh is the same in every build
        o = form.Island(int(seed), Path(t)); o.start(120., -1.1e7); xy, area = o.mesh.xy, o.mesh.area; near = np.hypot(xy[:, 0] - w.C, xy[:, 1] - w.C) < RADIUS; o.log.close()
        for name, g in grids.items():
            v = g.at(xy)['corr']
            for c in CUTS: rep['builds'][name][f'above_{c:g}']['area_on_first_mesh_pct'] = round(100 * float(area[near & (v > c)].sum() / area[near].sum()), 2)
    rep['first_mesh'] = dict(nodes_in_disc=int(near.sum()), spacing_m=120)
    Path(target).write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
