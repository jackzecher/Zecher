"""Is uniform-flow friction the right rule for the water level at a single stone row? Read only. Needs no candidate.

At one 5 cm section, two ways to set the level that passes the assigned mean flow over the same bed and width:
  friction  raise it until sum(depth^(5/3)) equals that of the clear design section. G13's controls and the G14 refinement do this.
  energy    the lowest total head H with sum(sqrt(g) * (2/3 * (H - z))^1.5 * dx) = Q. No level below it can pass Q from still water.
A flowing approach also brings velocity head, so `energy` less V^2/2g of the clear design section is the most lenient requirement.
Both rises are measured from the same drawn design level. The friction slope is recovered from the exported flow, section and G13's
Manning roughness, and the clear section's Froude number separates slow (below 1) from fast (above 1) reaches.
Run from the repository root:  python Icefall-G13/g14/review/closure.py OUTPUT.json [VIEWER.html] [SEED ...]
"""
import json, os, shutil, sys, time
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
G, MANNING, HALF, N, RNG = 9.81, .043, 64, 20000, 20270105
JS = r"""
([list, n]) => { const A = ISL.D.A, per = 2*n+1, out = [], chunk = Math.floor(8e5/per), L = (k, i, t) => A[k][i]+t*(A[k][i+1]-A[k][i]);
 for (let s = 0; s < list.length; s += chunk) { const part = list.slice(s, s+chunk), xy = new Float64Array(part.length*per*2); let k = 0;
  for (const [i, t] of part) { const u = A.rx[i+1]-A.rx[i], v = A.ry[i+1]-A.ry[i], d = Math.hypot(u, v), w = L('rw', i, t);
   for (let j = -n; j <= n; j++) { const c = w*j/n; xy[k++] = L('rx', i, t)-v/d*c; xy[k++] = L('ry', i, t)+u/d*c; } }
  const m = ISL.survey(xy, .05, [12800, 12800]);
  part.forEach(([i, t], q) => { const z0 = L('rz', i, t), row = [A.rq[i], L('rw', i, t), L('rmean', i, t), L('rbank', i, t)];
   for (let j = 0; j < per; j++) { const z = m[4*(q*per+j)]; if (!Number.isFinite(z)) throw Error('nonfinite'); row.push(Math.round((z-z0)*1e5)/1e5); } out.push(row); }); }
 return out; }
"""


def invert(f, want, lo, hi):
    """Monotone f(level) per row = want, by bisection."""
    for _ in range(50):
        mid = .5 * (lo + hi)
        up = f(mid) < want
        lo, hi = np.where(up, mid, lo), np.where(up, hi, mid)
    return .5 * (lo + hi)


def levels(q, w, mean, bank, z):
    """Rises above the design level for the two rules, with the clear section's speed, slope and Froude number."""
    n = z.shape[1]
    u = np.linspace(-1, 1, n)
    e = np.ones(n); e[[0, -1]] = .5
    dx = 2 * w / (n - 1)
    clear = np.maximum(0, mean[:, None] - bank[:, None] * u ** 2)
    area = (clear * e).sum(1) * dx
    top = ((clear > 0) * e).sum(1) * dx
    wet = np.sqrt(np.diff(clear, axis=1) ** 2 + dx[:, None] ** 2) * ((clear[:, 1:] > 0) | (clear[:, :-1] > 0))
    R = area / wet.sum(1)
    V = q / area
    slope = (V * MANNING / R ** (2 / 3)) ** 2
    hi = np.maximum(z.max(1), 0) + 12.
    friction = invert(lambda y: (np.maximum(0, y[:, None] - z) ** (5 / 3) * e).sum(1), (clear ** (5 / 3) * e).sum(1), z.min(1), hi)
    energy = invert(lambda y: (np.sqrt(G) * (2 / 3 * np.maximum(0, y[:, None] - z)) ** 1.5 * e).sum(1) * dx, q, z.min(1), hi)
    return dict(friction=np.maximum(0, friction), energy=np.maximum(0, energy), moving=np.maximum(0, energy - V ** 2 / (2 * G)),
                speed=V, slope=slope, froude=V / np.sqrt(G * area / top))


def selftest():
    """A rectangular slot: friction rule keeps the clear depth, energy rule gives 1.5 critical depths."""
    z = np.full((1, 2001), -.3)
    q, w = np.array([.5]), np.array([1.])
    r = levels(q, w, np.array([.3]), np.array([0.]), z)
    yc = (.25 ** 2 / G) ** (1 / 3)
    assert r['friction'][0] < 1e-9
    raised = levels(q, w, np.array([.3]), np.array([0.]), z + .4)
    assert abs(raised['friction'][0] - .4) < 1e-6 and abs(raised['energy'][0] - (.1 + 1.5 * yc)) < 1e-4, raised
    return dict(critical_depth=round(yc, 5), energy_rise=round(float(raised['energy'][0]), 5))


def regime(v, r):
    """How fast G13's clear sections run, and what slower water alone would do to this drawn bed.

    Width follows depth^0.5 in these parabolas, so at fixed flow Froude number varies as depth^-2. Capping it at F deepens a section
    by sqrt(Fr/F). The caps are a sensitivity range, not a calibration. Measured step-pool reaches: 0.01 to 0.96 (Comiti et al. 2007).
    """
    low = v[:, 4:].min(1)
    out = dict(froude_over_1=round(float((r['froude'] > 1).mean()), 4), froude_percentiles_5_50_95=[round(float(x), 2) for x in np.percentile(r['froude'], [5, 50, 95])],
               roughness_times_for_froude_1_median_where_fast=None, dry_now_ignoring_ponding=round(float((low > -.004).mean()), 4))
    fast = r['froude'] > 1
    out['roughness_times_for_froude_1_median_where_fast'] = round(float(np.median(r['froude'][fast] ** (13 / 12))), 2) if fast.any() else None
    k = (r['slope'] >= .02) & (r['slope'] <= .21)
    out['within_measured_slopes_0.02_to_0.21'] = dict(sections=int(k.sum()), froude_over_1=round(float((r['froude'][k] > 1).mean()), 4), froude_percentiles_5_50_95=[round(float(x), 2) for x in np.percentile(r['froude'][k], [5, 50, 95])])
    for cap in (1., .5):
        rise = v[:, 2] * (np.sqrt(np.maximum(1, r['froude'] / cap)) - 1)
        out[f'froude_capped_at_{cap:g}'] = dict(median_added_depth_m=round(float(np.median(rise)), 3), still_dry_from_depth_alone=round(float((low > rise - .004).mean()), 4))
    return out


def describe(r, k):
    if not k.any():
        return dict(sections=0)
    p = lambda v: [round(float(x), 3) for x in np.percentile(v[k], [25, 50, 75, 95])]
    f = lambda v: round(float(v[k].mean()), 4)
    return dict(sections=int(k.sum()), friction_rise_m=p(r['friction']), energy_rise_m=p(r['energy']), energy_rise_less_velocity_head_m=p(r['moving']),
                friction_over_energy_by_5cm=f(r['friction'] > r['energy'] + .05), friction_over_energy_by_20cm=f(r['friction'] > r['energy'] + .2),
                friction_short_by_5cm_even_with_velocity_head=f(r['friction'] < r['moving'] - .05), friction_short_of_still_water_by_5cm=f(r['friction'] < r['energy'] - .05),
                slope_percentiles=p(r['slope']), froude_percentiles=p(r['froude']))


def main(target, viewer=ROOT / 'demo/Icefall-G13.html', *seeds):
    rep = dict(viewer=Path(viewer).name, rng=RNG, selftest=selftest())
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
            a = p.evaluate("""()=>{const A=ISL.D.A,i=[];for(const [a,b] of ISL.D.h.rivers)for(let k=a;k<b-1;k++)i.push(k);return {i,d:i.map(k=>Math.hypot(A.rx[k+1]-A.rx[k],A.ry[k+1]-A.ry[k]))}}""")
            i, d = np.array(a['i']), np.array(a['d'])
            edge = np.r_[0, np.cumsum(d)]
            pos = np.random.default_rng(RNG).uniform(0, edge[-1], N)
            k = np.clip(np.searchsorted(edge, pos, 'right') - 1, 0, len(i) - 1)
            rand = [[int(i[e]), float(min(1, (s - edge[e]) / d[e]))] for e, s in zip(k, pos)]
            breaks = [[x[0], (x[1] + x[2]) / 2] for x in json.loads((HERE / f'evidence/probe-{seed}.json').read_text())['breaks']]
            out = {}
            for name, sites in (('at_g13_dry_breaks', breaks), ('at_random', rand)):
                v = []
                for f in range(0, len(sites), 5000):
                    v += p.evaluate(JS, [sites[f:f + 5000], HALF])
                v = np.array(v)
                r = levels(*v[:, :4].T, v[:, 4:])
                fast = r['froude'] > 1
                out[name] = dict(all=describe(r, np.ones(len(v), bool)), slow_reaches=describe(r, ~fast), fast_reaches=describe(r, fast), over_30_Ls=describe(r, v[:, 0] >= .03), speed=regime(v, r))
            out['runtime_s'] = round(time.time() - start, 1)
            rep[seed] = out
            print(seed, json.dumps(out, indent=1), flush=True)
        b.close()
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
