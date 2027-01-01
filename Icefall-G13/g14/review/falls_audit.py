"""Why does G13 show no long free falls? An independent audit of the waterfall observer. Read only.

Every metre of every exported channel at 30 L/s or more is a launch, with no ranking and no window limit.
A ray of surface heights is read ahead of each launch and a horizontal jet is followed to its first contact.
Shares no code with controls/falls.py. Gravity 9.80665 as there. Same stage area for the local mean speed.
Separate variations test speed, direction and geometry. Nothing here is a threshold or feeds generation.
Rays end 15 m ahead. A jet still airborne there counts with the height lost so far, so its value is a lower limit;
`airborne_at_15m` says how many. At 5 m/s that height is 44 m, so no 30 m fall can hide in the fixed-speed rows.
Run from the repository root:  python Icefall-G13/g14/review/falls_audit.py OUTPUT.json [VIEWER.html] [SEED ...]
"""
import json, os, shutil, sys, time
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
G, REACH, DS, PITCH = 9.80665, 15., .25, 1.
ANGLES, FIXED = (0, -30, 30, -60, 60), (2., 3., 5.)
JS = r"""
({launches, angles, scales, fixed, reach, ds, px}) => { const A = ISL.D.A, G = 9.80665, n = Math.round(reach/ds), out = [], per = angles.length*(n+1), chunk = Math.floor(8e5/per);
 // First contact of z0 - g s^2/(2 u^2) with the sampled profile, linear between samples. Negative means still airborne at the end of the ray.
 const fly = (h, o, u) => { const z0 = h(o, 0), k = G/(2*u*u); let c0 = 0;
  for (let j = 1; j <= n; j++) { const s = j*ds, c = z0-k*s*s-h(o, j); if (c <= 0) { const s0 = (j-1)*ds, a = h(o, j-1), b = h(o, j), m = (b-a)/ds;
     // solve k s^2 + m (s - s0) + a - z0 = 0 on this interval
     const q = a-z0-m*s0, d = Math.max(0, m*m-4*k*q), r = (-m+Math.sqrt(d))/(2*k); const e = Math.min(s, Math.max(s0, r)); return k*e*e; } }
  return -k*reach*reach; };
 for (let f = 0; f < launches.length; f += chunk) { const part = launches.slice(f, f+chunk), xy = new Float64Array(part.length*per*2); let k = 0;
  for (const [i, t] of part) { const dx = A.rx[i+1]-A.rx[i], dy = A.ry[i+1]-A.ry[i], d = Math.hypot(dx, dy), x = A.rx[i]+t*dx, y = A.ry[i]+t*dy;
   for (const a of angles) { const c = Math.cos(a*Math.PI/180), s = Math.sin(a*Math.PI/180), ux = (dx*c-dy*s)/d, uy = (dx*s+dy*c)/d; for (let j = 0; j <= n; j++) { xy[k++] = x+ux*j*ds; xy[k++] = y+uy*j*ds; } } }
  const m = ISL.survey(xy, px, [12800, 12800]), h = (o, j) => m[4*(o+j)+1];
  part.forEach(([i, t], e) => { const base = e*per, o = A.ctlOffset[i], c = A.ctlOffset[i+1]-o, q = Math.min(c-1, Math.floor(t*c)), w = t*c-q, u = A.rq[i]/((1-w)*A.ctlArea[o+q]+w*A.ctlArea[o+q+1]);
   if (!Number.isFinite(m[4*base+1]+u)) throw Error('nonfinite');
   const wet = m[4*base+2] > .001 ? 1 : 0, row = [wet, u];
   for (const s of scales) row.push(fly(h, base, u*s));
   let any = -1e9; for (let a = 0; a < angles.length; a++) any = Math.max(any, Math.abs(fly(h, base+a*(n+1), u))); row.push(any);
   for (const v of fixed) { let b = -1e9; for (let a = 0; a < angles.length; a++) b = Math.max(b, Math.abs(fly(h, base+a*(n+1), v))); row.push(b); }
   let drop = 0; for (let a = 0; a < angles.length; a++) for (let j = 0; j*ds <= 5+1e-9; j++) drop = Math.max(drop, h(base, 0)-h(base+a*(n+1), j)); row.push(drop);
   out.push(row); }); }
 return out; }
"""
SCALES = (1., 2., 3.)
COLS = ['wet', 'speed'] + [f'height_speed_x{s:g}' for s in SCALES] + ['height_any_direction'] + [f'height_any_direction_{v:g}m_s' for v in FIXED] + ['drop_within_5m_plan']


def contact(z, ds, u):
    """Same contact rule in Python, for profiles with known answers."""
    k, z0 = G / (2 * u * u), z[0]
    for j in range(1, len(z)):
        s = j * ds
        if z0 - k * s * s - z[j] <= 0:
            m = (z[j] - z[j - 1]) / ds
            q = z[j - 1] - z0 - m * (j - 1) * ds
            e = min(s, max((j - 1) * ds, (-m + max(0, m * m - 4 * k * q) ** .5) / (2 * k)))
            return k * e * e
    return float('nan')


def catmull(v, x):
    """The viewer's height interpolant in one dimension."""
    b = np.floor(x).astype(int); t = x - b
    w = [-.5 * t + t**2 - .5 * t**3, 1 - 2.5 * t**2 + 1.5 * t**3, .5 * t + 2 * t**2 - 1.5 * t**3, -.5 * t**2 + .5 * t**3]
    return sum(w[j] * v[b + j - 1] for j in range(4))


def analytic():
    """Known first contacts, then the same vertical cliff seen through each grid."""
    s = np.arange(0, 60, DS)
    ledge = np.where(s > 0, -40., 0.)
    plane = -2. * s
    tests = dict(vertical_40m_ledge=dict(expected=40., got=contact(ledge, DS, 2.5)),
                 plane_slope_2=dict(expected=2 * (2. * 2.5) ** 2 / G, got=contact(plane, DS, 2.5)),
                 flat=dict(expected=0., got=contact(0 * s, DS, 2.5)),
                 shelf_10m_down_then_40=dict(expected=10., got=contact(np.where(s > 0, np.where(s < 6, -10., -40.), 0.), DS, 2.5)))
    for v in tests.values():
        assert abs(v['got'] - v['expected']) < .02 * max(1, v['expected']), tests
    seen = {}
    for grid in (20, 10):
        # A true vertical cliff, sampled at mesh spacing `grid`, linearly carried to the 10 m raster, then drawn with the viewer's interpolant.
        # Report the best flight over every launch position and every phase of cliff against grid.
        def best(D, u):
            top = 0.
            for phase in np.arange(0, grid, grid / 8):
                xm = np.arange(-200, 220, grid) + phase
                zm = np.where(xm > 0, -D, 0.)
                xr = np.arange(-150., 160, 10.)
                zr = np.interp(xr, xm, zm)
                x = np.arange(-30, 30, .05)
                surface = catmull(zr, (x - xr[0]) / 10)
                for a in range(0, 800, 5):
                    h = contact(surface[a:a + 400], .05, u)
                    if h == h:
                        top = max(top, h)
            return top
        seen[f'{grid}m'] = {f'cliff_{D}m_at_{u:g}m_s': round(best(D, u), 2) for D in (40, 100) for u in (2., 3.)}
        if grid == 20:
            # The speed and 40 m drop of the unresolved site in FALLS.md, and the lowest true cliff that reads as a 30 m fall at that speed.
            seen['20m']['cliff_52.5m_at_2.65m_s'] = round(best(52.5, 2.65), 2)
            seen['20m']['lowest_cliff_reading_as_30m_at_2.65m_s'] = next(D for D in range(30, 200, 2) if best(D, 2.65) >= 30)
    return dict(known_answers={k: {a: round(b, 4) for a, b in v.items()} for k, v in tests.items()}, true_vertical_cliff_as_represented=seen)


def main(target, viewer=ROOT / 'demo/Icefall-G13.html', *seeds):
    rep = dict(viewer=Path(viewer).name, analytic=analytic())
    print(json.dumps(rep['analytic'], indent=1), flush=True)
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
            a = p.evaluate("""()=>{const A=ISL.D.A,o={i:[],d:[],q:[],x:[],y:[]};for(const [a,b] of ISL.D.h.rivers)for(let k=a;k<b-1;k++)if(A.rq[k]>=.03){o.i.push(k);o.q.push(A.rq[k]);
                o.d.push(Math.hypot(A.rx[k+1]-A.rx[k],A.ry[k+1]-A.ry[k]));o.x.push([A.rx[k],A.rx[k+1]]);o.y.push([A.ry[k],A.ry[k+1]])}return o}""")
            d = np.array(a['d'])
            sites = [(k, (j + .5) / m) for k, m in enumerate(np.ceil(d / PITCH).astype(int)) for j in range(m)]
            base = dict(angles=ANGLES, scales=SCALES, fixed=FIXED, reach=REACH, ds=DS, px=.25)
            r = []
            for f in range(0, len(sites), 20000):
                r += p.evaluate(JS, dict(base, launches=[[a['i'][k], t] for k, t in sites[f:f + 20000]]))
            r = np.array(r)
            k = np.array([s[0] for s in sites]); t = np.array([s[1] for s in sites])
            x, y, q = (np.array(a[c]) for c in 'xyq')
            px, py = x[k, 0] + t * (x[k, 1] - x[k, 0]), y[k, 0] + t * (y[k, 1] - y[k, 0])
            wet = r[:, 0] > 0
            out = dict(launches=len(r), launches_wet=int(wet.sum()), channel_km=round(float(d.sum() / 1000), 2),
                       speed_percentiles_50_99_100=[round(float(v), 2) for v in np.percentile(r[:, 1], [50, 99, 100])])
            for c in range(2, len(COLS)):
                v = np.abs(r[wet, c])
                out[COLS[c]] = dict(max=round(float(v.max()), 2), over_5m=int((v >= 5).sum()), over_10m=int((v >= 10).sum()), over_30m=int((v >= 30).sum()),
                                    airborne_at_15m=int((r[wet, c] < 0).sum()) if c < 2 + len(SCALES) else None)
            # Did ranking hide anything? Compare with the recorded windows.
            old = json.loads((ROOT / f'Icefall-G13/evidence/controls/{seed}-drops.json').read_text())
            inside = np.zeros(len(r), bool)
            for w in old:
                inside |= np.hypot(px - w['x'], py - w['y']) < 100
            v = np.where(wet, np.abs(r[:, 2]), 0)
            ranked = max(w['independent_max_0.25m'] if w.get('independent_max_0.25m') else w['independent_max_0.5m'] or 0 for w in old)
            order, top = np.argsort(-v), []
            for e in order:
                if len(top) == 10: break
                if all(np.hypot(px[e] - s['x'], py[e] - s['y']) > 50 for s in top):
                    top.append(dict(x=round(float(px[e]), 2), y=round(float(py[e]), 2), i=a['i'][k[e]], t=round(float(t[e]), 5), height=round(float(v[e]), 2), speed=round(float(r[e, 1]), 2), mean_flow=round(float(q[k[e]]), 4), in_ranked_window=bool(inside[e])))
            out['ranking'] = dict(windows=len(old), ranked_best=round(ranked, 2), unranked_best_inside=round(float(v[inside].max()), 2), unranked_best_outside=round(float(v[~inside].max()), 2),
                                  launches_outside_windows=int((~inside).sum()), outside_beating_ranked_best=int((v[~inside] > ranked).sum()))
            out['best_sites'] = top
            # The ground itself, rivers ignored: height change between neighbouring 10 m raster cells.
            z = np.array(p.evaluate("""()=>{const N=1280,O=[12800,12800],r=[];let big=0;const c=[0,0,0,0];let mx=0,sm=0,land=0;let prev=null;
               for(let j=0;j<2560;j++){const xy=new Float64Array(5120);for(let i=0;i<2560;i++){xy[2*i]=10*i+5;xy[2*i+1]=10*j+5}const m=ISL.survey(xy,10,O,true),z=new Float32Array(2560);for(let i=0;i<2560;i++)z[i]=m[4*i+2];
                for(let i=1;i<2560;i++){const e=Math.abs(z[i]-z[i-1]);if(Math.max(z[i],z[i-1])>0){land++;mx=Math.max(mx,e);if(e>=30)c[0]++;if(e>=48)c[1]++}}
                if(prev)for(let i=0;i<2560;i++){const e=Math.abs(z[i]-prev[i]);if(Math.max(z[i],prev[i])>0){land++;mx=Math.max(mx,e);if(e>=30)c[0]++;if(e>=48)c[1]++}}prev=z}
               return [land,mx,c[0],c[1]]}"""))
            out['ground_10m_neighbours'] = dict(pairs_on_land=int(z[0]), largest_drop_m=round(float(z[1]), 2), steepest_deg=round(float(np.degrees(np.arctan(z[1] / 10))), 1), drops_over_30m=int(z[2]), drops_over_48m=int(z[3]))
            out['runtime_s'] = round(time.time() - start, 1)
            rep[seed] = out
            print(seed, json.dumps(out, indent=1), flush=True)
        b.close()
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
