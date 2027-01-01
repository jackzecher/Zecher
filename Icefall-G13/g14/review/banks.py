"""Why does drawn river water stand above the ground beside it, and could a better water level alone fix it? Read only.

G13 sets the clear-water level at each routed 20 m node to that node's own ground elevation (connected/export.py, z=b[c]).
At lateral offset x from the centreline, with the viewer's 10 m ground g(x), level rz and obstruction rise, this identity is exact:
    g(+-x) - level = node + course + tilt(+-) + bowl - rise
  node    g(0) - rz at the two routed nodes either side, interpolated: 10 m terrain against the routed level
  course  what is left of g(0) - rz between nodes: the ground is not straight along the drawn course
  tilt    +-(g(+x) - g(-x)) / 2, the sideways slope of the viewer's ground
  bowl    (g(+x) + g(-x)) / 2 - g(0), positive in a valley floor, negative on a rib
The viewer alone cannot say whether tilt and bowl are real or were smoothed in by the 10 m raster. The raw mesh is needed for that.
Shares are attributed by averaging over every order of switching the five terms on (Shapley), so they sum to the total.
Then, per section: is there any level that carries the assigned flow and is held by both banks?
And in plan, starting on ground lower than the adjacent water:
  lip    is there a route with no lip above that water to ground 5 m outside every channel? Generous on steep valley sides.
  trace  always wet the lowest neighbouring cell next, filling hollows on the way. Does it re-enter a channel, get 5 m clear of
         every bank first, or leave the 35 m window while still close by? Gravity only: no discharge, soil loss or erosion.
Nothing here is a target, and no model file is changed.
Run from the repository root:  python Icefall-G13/g14/review/banks.py OUTPUT.json [FIGURE.png] [VIEWER.html] [SEED ...]
"""
import base64, heapq, itertools, json, math, os, shutil, sys, time
from pathlib import Path
import numpy as np
from scipy.ndimage import label
from scipy.spatial import cKDTree
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
N, RNG, M, SPAN, EDGE, GAP, PLAN = 20000, 20270106, 60, 3., 1.05, .05, 300
TERMS = ('node', 'course', 'tilt', 'bowl', 'rise')
JS = r"""
xy64 => { const xy = new Float64Array(Uint8Array.from(atob(xy64), c => c.charCodeAt(0)).buffer), out = new Float32Array(xy.length*2), cap = 1600000;
 for (let f = 0; f < xy.length; f += cap) out.set(ISL.survey(xy.slice(f, f+cap), .05, [12800, 12800], true), 2*f);
 const b = new Uint8Array(out.buffer); let s = ''; for (let j = 0; j < b.length; j += 32768) s += String.fromCharCode(...b.subarray(j, j+32768)); return btoa(s); }
"""


def survey(p, xy):
    """bed, top, native ground per point."""
    xy = np.ascontiguousarray(xy, 'f8')
    v = np.frombuffer(base64.b64decode(p.evaluate(JS, base64.b64encode(xy.tobytes()).decode())), 'f4').reshape(-1, 4)[:, :3].astype(float)
    assert np.isfinite(v).all()
    return v.reshape(xy.shape[:-1] + (3,))


def shapley(terms):
    """Average marginal change in P(margin < -GAP) over all orders of adding the terms."""
    n = len(TERMS)
    p = {s: float((sum((terms[k] for k in s), np.zeros_like(terms['node'])) < -GAP).mean()) for r in range(n + 1) for s in itertools.combinations(TERMS, r)}
    share = {}
    for k in TERMS:
        rest = [t for t in TERMS if t != k]
        share[k] = sum(math.factorial(r) * math.factorial(n - 1 - r) / math.factorial(n) * (p[tuple(t for t in TERMS if t in s or t == k)] - p[s])
                       for r in range(n) for s in itertools.combinations(rest, r))
    return dict(total=round(p[TERMS], 4), attributed={k: round(v, 4) for k, v in share.items()},
                only_this={k: round(p[(k,)], 4) for k in TERMS}, without_this={k: round(p[tuple(t for t in TERMS if t != k)], 4) for k in TERMS})


def held(u, bed, mean, bank, reach):
    """Lowest level that carries the clear section's conveyance inside the nominal width, and the level the lower bank can hold within `reach` half-widths."""
    inner = np.abs(u) <= 1 + 1e-9
    e = np.ones(inner.sum()); e[[0, -1]] = .5
    want = (np.maximum(0, mean[:, None] - bank[:, None] * u[inner] ** 2) ** (5 / 3) * e).sum(1)
    z = bed[:, inner]
    lo, hi = z.min(1), np.maximum(0, z.max(1)) + 8
    for _ in range(45):
        mid = .5 * (lo + hi)
        up = (np.maximum(0, mid[:, None] - z) ** (5 / 3) * e).sum(1) < want
        lo, hi = np.where(up, mid, lo), np.where(up, hi, mid)
    need = .5 * (lo + hi)
    spill = np.minimum(bed[:, (u >= 1 - 1e-9) & (u <= reach + 1e-9)].max(1), bed[:, (u <= -1 + 1e-9) & (u >= -reach - 1e-9)].max(1))
    return need, spill


def trace(z, water, clear, start, level):
    """Lowest-first spreading from `start`. 1 re-enters a channel, 2 gets clear of all banks, 3 leaves the window, 4 stays in a hollow."""
    R, C = z.shape
    seen, heap, high = {start}, [(z[start], start)], -np.inf
    while heap:
        h, (a, b) = heapq.heappop(heap)
        high = max(high, h)
        if high >= level: return 4
        if water[a, b]: return 1
        if clear[a, b]: return 2
        if a in (0, R - 1) or b in (0, C - 1): return 3
        for c in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1), (a - 1, b - 1), (a - 1, b + 1), (a + 1, b - 1), (a + 1, b + 1)):
            if c not in seen:
                seen.add(c); heapq.heappush(heap, (z[c], c))
    return 4


def controlled():
    """A straight channel on a plane and in a V valley, with no raster, mesh or stone error at all."""
    u = np.linspace(-SPAN, SPAN, 2 * M + 1)
    w, mean, bank = 2., .2, .35
    rows = {}
    for name, ground in (('flat', 0 * u), ('sideways_slope_0.05', .05 * w * u), ('sideways_slope_0.2', .2 * w * u), ('V_valley_slope_0.2', .2 * w * np.abs(u))):
        for cut, drop in (('level_at_node_ground', 0.), ('bank_top_at_node_ground', bank - mean)):
            bed = np.where(np.abs(u) <= 1, np.minimum(ground + drop, bank * u ** 2 - mean), ground + drop)[None]
            need, spill = held(u, bed, np.array([mean]), np.array([bank]), 2.)
            rows[f'{name}, {cut}'] = dict(lower_ground_minus_level_at_1_05_half_widths=round(float(min(np.interp([EDGE, -EDGE], u, ground + drop))), 4),
                                          level_needed=round(float(need[0]), 4), level_lower_bank_holds=round(float(spill[0]), 4), held=bool(need[0] <= spill[0] + 1e-3))
    assert abs(rows['sideways_slope_0.2, level_at_node_ground']['lower_ground_minus_level_at_1_05_half_widths'] + .2 * w * EDGE) < 1e-9
    assert rows['V_valley_slope_0.2, level_at_node_ground']['held'] and not rows['sideways_slope_0.2, level_at_node_ground']['held']
    return dict(half_width=w, mean_depth=mean, bank_depth=bank, cases=rows)


def test_trace():
    """A hillside drains clear, a walled trough returns to the river, a pit stays full."""
    R, C = 60, 60
    a, b = np.mgrid[:R, :C].astype(float)
    water = b < 3
    tilt = np.where(water, 1., .9 - .05 * b + .001 * np.abs(a - 10))  # a faint gully, so equal neighbours cannot steer the trace off the edge
    assert trace(tilt, water, b > 40, (10, 3), 1.) == 2
    water2 = water | (a > 50)
    trough = np.where(water2, np.where(a > 50, -5., 1.), np.where(b < 8, .9 - .02 * a, 3.))
    assert trace(trough, water2, b > 40, (10, 3), 1.) == 1
    pit = np.where(water, 1., 3.); pit[10, 3:6] = .5
    assert trace(pit, water, b > 40, (10, 3), 1.) == 4
    return 'hillside, trough and pit pass'


def main(target, figure=None, viewer=ROOT / 'demo/Icefall-G13.html', *seeds):
    rep, pictures = dict(viewer=Path(viewer).name, rng=RNG, controlled=controlled(), trace_test=test_trace()), []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),
                               args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'])
        p = b.new_page(viewport={'width': 320, 'height': 390}, offline=True)
        p.set_default_timeout(300000)
        p.add_init_script("const o=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:o(f)")
        p.goto(Path(viewer).resolve().as_uri())
        p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready')
        for seed in seeds or ('281115', '321492'):
            start = time.time()
            p.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s);if(String(ISL.D.id)!==s)throw Error("wrong seed")}', seed)
            A = {k: np.array(v, float) for k, v in p.evaluate("()=>Object.fromEntries(['rx','ry','rz','rw','rq','rbank','rmean','rbend','ctlOffset','ctlRise'].map(k=>[k,Array.from(ISL.D.A[k])]))").items()}
            rivers = p.evaluate('()=>ISL.D.h.rivers')
            # Segment i of a reach starting at a: knots a, a+2, a+4 ... are routed nodes, the odd ones are added midpoints.
            seg = np.array([(i, a, e, c) for a, e, c in rivers for i in range(a, e - 1)])
            i, a, e, c = seg.T
            d = np.hypot(A['rx'][i + 1] - A['rx'][i], A['ry'][i + 1] - A['ry'][i])
            edge = np.r_[0, np.cumsum(d)]
            pos = np.random.default_rng(RNG).uniform(0, edge[-1], N)
            k = np.clip(np.searchsorted(edge, pos, 'right') - 1, 0, len(i) - 1)
            t = np.minimum(1, (pos - edge[k]) / d[k])
            i, a, e, c, d = (v[k] for v in (i, a, e, c, d))
            L = lambda q: A[q][i] + t * (A[q][i + 1] - A[q][i])
            tx, ty = (A['rx'][i + 1] - A['rx'][i]) / d, (A['ry'][i + 1] - A['ry'][i]) / d
            x, y, rz, w, mean, bank = (L(q) for q in ('rx', 'ry', 'rz', 'rw', 'rmean', 'rbank'))
            o = A['ctlOffset'][i].astype(int); n = A['ctlOffset'][i + 1].astype(int) - o
            j = np.minimum(n - 1, np.floor(t * n).astype(int)); f = t * n - j
            rise = (1 - f) * A['ctlRise'][o + j] + f * A['ctlRise'][o + j + 1]
            u = np.r_[np.linspace(-SPAN, SPAN, 2 * M + 1), EDGE, -EDGE]
            off = w[:, None] * u
            v = survey(p, np.stack((x[:, None] - ty[:, None] * off, y[:, None] + tx[:, None] * off), -1))
            bed, top, ground = (v[..., q] - rz[:, None] for q in range(3))
            lane, u = slice(0, 2 * M + 1), u[:2 * M + 1]
            g0, gp, gm = ground[:, M], ground[:, -2], ground[:, -1]
            node0 = i - (i - a) % 2; node1 = np.minimum(node0 + 2, e - 1)
            phase = ((i - a) % 2 + t) / 2
            kn = np.unique(np.r_[node0, node1])
            off_node = np.full(len(A['rx']), np.nan)
            off_node[kn] = survey(p, np.stack((A['rx'][kn], A['ry'][kn]), -1))[:, 2] - A['rz'][kn]
            node = (1 - phase) * off_node[node0] + phase * off_node[node1]
            tilt = (gp - gm) / 2
            T = {q: np.stack((s, r), 1) for q, s, r in (('node', node, node), ('course', g0 - node, g0 - node), ('tilt', tilt, -tilt), ('bowl', (gp + gm) / 2 - g0, (gp + gm) / 2 - g0), ('rise', -rise, -rise))}
            assert np.abs(sum(T.values()) - (np.stack((gp, gm), 1) - rise[:, None])).max() < 1e-6
            margin = sum(T.values())
            end = np.where(i == e - 2, (1 - t) * d, np.inf); head = np.where(i == a, t * d, np.inf)
            joined = np.isin(a, np.array([r[2] for r in rivers]))
            place = np.where((end < 10) & (c < 0), 'terminal', np.where((end < 10) | ((head < 10) & joined), 'confluence', np.where(head < 10, 'source', 'interior')))
            share = lambda m: round(float((m < -GAP).mean()), 4)
            out = dict(sections=N, sides=shapley(T))
            out['sides']['by_place'] = {q: dict(length_share=round(float((place == q).mean()), 4), **shapley({z: s[place == q] for z, s in T.items()})) for q in ('interior', 'confluence', 'source', 'terminal')}
            out['either_side'] = share(margin.min(1)); out['both_sides'] = share(margin.max(1))
            out['left'], out['right'] = share(margin[:, 0]), share(margin[:, 1])
            out['either_side_if_rise_were_zero'] = share((margin + rise[:, None]).min(1))
            wet = top - bed > .004
            out['either_side_on_rendered_bed'] = share((bed[:, -2:] - rise[:, None]).min(1))
            bin_ = np.minimum(9, (phase * 10).astype(int))
            out['either_side_by_tenth_between_nodes'] = [share(margin.min(1)[bin_ == q]) for q in range(10)]
            big = np.abs(L('rbend')) > .1
            turn = np.sign(L('rbend'))
            out['at_strong_bends'] = dict(sections=int(big.sum()), side_toward_bend_displacement=share(np.where(turn > 0, margin[:, 0], margin[:, 1])[big]), other_side=share(np.where(turn > 0, margin[:, 1], margin[:, 0])[big]))
            pc = lambda q: [round(float(z), 3) for z in np.percentile(q, [5, 25, 50, 75, 95])]
            out['size_of_terms_m'] = dict(node=pc(node), course=pc(g0 - node), tilt=pc(np.abs(tilt)), bowl=pc(T['bowl'][:, 0]), rise=pc(rise), sideways_slope=pc(np.abs(tilt) / (EDGE * w)), bank_minus_mean_depth=pc(bank - mean))
            # Could any level work? Clean bed first (no stones), then the rendered bed.
            clean = np.minimum(ground[:, lane], np.where(np.abs(u) <= 1, bank[:, None] * u ** 2 - mean[:, None], np.inf))
            out['could_a_level_alone_work'] = {}
            for name, z in (('without_stones', clean), ('with_stones', bed[:, lane])):
                for reach in (2., 3.):
                    need, spill = held(u, z, mean, bank, reach)
                    out['could_a_level_alone_work'][f'{name}_bank_within_{reach:g}_half_widths'] = dict(
                        no_level_works=share(spill - need), works_only_below_the_g13_clear_level=round(float(((spill >= need - GAP) & (spill < -GAP)).mean()), 4),
                        works_at_or_above_it=round(float(((spill >= need - GAP) & (spill >= -GAP)).mean()), 4))
            # What if, by the same identity: lower the section so its event-flow bank top, not its mean water, meets node ground.
            out['what_if_bank_top_met_node_ground'] = dict(either_side=share((margin + (bank - mean)[:, None]).min(1)), without_node_and_course_error=share((T['tilt'] + T['bowl'] + T['rise'] + (bank - mean)[:, None]).min(1)))
            out['what_if_no_node_or_course_error'] = share((T['tilt'] + T['bowl'] + T['rise']).min(1))
            # Plan view: does the low ground lead away from every channel?
            s = np.linspace(0, 1, 9)
            own = np.array([q for q0, q1, _ in rivers for q in range(q0, q1 - 1)])
            line = np.stack([(A[q][own, None] + s * (A[q][own + 1] - A[q][own])[:, None]).ravel() for q in ('rx', 'ry', 'rw')], 1)
            tree = cKDTree(line[:, :2])
            plan = {}
            for h in (.25, .5):
                sites = np.arange(PLAN)
                res = []
                for q in sites:
                    lat = np.arange(-w[q] - 14, w[q] + 14 + h / 2, h); lon = np.arange(-5, 30 + h / 2, h)
                    lo, la = np.meshgrid(lon, lat, indexing='ij')
                    P = np.stack((x[q] + tx[q] * lo - ty[q] * la, y[q] + ty[q] * lo + tx[q] * la), -1)
                    z = survey(p, P); zb, zt = z[..., 0], z[..., 1]; water = zt - zb > .004
                    dist, near = tree.query(P.reshape(-1, 2)); out_by = (dist - line[near, 2]).reshape(zb.shape)
                    r0 = int(round(5 / h)); found = [0] * 8
                    row = np.flatnonzero(water[r0] & (out_by[r0] <= h))
                    if len(row):
                        for edge_, step in ((row.min(), -1), (row.max(), 1)):
                            n_ = edge_ + step
                            if not 0 <= n_ < zb.shape[1]: continue
                            level = zt[r0, edge_]
                            if zb[r0, n_] >= level - GAP: continue
                            lab = label(~water & (zb < level))[0]; comp = lab == lab[r0, n_]
                            far = out_by[comp].max()
                            found[0] = 1; found[1] |= far > 2; found[2] |= far > 5; found[3] |= far > 10; found[4] |= far <= .5
                            # Drawn water is a surface to fall into, so it is entered at its own level.
                            way = trace(np.where(water, zt, zb), water, out_by > 5, (r0, n_), level)
                            found[5] |= way == 1; found[6] |= way == 2; found[7] |= way in (3, 4)
                    res.append(found)
                r = np.array(res)
                plan[f'grid_{h:g}m'] = dict(sites=len(r), lower_dry_ground_beside_water=round(float(r[:, 0].mean()), 4),
                                            route_leads_over_2m_from_any_bank=round(float(r[:, 1].mean()), 4), over_5m=round(float(r[:, 2].mean()), 4), over_10m=round(float(r[:, 3].mean()), 4),
                                            only_a_local_hollow_within_half_a_metre=round(float(((r[:, 4] == 1) & (r[:, 1] == 0)).mean()), 4),
                                            trace_gets_5m_clear=round(float(r[:, 6].mean()), 4), trace_only_re_enters_a_channel=round(float(((r[:, 5] == 1) & (r[:, 6] == 0)).mean()), 4), trace_only_unresolved=round(float(((r[:, 7] == 1) & (r[:, 5] == 0) & (r[:, 6] == 0)).mean()), 4))
            out['plan'] = plan
            out['runtime_s'] = round(time.time() - start, 1)
            rep[seed] = out
            print(seed, json.dumps(out, indent=1), flush=True)
            low = margin.min(1); main_ = (A['rq'][i] >= .03) & (place == 'interior')
            typical = np.flatnonzero(main_ & (low < -GAP))
            for title, q in (('Typical unheld section', typical[np.argsort(low[typical])[len(typical) // 2]]), ('1-in-100 worst section', np.flatnonzero(main_)[np.argsort(low[main_])[main_.sum() // 100]]), ('Held on both sides', np.flatnonzero(main_ & (low > .1))[0])):
                pictures.append((seed, title, int(i[q]), float(t[q]), float(w[q]), u, ground[q, lane], bed[q, lane], top[q, lane], float(rise[q]), float(low[q]), float(A['rq'][i[q]])))
        b.close()
    Path(target).write_text(json.dumps(rep, indent=1))
    if figure:
        draw(figure, pictures)


def draw(path, pictures):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'text.color': '#191919', 'axes.labelcolor': '#666666', 'xtick.color': '#666666', 'ytick.color': '#666666'})
    rows = (len(pictures) + 2) // 3
    fig, axes = plt.subplots(rows, 3, figsize=(12, 3.1 * rows + .5), dpi=160, facecolor='white', squeeze=False)
    for ax, (seed, title, i, t, w, u, g, bed, top, rise, low, q) in zip(axes.flat, pictures):
        xx = u * w; wet = top - bed > .004
        ax.fill_between(xx, bed, top, where=wet, color='#257de0', alpha=.35, lw=0, step=None)
        ax.plot(xx, np.where(wet, top, np.nan), color='#257de0', lw=2)
        ax.plot(xx, bed, color='#191919', lw=1)
        ax.plot(xx, g, color='#f47230', lw=2)
        ax.axhline(0, color='#666666', lw=.8, ls=(0, (4, 3)), zorder=0)
        for s in (-w, w): ax.axvline(s, color='#d9d9d9', lw=.8, zorder=0)
        ax.set_title(f'{title}\n{seed} · segment {i} · {q * 1000:.0f} L/s · lower side {low:+.2f} m', fontsize=9, loc='left')
        for s in ('top', 'right'): ax.spines[s].set_visible(False)
        for s in ('left', 'bottom'): ax.spines[s].set_color('#d9d9d9')
        ax.tick_params(length=0)
    for ax in axes[-1]: ax.set_xlabel('metres across the channel')
    for ax in axes[:, 0]: ax.set_ylabel('metres above clear-water level')
    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([], [], color='#257de0', lw=2, label='drawn water'), Line2D([], [], color='#f47230', lw=2, label="viewer's 10 m ground"), Line2D([], [], color='#191919', lw=1, label='drawn bed and stones'),
                        Line2D([], [], color='#666666', lw=.8, ls=(0, (4, 3)), label='clear-water level = ground at routed nodes'), Line2D([], [], color='#d9d9d9', lw=.8, label='nominal banks')], loc='lower center', ncol=5, frameon=False)
    fig.tight_layout(rect=(0, .3 / (3.1 * rows + .5), 1, 1))
    fig.savefig(path)


if __name__ == '__main__':
    main(*sys.argv[1:])
