"""Independent check of g14/lakes/REACH.md: does the gain in gauges with 30 L/s or more on all 335 days hold, and how many separate streams is it?
Run:  python streams.py COMBO_FOLDER SEED [STAGE6]      COMBO_FOLDER is g14/lakes/combo. STAGE6 is the state named by sha in SEED-coupled.json. Without it only the tables are counted.
Uses nothing from g14/lakes except its tables. Lakes are rebuilt from the state, and every release is walked down the receivers one vertex at a time.
"""
import csv, glob, gzip, hashlib, json, sys
import numpy as np


def main(combo, seed, state=None):
    rows = []
    for f in sorted(glob.glob(f'{combo}/{seed}-duration-*.csv.gz')):
        with gzip.open(f, 'rt') as h: rows += list(csv.DictReader(h))
    V = np.array([int(r['vertex']) for r in rows]); T = {k: np.array([int(r[k]) for r in rows]) for k in rows[0] if k not in ('vertex', 'm')}; m = np.array([float(r['m']) for r in rows]); J = json.load(open(f'{combo}/{seed}-coupled.json')); D = 335
    a, b = T['s1_30'] == D, T['s2_30'] == D; gain = b & ~a; out = dict(seed=int(seed), gauges=len(V), unique=len(set(V.tolist())), always={k: int((T[k] == D).sum()) for k in T}, gained=int(gain.sum()), lost=int((a & ~b).sum()), gained_km=float(m[gain].sum() / 1e3),
        gauge_days_s1=int(T['s1_30'].sum()), gauge_days_s2=int(T['s2_30'].sum()), days_in_s1_of_gained=dict(zip(('least', 'quarter', 'median', 'three_quarters', 'most'), np.quantile(T['s1_30'][gain], [0, .25, .5, .75, 1]).tolist())),
        at_least={d: [int((T['s1_30'] >= d).sum()), int((T['s2_30'] >= d).sum())] for d in (275, 300, 320, 330, 335)}, json_agrees=all(J[k.upper()]['0.03' if c == '30' else '0.008']['always'] == int((T[f'{k}_{c}'] == D).sum()) for k in ('s1', 's2') for c in ('8', '30')))
    if state:
        assert hashlib.sha256(open(state, 'rb').read()).hexdigest() == J['check']['sha'], 'not the same island'
        z = np.load(state); p, nb, rec, mode, sea, bed, w, H = z['p'], z['nb'], z['l_rec'], z['l_mode'], z['l_ocean'].astype(bool), z['f_bed'], z['l_w'], z['l_H']; N = len(rec)
        from scipy.sparse import csr_matrix; from scipy.sparse.csgraph import connected_components as cc
        keep = (w > bed + np.where(H > 5, H, 0)) & ~sea; i = np.repeat(np.arange(N), np.diff(p)); k = keep[i] & keep[nb]; n, lab = cc(csr_matrix((np.ones(k.sum()), (i[k], nb[k])), (N, N)), directed=False); lab = np.where(keep, lab, -1); ids = np.unique(lab[keep]); lake = np.full(N, -1); lake[keep] = np.searchsorted(ids, lab[keep]); n = len(ids)
        cross = np.flatnonzero(keep & (lake[rec] != lake)); ends = [set(rec[cross[lake[cross] == g]].tolist()) for g in range(n)]
        kinds = np.zeros((n, 3), int); np.add.at(kinds, (lake[keep], mode[keep]), 1)
        out['lakes'] = dict(count=n, one_outlet_each=all(len(e) == 1 for e in ends), pond_points_outside=int(((mode == 2) & ~keep).sum()), with_pond_and_river_points=int(((kinds[:, 2] > 0) & (kinds[:, 0] > 0)).sum()), only_river_points=int(((kinds[:, 2] == 0) & (kinds[:, 1] == 0)).sum()), with_ice_points=int((kinds[:, 1] > 0).sum()), river_points_inside=int(kinds[:, 0].sum()))
        at = np.full(N, -1); at[V] = np.arange(len(V)); below = np.zeros(len(V), bool); hits = 0; loops = 0
        for e in ends:
            x = next(iter(e)); steps = 0
            while not sea[x] and lake[x] < 0:
                if at[x] >= 0: below[at[x]] = True; hits += 1
                x = rec[x]; steps += 1
                if steps > N: loops += 1; break
        out['tables_valid'] = dict(all_river_points=bool((mode[V] == 0).all()), none_in_lakes=bool((lake[V] < 0).all()), none_in_sea=bool(~sea[V].any()), downstream_of_lake=int(below.sum()), walked_visits=hits, loops=loops)
        near = (T['s1_30'] >= 200) & (T['s1_30'] < D); out['share_below_a_lake'] = dict(all_gauges=float(below.mean()), always_s1=float(below[a].mean()), gained=float(below[gain].mean()), s1_200_to_334_days=float(below[near].mean()), s1_200_to_334_days_not_gained=float(below[near & ~gain].mean()), chance_to_gain_below=float(gain[near & below].mean()), chance_to_gain_elsewhere=float(gain[near & ~below].mean()))
        def pieces(mask):   # joined where one is the receiver of the other
            idx = np.flatnonzero(mask); pos = np.full(N, -1); pos[V[idx]] = np.arange(len(idx)); r = pos[rec[V[idx]]]; ok = r >= 0; c, l = cc(csr_matrix((np.ones(ok.sum()), (np.flatnonzero(ok), r[ok])), (len(idx),) * 2), directed=False); size = np.bincount(l); return idx, c, l, size, ok, r
        idx, c, l, size, ok, r = pieces(gain); tail = idx[~ok]; d = rec[V[tail]]; joins = (at[d] >= 0) & a[at[d]]; km = np.bincount(l, m[idx]) / 1e3
        order = np.argsort(-km); par = np.where(sea | (rec == np.arange(N)), np.arange(N), rec)
        for _ in range(25): par = par[par]
        out['gained_pieces'] = dict(count=int(c), extend_an_always_reach_upstream=int(joins.sum()), gauges_in_those=int(size[l[~ok][joins]].sum()), largest=size[order][:10].tolist(), share_of_five_longest=float(np.sort(km)[::-1][:5].sum() / km.sum()), single_gauges=int((size == 1).sum()), river_mouths=int(len(set(par[V[idx]].tolist()))))
        for name, x in (('s1', a), ('s2', b)): _, c, l, size, _, _ = pieces(x); idx = np.flatnonzero(x); out[f'always_{name}'] = dict(gauges=int(x.sum()), km=float(m[x].sum() / 1e3), pieces=int(c), river_mouths=int(len(set(par[V[idx]].tolist()))), heads=int((np.bincount(at[rec[V[idx]]][(at[rec[V[idx]]] >= 0)], minlength=len(V))[idx] == 0).sum()))
    print(json.dumps(out, indent=1)); return out


if __name__ == '__main__': main(*sys.argv[1:])
