"""Sample the delivered G13 viewer at new river locations. Read only: no terrain, stage or stone is changed.

Same surface query, 5 cm footprint and 4 mm wet threshold as validation/continuity.py.
  replicate  the original quarter-point test
  census     every exported segment, one transverse section every 5 cm along the channel
  plan       connectivity in the original 2.4 m window and a 4.8 m window, at every census break
             and at random river positions drawn by channel length with a fixed seed, never by depth
Run from the repository root:  python Icefall-G13/g14/review/probe.py SEED OUTPUT.json [VIEWER.html]
"""
import json, os, shutil, sys, time
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
STEP, RANDOM_SITES, RNG = .05, 1500, 20270101
JS = r"""
(() => {
 const A = ISL.D.A, O = [12800, 12800], WET = .004;
 const segs = []; for (const [a, b] of ISL.D.h.rivers) for (let i = a; i < b - 1; i++) segs.push(i);
 const site = (i, t) => { const u = A.rx[i+1]-A.rx[i], v = A.ry[i+1]-A.ry[i], d = Math.hypot(u, v), w = (1-t)*A.rw[i]+t*A.rw[i+1];
   return {i, t, d, w, x: A.rx[i]+u*t, y: A.ry[i]+v*t, tx: u/d, ty: v/d}; };
 const wetAt = xy => { const s = ISL.survey(xy, .05, O), r = new Uint8Array(xy.length/2);
   for (let i = 0; i < r.length; i++) { const h = s[4*i+2]; if (!Number.isFinite(h)) throw Error('nonfinite'); r[i] = h > WET ? 1 : 0; } return r; };
 // Sites with no wet sample among 2n+1 positions between the nominal banks.
 const dry = (sites, n) => { const bad = [], per = 2*n+1, chunk = Math.floor(8e5/per);
   for (let s = 0; s < sites.length; s += chunk) { const part = sites.slice(s, s+chunk), xy = new Float64Array(part.length*per*2); let k = 0;
     for (const a of part) for (let j = -n; j <= n; j++) { const c = n ? a.w*j/n : 0; xy[k++] = a.x-a.ty*c; xy[k++] = a.y+a.tx*c; }
     const m = wetAt(xy); part.forEach((a, q) => { let any = 0; for (let j = 0; j < per; j++) any |= m[q*per+j]; if (!any) bad.push(a); }); }
   return bad; };
 const cascade = sites => { const c = dry(sites, 0), n17 = dry(c, 8), n129 = dry(n17, 64); return {sites: sites.length, center: c.length, n17: n17.length, n129}; };
 const flood = (m, R, C, diag) => { const seen = new Uint8Array(R*C), q = []; for (let c = 0; c < C; c++) if (m[c]) { seen[c] = 1; q.push(c); }
   while (q.length) { const e = q.pop(), r = Math.floor(e/C), c = e-r*C; if (r === R-1) return true;
     for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { if (!a && !b || !diag && a && b) continue; const y = r+a, x = c+b;
       if (y < 0 || x < 0 || y >= R || x >= C) continue; const f = y*C+x; if (m[f] && !seen[f]) { seen[f] = 1; q.push(f); } } } return false; };
 const thin = (m, R, C) => { const r = (R+1)/2, c = (C+1)/2, o = new Uint8Array(r*c); for (let j = 0; j < r; j++) for (let k = 0; k < c; k++) o[j*c+k] = m[2*j*C+2*k]; return [o, r, c]; };
 window.REVIEW = {
   replicate: () => { const r = cascade(segs.flatMap(i => [.25, .5, .75].map(t => site(i, t)))); return {...r, n129: r.n129.map(a => [a.i, a.t])}; },
   census: (from, to, step) => { const s = []; for (const i of segs.slice(from, to)) { const d = site(i, 0).d, m = Math.ceil(d/step); for (let j = 0; j < m; j++) { const a = site(i, (j+.5)/m); a.j = j; s.push(a); } }
     const r = cascade(s); return {...r, n129: r.n129.map(a => [a.i, a.j, a.t])}; },
   plan: (list, half) => list.map(([i, t]) => { const a = site(i, t), h = .025, J = Math.round(half/h), K = 2*Math.ceil(a.w*3/.05), R = 2*J+1, C = 2*K+1, xy = new Float64Array(R*C*2); let k = 0;
     for (let j = -J; j <= J; j++) for (let l = -K; l <= K; l++) { xy[k++] = a.x+h*(a.tx*j-a.ty*l); xy[k++] = a.y+h*(a.ty*j+a.tx*l); }
     const m = wetAt(xy), lim = a.w/h+1e-6; let firstWet = 0, lastWet = 0, dryRows = 0;
     for (let r = 0; r < R; r++) { let any = 0, inner = 0; for (let c = 0; c < C; c++) if (m[r*C+c]) { any = 1; if (Math.abs(c-K) <= lim) inner = 1; } if (!inner) dryRows++; if (!r) firstWet = any; if (r === R-1) lastWet = any; }
     return [flood(...thin(m, R, C), false) ? 1 : 0, flood(...thin(m, R, C), true) ? 1 : 0, flood(m, R, C, false) ? 1 : 0, flood(m, R, C, true) ? 1 : 0, firstWet, lastWet, dryRows]; }),
   segs: () => segs, arrays: () => ({d: segs.map(i => site(i, 0).d), q: segs.map(i => A.rq[i]), w: segs.map(i => A.rw[i]), n: segs.map(i => A.ctlOffset[i+1]-A.ctlOffset[i])}),
   where: list => list.map(([i, t]) => { const a = site(i, t); return [a.x, a.y, a.w, A.rq[i]]; })
 };
})()
"""


def summarize(rows):
    r = np.array(rows, int).reshape(-1, 7)
    hits = r[:, :4].sum(1)
    return dict(sites=len(r), path_in_all_four=int((hits == 4).sum()), mixed=int(((hits > 0) & (hits < 4)).sum()),
                no_path_in_any=int((hits == 0).sum()), no_path_though_every_inner_row_is_wet=int(((hits == 0) & (r[:, 6] == 0)).sum()),
                no_path_with_a_dry_window_end=int(((hits == 0) & ((r[:, 4] == 0) | (r[:, 5] == 0))).sum()))


def main(seed, target, viewer=ROOT / 'demo/Icefall-G13.html'):
    start, rep = time.time(), dict(seed=seed, step_m=STEP, rng=RNG)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),
                               args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'])
        p = b.new_page(viewport={'width': 320, 'height': 390}, offline=True)
        p.set_default_timeout(600000)
        p.add_init_script("const o=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:o(f)")
        p.goto(Path(viewer).resolve().as_uri())
        p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready')
        p.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s);if(String(ISL.D.id)!==s)throw Error("wrong seed")}', seed)
        p.evaluate(JS)
        rep['browser'] = b.version
        rep['replicate'] = p.evaluate('REVIEW.replicate()')
        segs, a = p.evaluate('REVIEW.segs()'), {k: np.array(v) for k, v in p.evaluate('REVIEW.arrays()').items()}
        row = {s: k for k, s in enumerate(segs)}
        tot, found = dict(sites=0, center=0, n17=0), []
        for f in range(0, len(segs), 2000):
            r = p.evaluate('([a,b,s])=>REVIEW.census(a,b,s)', [f, f + 2000, STEP])
            for k in tot:
                tot[k] += r[k]
            found += r['n129']
        if os.environ.get('REVIEW_TEST_ZERO_BREAKS'):  # exercises the empty case only, never a result
            found, rep['test_only_breaks_discarded'] = [], True
        # Neighbouring dry sections of one segment are a single break.
        breaks = []
        for i, j, t in found:
            if breaks and breaks[-1][0] == i and breaks[-1][2] == j - 1:
                breaks[-1][2], breaks[-1][4] = j, t
            else:
                breaks.append([i, j, j, t, t])
        n = np.array([a['n'][row[x[0]]] for x in found], float)
        phase = (np.array([x[2] for x in found]) * n) % 1
        hit = sorted({x[0] for x in breaks})
        qb = np.array([a['q'][row[x[0]]] for x in breaks], float)
        km = a['d'].sum() / 1000
        rep['census'] = dict(**tot, dry129=len(found), breaks=len(breaks), segments=len(segs), segments_with_a_break=len(hit),
                             network_km=round(km, 2), breaks_per_km=len(breaks) / km, dry_rate=len(found) / tot['sites'],
                             breaks_at_mean_flow_over_30_Ls=int((qb >= .03).sum()), km_over_30_Ls=round(a['d'][a['q'] >= .03].sum() / 1000, 2),
                             largest_flow_with_a_break_m3s=float(qb.max(initial=0)),
                             break_length_m=[round(float(v), 3) for v in np.percentile([(x[2] - x[1] + 1) * STEP for x in breaks], [50, 90, 100])] if breaks else None,
                             dry_sections_by_tenth_of_control_interval=np.histogram(phase, np.linspace(0, 1, 11))[0].tolist())
        mid = [[x[0], (x[3] + x[4]) / 2] for x in breaks]
        pos = np.sort(np.random.default_rng(RNG).uniform(0, a['d'].sum(), RANDOM_SITES))
        edge = np.r_[0, np.cumsum(a['d'])]
        k = np.clip(np.searchsorted(edge, pos, 'right') - 1, 0, len(segs) - 1)
        rand = [[segs[e], float(min(1, (q - edge[e]) / a['d'][e]))] for e, q in zip(k, pos)]
        for name, sites in (('at_breaks', mid), ('at_random', rand)):
            for half in (1.2, 2.4):
                out = []
                for f in range(0, len(sites), 100):
                    out += p.evaluate('([l,h])=>REVIEW.plan(l,h)', [sites[f:f + 100], half])
                rep[f'plan_{name}_{2 * half:.1f}m'] = summarize(out)
                if half == 1.2:
                    bad = [s for s, r in zip(sites, out) if not any(r[:4])]
                    where = p.evaluate('l=>REVIEW.where(l)', bad)
                    worst = sorted(([*s, *c] for s, c in zip(bad, where)), key=lambda v: -v[5])[:25]
                    rep[f'largest_flow_failures_{name}'] = [dict(zip(('i', 't', 'x', 'y', 'half_width', 'mean_flow'), v)) for v in worst]
        rep['breaks'] = [[x[0], round(x[3], 6), round(x[4], 6)] for x in breaks]
        b.close()
    rep['runtime_s'] = round(time.time() - start, 1)
    Path(target).write_text(json.dumps(rep))
    print(json.dumps({k: (dict(v, n129=len(v['n129'])) if k == 'replicate' else v) for k, v in rep.items() if k != 'breaks' and not k.startswith('largest')}, indent=1), flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
