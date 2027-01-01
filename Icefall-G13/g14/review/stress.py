"""Upper bound on the discharge that can pass each short river window, from energy alone. Read only.

At a section with total head H over bed z, steady hydrostatic flow cannot exceed the critical discharge
    Q_max = sum over width of sqrt(g) * (2/3 * max(0, H - z))^1.5 * dx
No roughness, no losses. H is the level at the upstream end of the window plus the velocity head there, so
water may rise above the drawn surface all along the window. Width reaches three nominal half-widths per side.
Q_max below the assigned mean flow, even with 5 cm more head, means the drawn head cannot pass it ("impossible").
Windows that fail only without the extra 5 cm, or have no drawn water at their upstream end, are "inconclusive".
Q_max above it means only "not ruled out". Flow through gravel is excluded.

Rows follow the channel line, unlike the straight windows in controls/bypass.py.
Run from the repository root:  python Icefall-G13/g14/review/stress.py OUTPUT.json [VIEWER.html] [SEED ...]
"""
import json, os, shutil, sys, time
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
G, H, HALF, RNG, N_RANDOM, N_CONTROL = 9.81, .025, 1.2, 20270103, 1500, 750
JS = r"""
({list, half, h}) => { const A = ISL.D.A, R = ISL.D.h.rivers, O = [12800, 12800], G = 9.81;
 const own = i => R.find(r => i >= r[0] && i < r[1]-1);
 const len = i => Math.hypot(A.rx[i+1]-A.rx[i], A.ry[i+1]-A.ry[i]);
 const stage = (i, t) => { const o = A.ctlOffset[i], n = A.ctlOffset[i+1]-o, m = Math.min(n-1, Math.floor(t*n)), f = t*n-m;
   return A.rz[i]+t*(A.rz[i+1]-A.rz[i])+(1-f)*A.ctlRise[o+m]+f*A.ctlRise[o+m+1]; };
 const walk = (i, t, s) => { const r = own(i); let d = len(i), x = t*d+s; while (x < 0) { if (i === r[0]) return null; i--; d = len(i); x += d; }
   while (x > d) { if (i === r[1]-2) return null; x -= d; i++; d = len(i); } return [i, x/d]; };
 const crit = e => e > 0 ? Math.sqrt(G)*(2*e/3)**1.5 : 0;
 return list.map(([i0, t0]) => { const J = Math.round(half/h), w0 = A.rw[i0]*(1-t0)+A.rw[i0+1]*t0, K = Math.ceil(3*w0/h), C = 2*K+1, rows = [];
   for (let j = -J; j <= J; j++) { const p = walk(i0, t0, j*h); if (p) rows.push(p); }
   const xy = new Float64Array(rows.length*C*2); let k = 0;
   for (const [i, t] of rows) { const d = len(i), tx = (A.rx[i+1]-A.rx[i])/d, ty = (A.ry[i+1]-A.ry[i])/d, x = A.rx[i]+t*tx*d, y = A.ry[i]+t*ty*d;
     for (let l = -K; l <= K; l++) { xy[k++] = x-ty*l*h; xy[k++] = y+tx*l*h; } }
   const m = ISL.survey(xy, .05, O), q = A.rq[i0]; let area = 0, top = stage(...rows[0]);
   for (let c = 0; c < C; c++) { const z = m[4*c], dep = m[4*c+2]; if (!Number.isFinite(z+dep)) throw Error('nonfinite'); if (dep > .004 && Math.abs(c-K)*h <= w0) { area += dep*h; top = Math.max(top, z+dep); } }
   const vel = area > 0 ? (q/area)**2/(2*G) : 0, head = top+vel; let lo = [1e9, 1e9, 1e9, 1e9, 1e9], at = -1, check = 0;
   rows.forEach(([i, t], r) => { let all = 0, inner = 0, coarse = 0, lift = 0, local = 0; const st = stage(i, t)+vel, w = A.rw[i]*(1-t)+A.rw[i+1]*t;
     for (let c = 0; c < C; c++) { const o = 4*(r*C+c), z = m[o]; if (!Number.isFinite(z)) throw Error('nonfinite'); const v = crit(head-z)*h; all += v; if (Math.abs(c-K)*h <= w) inner += v;
       if (c%2 === K%2) coarse += 2*v; lift += crit(head+.05-z)*h; local += crit(st-z)*h; }
     if (all < lo[0]) at = r; [all, inner, coarse, lift, local].forEach((v, e) => lo[e] = Math.min(lo[e], v)); });
   return {q, vel, head, rows: rows.length, lo, worst: [rows[at][0], rows[at][1]], upstreamArea: area, drop: stage(...rows[0])-stage(...rows[rows.length-1])}; }); }
"""


def selftest():
    """Broad-crested rectangular weir: 1 m wide, 0.3 m head, textbook 1.705 * 0.3^1.5 = 0.2801 m3/s."""
    e = np.full(40, .3)
    got = float((np.sqrt(G) * (2 * e / 3) ** 1.5 * .025).sum())
    assert abs(got - 1.7049 * .3 ** 1.5) < 1e-4, got
    # Any subcritical or supercritical split of the same energy passes less than the bound.
    y = np.linspace(.001, .299, 2000)
    assert (y * np.sqrt(2 * G * (.3 - y))).max() <= got + 1e-9
    return round(got, 5)


def describe(r):
    q = np.array([x['q'] for x in r])
    lo = np.array([x['lo'] for x in r]).reshape(len(r), 5)
    f = lambda v: int((v < q).sum())
    dry_start = np.array([x['upstreamArea'] <= 0 for x in r])
    # Robust: still fails with 5 cm more head. Marginal failures and windows without an upstream head are inconclusive.
    robust, passes = ~dry_start & (lo[:, 3] < q), ~dry_start & (lo[:, 0] >= q)
    return dict(windows=len(r), impossible=int(robust.sum()), inconclusive=int((~robust & ~passes).sum()), not_ruled_out=int(passes.sum()),
                not_ruled_out_only_by_leaving_the_banks=int((passes & (lo[:, 1] < q)).sum()),
                no_water_at_upstream_end=int(dry_start.sum()), below_bound_at_stated_head=f(lo[:, 0]),
                sensitivity=dict(grid_5cm=f(lo[:, 2]), head_plus_5cm=f(lo[:, 3]), head_at_each_row=f(lo[:, 4]),
                                 half_flow=int((lo[:, 0] < q / 2).sum()), double_flow=int((lo[:, 0] < 2 * q).sum()), flow_times_1000=int((lo[:, 0] < 1000 * q).sum())),
                below_bound_over_30_Ls=int(((lo[:, 0] < q) & (q >= .03)).sum()), windows_over_30_Ls=int((q >= .03).sum()),
                bound_over_flow_percentiles_1_5_50=[round(float(v), 3) for v in np.percentile(lo[:, 0] / q, [1, 5, 50])])


def main(target, viewer=ROOT / 'demo/Icefall-G13.html', *seeds):
    rep = dict(weir_selftest_m3s=selftest(), rng=RNG, viewer=Path(viewer).name)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),
                               args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'])
        p = b.new_page(viewport={'width': 320, 'height': 390}, offline=True)
        p.set_default_timeout(600000)
        p.add_init_script("const o=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:o(f)")
        p.goto(Path(viewer).resolve().as_uri())
        p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready')
        for seed in seeds or ('281115', '321492'):
            start = time.time()
            p.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s);if(String(ISL.D.id)!==s)throw Error("wrong seed")}', seed)
            a = p.evaluate("""()=>{const A=ISL.D.A,i=[];for(const [a,b] of ISL.D.h.rivers)for(let k=a;k<b-1;k++)i.push(k);
                return {i,d:i.map(k=>Math.hypot(A.rx[k+1]-A.rx[k],A.ry[k+1]-A.ry[k])),n:i.map(k=>A.ctlOffset[k+1]-A.ctlOffset[k])}}""")
            i, d, n = (np.array(a[k]) for k in 'idn')
            g, edge = np.random.default_rng(RNG), np.r_[0, np.cumsum(d)]
            def draw(size):
                pos = g.uniform(0, edge[-1], size)
                k = np.clip(np.searchsorted(edge, pos, 'right') - 1, 0, len(i) - 1)
                return k, np.minimum(1, (pos - edge[k]) / d[k])
            k, t = draw(N_RANDOM)
            # Stagger: same interval, moved to halfway between its two controls.
            random = [[int(i[e]), float((np.floor(min(f, 1 - 1e-9) * n[e]) + .5) / n[e])] for e, f in zip(k, t)]
            k, t = draw(N_CONTROL)
            solved = [[int(i[e]), float(np.floor(min(f, 1 - 1e-9) * n[e]) / n[e])] for e, f in zip(k, t)]
            old = json.loads(Path(os.environ.get('STRESS_BREAKS') or ROOT / f'Icefall-G13/g14/review/evidence/probe-{seed}.json').read_text())   # break list of the same island
            fixed = [[x[0], (x[1] + x[2]) / 2] for x in old['breaks']]
            out = {}
            for name, sites in (('random_mid_interval', random), ('centred_on_solved_control', solved), ('fixed_G13_breaks', fixed)):
                r = []
                for f in range(0, len(sites), 50):
                    r += p.evaluate(JS, dict(list=sites[f:f + 50], half=HALF, h=H))
                out[name] = describe(r)
                bad = sorted((dict(site=s, mean_flow=x['q'], bound=x['lo'][0], worst=x['worst'], head=x['head'], velocity_head=x['vel']) for s, x in zip(sites, r) if x['lo'][0] < x['q']), key=lambda v: -v['mean_flow'])
                out[name]['examples'] = bad[:10]
            out['runtime_s'] = round(time.time() - start, 1)
            rep[seed] = out
            print(seed, json.dumps({a: ({x: y for x, y in v.items() if x != 'examples'} if isinstance(v, dict) else v) for a, v in out.items()}, indent=1), flush=True)
        b.close()
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
